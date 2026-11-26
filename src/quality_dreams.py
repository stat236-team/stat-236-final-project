"""Aggregate data-quality checks for r/Dreams (no text or authors printed)."""
import os, sys, json, warnings, re
os.environ.pop("FLAIR_FILTER", None)
sys.argv = ["pilot_b.py", "none"]
warnings.filterwarnings("ignore")
exec(open("pilot_b.py").read().split('STOP = set(')[0])
q = {}
df["year"] = df.month.str[:4]
q["removed_share_by_year"] = df.groupby("year").dropped_removed.mean().round(3).to_dict()
q["deleted_author_share_by_year"] = df.groupby("year").author.apply(lambda s: round(float(s.isna().mean()), 3)).to_dict()
c = clean.copy()
c["year"] = c.month.str[:4]
low = c.text.str.lower()
q["word_count_quantiles"] = {k: float(c.n_words.quantile(k)) for k in [.1, .5, .9, .99]}
q["exact_duplicate_text_share"] = float(c.duplicated("text").mean())
q["duplicate_title_share"] = float(c.duplicated("title").mean())
ac = c.dropna(subset=["author"]).groupby("author").size().sort_values(ascending=False)
q["top10_authors_share_of_posts"] = float(ac.head(10).sum() / len(c))
q["max_posts_by_one_author"] = int(ac.max())
q["authors_with_>=20_posts"] = int((ac >= 20).sum())
narr = low.str.contains(r"\bi (?:had|have) (?:a|this|the) dream|\bi dreamt|\bi dreamed|\bin my dream|\blast night\b")
ques = low.str.contains(r"what does .{0,40}mean|anyone else|does anyone|is it normal|why do i|interpret")
q["share_dream_narrative_markers"] = float(narr.mean())
q["share_question_markers"] = float(ques.mean())
q["share_question_markers_by_year"] = c.assign(qq=ques).groupby("year").qq.mean().round(3).to_dict()
sw = {"the", "and", "i", "to", "a", "was", "of", "it", "in", "my", "that"}
toks = low.str.findall(r"[a-z']+")
ratio = toks.apply(lambda t: sum(w in sw for w in t) / max(len(t), 1))
q["share_likely_non_english(stopword_ratio<0.12)"] = float((ratio < 0.12).mean())
q["share_with_url"] = float(df.text.ne(df.title + " " + df.selftext).mean())
q["share_title_only_or_tiny_body"] = float((c.selftext.str.split().str.len().fillna(0) < 10).mean())
# flair, only where we have it
f = df[df.has_flair_info]
q["flair_months_available"] = sorted(f.month.unique().tolist())
q["flair_distribution(raw posts)"] = f.flair.fillna("(none)").value_counts(normalize=True).round(3).head(12).to_dict()
fc = clean[clean.has_flair_info]
q["flair_distribution(clean posts)"] = fc.flair.fillna("(none)").value_counts(normalize=True).round(3).head(12).to_dict()
print(json.dumps(q, indent=1))
flair_by_month = {}
for f in sorted(glob.glob(os.path.join(RAW, "*.flair.json"))):
    m = os.path.basename(f)[:7]
    v = pd.Series(json.load(open(f))).fillna("(none)")
    flair_by_month[m] = v.value_counts(normalize=True).round(3).head(8).to_dict()
q["flair_mix_by_month(raw posts, backfilled months)"] = flair_by_month
json.dump(q, open(os.path.join(OUT, "B_data_quality.json"), "w"), indent=1)
