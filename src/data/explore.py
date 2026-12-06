"""General description of the r/Dreams corpus, 2016-2026 (aggregates only, no post text).

    python explore.py

What people dream about (common motifs), how dreams feel (fear vs. positive words),
who appears in them, when people post, and how each of these moves by year and by
calendar month. Writes results/explore/*.csv and results/explore/summary.json.

Clean posts only (not removed, at least 30 words). After June 2023 the archive no
longer sees removals, so later years include some spam; year trends are reported for
all years but the 2016-2023/06 window is the comparable one.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_data import load  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
OUT = os.path.join(ROOT, "results", "explore")
CACHE = os.path.join(ROOT, "data", "dreams", "clean.pkl")
COMPARABLE_END = "2023-07-01"

MOTIFS = {
    "teeth falling out": r"\bteeth\b|\btooth\b",
    "falling": r"\bfell\b|\bfalling\b|\bfall(?:s)? (?:off|down|from)",
    "flying": r"\bflying\b|\bflew\b|\bfly(?:ing)? (?:over|through|away)|\blevitat",
    "being chased": r"\bchas(?:ed|ing)\b|\brunning (?:away|from)\b|\bhunt(?:ed|ing) me\b",
    "death / dying": r"\bdied\b|\bdying\b|\bdead\b|\bkill(?:ed)? me\b|\bfuneral\b",
    "killing someone": r"\bi (?:killed|murdered|shot|stabbed)\b",
    "guns / shooting": r"\bguns?\b|\bshot\b|\bshooting\b|\bshooter\b",
    "ex-partner": r"\bmy ex\b|\bex[- ](?:boyfriend|girlfriend|husband|wife)\b",
    "cheating": r"\bcheat(?:ed|ing|s)?\b|\baffair\b",
    "pregnancy / baby": r"\bpregnan\w*|\bbaby\b|\bbabies\b|\bgave birth\b",
    "wedding": r"\bwedding\b|\bgetting married\b|\bmarried\b",
    "sex": r"\bsex\b|\bsexual\b|\bkiss(?:ed|ing)?\b",
    "school / exams": r"\bschool\b|\bclass(?:room)?\b|\bexam\b|\btest\b|\bteacher\b",
    "work": r"\bwork\b|\bjob\b|\bboss\b|\bcoworkers?\b",
    "house / rooms": r"\bhouse\b|\broom\b|\bhallway\b|\bbasement\b",
    "water / ocean": r"\bwater\b|\bocean\b|\bsea\b|\bdrown\w*|\bwaves?\b|\bflood\w*",
    "cars / driving": r"\bcar\b|\bdriving\b|\bdrove\b|\bcrash(?:ed)?\b",
    "lost / late": r"\bgot lost\b|\bwas lost\b|\bcouldn'?t find\b|\blate (?:for|to)\b",
    "naked in public": r"\bnaked\b|\bnude\b",
    "snakes": r"\bsnakes?\b",
    "spiders / insects": r"\bspiders?\b|\bbugs\b|\binsects?\b|\bcockroach\w*",
    "dogs / cats": r"\bdogs?\b|\bpupp(?:y|ies)\b|\bcats?\b|\bkittens?\b",
    "monsters / demons": r"\bdemon\w*|\bmonsters?\b|\bghosts?\b|\bentity\b|\bshadow (?:man|figure|person)",
    "god / religion": r"\bgod\b|\bjesus\b|\bchurch\b|\bheaven\b|\bhell\b|\bangels?\b",
    "apocalypse / end of world": r"\bapocalyp\w*|\bend of the world\b|\bzombies?\b",
    "aliens / space": r"\baliens?\b|\bufo\b|\bspaceship\b|\bplanets?\b",
    "celebrity": r"\bcelebrit\w*|\bfamous\b",
    "sleep paralysis": r"\bsleep paralysis\b",
    "lucid dreaming": r"\blucid\b",
    "recurring dream": r"\brecurring\b|\bsame dream\b|\bagain and again\b",
    "dream inside dream": r"\bfalse awakening\b|\bdream within a dream\b|\bwoke up (?:in|inside) (?:another|the) dream\b",
    "premonition / deja vu": r"\bpremonition\w*|\bdeja ?vu\b|\bcame true\b|\bpsychic\b|\bprophetic\b",
}

PEOPLE = {
    "mother": r"\bmy (?:mom|mother|mum)\b",
    "father": r"\bmy (?:dad|father)\b",
    "sibling": r"\bmy (?:brother|sister|siblings?)\b",
    "grandparent": r"\bmy (?:grandma|grandmother|grandpa|grandfather|nana|grandparents?)\b",
    "partner": r"\bmy (?:boyfriend|girlfriend|husband|wife|partner|fianc[eé]e?)\b",
    "ex": r"\bmy ex\b",
    "friend": r"\bmy (?:best )?friends?\b",
    "crush": r"\bmy crush\b|\bcrush\b",
    "stranger": r"\bstranger\b|\bsomeone i (?:don'?t|didn'?t) know\b",
    "deceased person": r"\b(?:passed away|who died|late (?:mom|dad|mother|father|grand\w+)|had died)\b",
}

TONE = {
    "fear words": r"\bscared\b|\bterrified\b|\bterrifying\b|\bafraid\b|\bfear\b|\bpanic\w*|\bhorrif\w*|\bcreepy\b",
    "positive words": r"\bhappy\b|\bpeaceful\b|\bbeautiful\b|\bjoy\w*|\blove(?:d|ly)?\b|\bcalm\b|\bwonderful\b",
    "sad words": r"\bsad\b|\bcr(?:y|ied|ying)\b|\bgrie\w*|\bheartbro\w*|\bdepress\w*",
    "woke up crying / sweating": r"\bwoke up (?:crying|sobbing|screaming|sweating|in tears|shaking|panicking)\b",
    "'nightmare' named": r"\bnightmares?\b",
    "'weird' / 'strange'": r"\bweird\b|\bstrange\b|\bbizarre\b",
}


def load_clean():
    if os.path.exists(CACHE):
        return pd.read_pickle(CACHE)
    df = load()
    df = df[df.clean].drop(columns=["clean", "removed"])
    df["low"] = df.text.str.lower().str.replace("’", "'", regex=False)
    df.to_pickle(CACHE)
    return df


def flags(df, patterns):
    return pd.DataFrame({k: df.low.str.contains(p) for k, p in patterns.items()}, index=df.index)


def share_table(F, by):
    return F.groupby(by).mean()


def main():
    os.makedirs(OUT, exist_ok=True)
    df = load_clean()
    year = df.month.str[:4]
    cal_month = df.date.dt.month
    comparable = df.date < COMPARABLE_END
    summary = {"clean_posts": len(df), "comparable_window_posts": int(comparable.sum())}

    for name, patterns in [("motifs", MOTIFS), ("people", PEOPLE), ("tone", TONE)]:
        F = flags(df, patterns)
        overall = F[comparable].mean().sort_values(ascending=False)
        summary[f"{name}_share_2016_2023"] = overall.round(4).to_dict()
        share_table(F, year).round(4).to_csv(os.path.join(OUT, f"{name}_by_year.csv"))
        by_month = share_table(F[comparable], cal_month[comparable])
        by_month.round(4).to_csv(os.path.join(OUT, f"{name}_by_calendar_month.csv"))
        # seasonality: peak calendar month relative to the yearly average
        summary[f"{name}_seasonal_peak"] = {k: [int(by_month[k].idxmax()), round(float(by_month[k].max() / by_month[k].mean()), 2)]
                                           for k in by_month}
        if name == "motifs":
            # which motifs go together: lift = P(a and b) / (P(a) P(b))
            X = F[comparable].to_numpy(float)
            p = X.mean(0)
            lift = (X.T @ X / len(X)) / np.outer(p, p)
            np.fill_diagonal(lift, np.nan)
            L = pd.DataFrame(lift, index=F.columns, columns=F.columns)
            L.round(2).to_csv(os.path.join(OUT, "motif_lift.csv"))
            pairs = L.stack().sort_values(ascending=False)
            pairs = pairs[[a < b for a, b in pairs.index]]
            summary["motif_pairs_highest_lift"] = {f"{a} + {b}": round(v, 2) for (a, b), v in pairs.head(12).items()}
            summary["motifs_per_post"] = {str(k): round(float(v), 3) for k, v in
                                          F[comparable].sum(1).value_counts(normalize=True).sort_index().head(6).items()}

    # when people post (UTC; posters are mostly North American, so UTC 12-15 = early-morning US)
    summary["posts_by_hour_utc"] = df[comparable].date.dt.hour.value_counts(normalize=True).sort_index().round(4).to_dict()
    summary["posts_by_weekday"] = df[comparable].date.dt.day_name().value_counts(normalize=True).round(4).to_dict()

    # length and repeat posting
    summary["words_quantiles"] = df.n_words.quantile([0.1, 0.25, 0.5, 0.75, 0.9]).astype(int).to_dict()
    counts = df[comparable].author.value_counts()
    summary["authors_comparable"] = int(len(counts))
    summary["posts_per_author"] = {"1": round(float((counts == 1).mean()), 3), "2-5": round(float(counts.between(2, 5).mean()), 3),
                                   "6+": round(float((counts >= 6).mean()), 3)}
    json.dump(summary, open(os.path.join(OUT, "summary.json"), "w"), indent=1, default=str)
    print(json.dumps(summary, indent=1, default=str))


if __name__ == "__main__":
    main()
