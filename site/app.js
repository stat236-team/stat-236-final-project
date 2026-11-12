(() => {
  "use strict";

  const data = window.DREAM_DATA;
  const NS = "http://www.w3.org/2000/svg";
  const colors = { ink: "#17191c", blue: "#2457d6", orange: "#ef6b3b", mint: "#7bd0b5", paper: "#f3f0e8", muted: "#6d6c69" };
  const tooltip = document.querySelector("#tooltip");

  const svgEl = (tag, attrs = {}, text = "") => {
    const node = document.createElementNS(NS, tag);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    if (text) node.textContent = text;
    return node;
  };

  const fmtPct = value => `${(value * 100).toFixed(1)}%`;
  const showTip = (event, html) => {
    tooltip.innerHTML = html;
    tooltip.classList.add("visible");
    const x = Math.min(event.clientX + 14, window.innerWidth - 250);
    const y = Math.min(event.clientY + 14, window.innerHeight - 130);
    tooltip.style.transform = `translate(${x}px, ${y}px)`;
  };
  const hideTip = () => tooltip.classList.remove("visible");
  const tip = (node, html) => {
    node.addEventListener("pointermove", event => showTip(event, html));
    node.addEventListener("pointerleave", hideTip);
    node.addEventListener("focus", event => showTip(event, html));
    node.addEventListener("blur", hideTip);
    node.setAttribute("tabindex", "0");
  };

  document.querySelector("#doc-count").textContent = data.metrics.selectedDocuments;
  document.querySelector("#author-count").textContent = data.metrics.selectedAuthors;
  document.querySelector("#auc-value").textContent = data.metrics.auc.toFixed(3);
  document.querySelector("#stable-value").textContent = data.metrics.nmfStability.toFixed(3);
  document.querySelector("#paper-link").href = data.sources.paper;
  document.querySelector("#data-link").href = data.sources.figshare;
  document.querySelector("#archive-link").href = data.sources.archiveDocs;

  function renderThemes(compareWeek) {
    const host = document.querySelector("#theme-chart");
    host.replaceChildren();
    const width = Math.max(620, host.clientWidth || 720);
    const margin = { top: 32, right: 30, bottom: 42, left: 176 };
    const themes = [...new Set(data.themes.map(d => d.theme))];
    const selected = themes.map(theme => data.themes.find(d => d.week === "Selected week" && d.theme === theme));
    const comparison = themes.map(theme => data.themes.find(d => d.week === compareWeek && d.theme === theme));
    const height = margin.top + margin.bottom + themes.length * 56;
    const xMax = .55;
    const x = value => margin.left + (value / xMax) * (width - margin.left - margin.right);
    const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" });

    [0, .1, .2, .3, .4, .5].forEach(value => {
      svg.append(svgEl("line", { x1: x(value), x2: x(value), y1: margin.top - 10, y2: height - margin.bottom, class: "grid-line" }));
      svg.append(svgEl("text", { x: x(value), y: height - 13, "text-anchor": "middle", class: "axis-label" }, `${value * 100}%`));
    });

    themes.forEach((theme, i) => {
      const y = margin.top + i * 56 + 17;
      const a = selected[i];
      const b = comparison[i];
      svg.append(svgEl("text", { x: margin.left - 14, y: y + 4, "text-anchor": "end", class: "theme-label" }, theme.replace(" and ", " & ")));
      svg.append(svgEl("line", { x1: x(a.prevalence), x2: x(b.prevalence), y1: y, y2: y, stroke: "#aaa69c", "stroke-width": 1.5 }));
      [[b, colors.orange], [a, colors.blue]].forEach(([row, color], idx) => {
        const yy = y + (idx ? -5 : 5);
        svg.append(svgEl("line", { x1: x(row.ci_low), x2: x(row.ci_high), y1: yy, y2: yy, stroke: color, class: "ci-line" }));
        const dot = svgEl("circle", { cx: x(row.prevalence), cy: yy, r: 5.5, fill: color, class: "dot" });
        const label = idx ? "Selected week" : compareWeek;
        tip(dot, `<b>${theme}</b><br>${label}: ${fmtPct(row.prevalence)}<br>95% CI ${fmtPct(row.ci_low)}–${fmtPct(row.ci_high)}`);
        svg.append(dot);
      });
    });
    host.append(svg);

    const deltas = selected.map((row, i) => ({ row, delta: row.prevalence - comparison[i].prevalence }));
    const strongest = deltas.sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta))[0];
    const corrected = strongest.row.selected_vs_prior_bh;
    document.querySelector("#theme-callout").innerHTML = compareWeek === "Preceding week"
      ? `<strong>Largest shift: ${strongest.row.theme}</strong>${fmtPct(strongest.row.prevalence)} vs ${fmtPct(strongest.row.prevalence - strongest.delta)}. The raw p-value is ${strongest.row.selected_vs_prior_p.toFixed(3)}; after testing all seven themes, q = ${corrected.toFixed(3)}. That is not strong evidence.`
      : `<strong>Largest descriptive gap: ${strongest.row.theme}</strong>${fmtPct(strongest.row.prevalence)} in the selected week vs ${fmtPct(strongest.row.prevalence - strongest.delta)} in ${compareWeek.toLowerCase()}. This view is descriptive; the planned confirmatory comparison is the immediately preceding week.`;
  }

  document.querySelectorAll(".control button").forEach(button => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".control button").forEach(x => x.classList.toggle("active", x === button));
      renderThemes(button.dataset.week);
    });
  });

  const termChoices = ["gun", "war", "soldier", "ukraine", "nuclear", "bomb"];
  const labels = { "2021 comparison": "2021", "Preceding week": "Before", "Selected week": "Invasion week", "Following week": "After" };

  function renderTerm(term) {
    const host = document.querySelector("#term-chart");
    host.replaceChildren();
    const rows = data.eventTerms.filter(d => d.term === term);
    const width = Math.max(620, host.clientWidth || 760);
    const height = 350;
    const margin = { top: 25, right: 30, bottom: 62, left: 64 };
    const maxUpper = Math.max(...rows.map(d => d.ci_high));
    const yMax = Math.max(.04, Math.ceil(maxUpper * 100 / 2) * .02);
    const x = i => margin.left + i * ((width - margin.left - margin.right) / (rows.length - 1));
    const y = v => height - margin.bottom - (v / yMax) * (height - margin.top - margin.bottom);
    const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" });
    for (let i = 0; i <= 4; i++) {
      const value = yMax * i / 4;
      svg.append(svgEl("line", { x1: margin.left, x2: width - margin.right, y1: y(value), y2: y(value), class: "grid-line" }));
      svg.append(svgEl("text", { x: margin.left - 12, y: y(value) + 4, "text-anchor": "end", class: "axis-label" }, fmtPct(value)));
    }
    const path = rows.map((row, i) => `${i ? "L" : "M"}${x(i)},${y(row.prevalence)}`).join(" ");
    svg.append(svgEl("path", { d: path, fill: "none", stroke: colors.mint, "stroke-width": 3 }));
    rows.forEach((row, i) => {
      const selected = row.week === "Selected week";
      svg.append(svgEl("line", { x1: x(i), x2: x(i), y1: y(row.ci_low), y2: y(row.ci_high), stroke: selected ? colors.orange : colors.mint, "stroke-width": 2 }));
      const dot = svgEl("circle", { cx: x(i), cy: y(row.prevalence), r: selected ? 7 : 5, fill: selected ? colors.orange : colors.ink, stroke: colors.mint, "stroke-width": 2, class: "dot" });
      tip(dot, `<b>${term}</b><br>${labels[row.week]}: ${fmtPct(row.prevalence)} (${row.hits}/${row.documents})<br>95% CI ${fmtPct(row.ci_low)}–${fmtPct(row.ci_high)}`);
      svg.append(dot);
      svg.append(svgEl("text", { x: x(i), y: height - 25, "text-anchor": "middle", class: "axis-label" }, labels[row.week]));
    });
    host.append(svg);

    const selected = rows.find(d => d.week === "Selected week");
    const prior = rows.find(d => d.week === "Preceding week");
    const ratio = prior.prevalence ? selected.prevalence / prior.prevalence : Infinity;
    const ratioText = Number.isFinite(ratio) ? `${ratio.toFixed(1)}×` : "—";
    document.querySelector("#term-detail").innerHTML = `<small>SELECTED VS WEEK BEFORE</small><strong>${ratioText}</strong><p>${fmtPct(selected.prevalence)} vs ${fmtPct(prior.prevalence)}. Fisher’s exact p = ${selected.selected_vs_prior_p.toFixed(3)}; adjusted q = ${selected.selected_vs_prior_bh.toFixed(3)}.</p><small>${selected.hits} selected-week reports contained the exact term.</small>`;
  }

  const termHost = document.querySelector("#term-buttons");
  termChoices.forEach((term, i) => {
    const button = document.createElement("button");
    button.textContent = term;
    button.className = i === 0 ? "active" : "";
    button.addEventListener("click", () => {
      [...termHost.children].forEach(x => x.classList.toggle("active", x === button));
      renderTerm(term);
    });
    termHost.append(button);
  });

  function renderMonthly() {
    const host = document.querySelector("#monthly-chart");
    const width = Math.max(680, host.clientWidth || 780);
    const height = 470;
    const margin = { top: 30, right: 24, bottom: 52, left: 58 };
    const all = data.monthlyPublishedTopics.flatMap(s => s.values);
    const yMin = Math.floor(Math.min(...all.map(d => d.value)) * 2) / 2;
    const yMax = Math.ceil(Math.max(...all.map(d => d.value)) * 2) / 2;
    const n = data.monthlyPublishedTopics[0].values.length;
    const x = i => margin.left + i * ((width - margin.left - margin.right) / (n - 1));
    const y = v => height - margin.bottom - ((v - yMin) / (yMax - yMin)) * (height - margin.top - margin.bottom);
    const svg = svgEl("svg", { viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true" });
    for (let value = yMin; value <= yMax + .01; value += .5) {
      svg.append(svgEl("line", { x1: margin.left, x2: width - margin.right, y1: y(value), y2: y(value), class: "grid-line" }));
      svg.append(svgEl("text", { x: margin.left - 12, y: y(value) + 4, "text-anchor": "end", class: "axis-label" }, value.toFixed(1)));
    }
    const monthValues = data.monthlyPublishedTopics[0].values;
    monthValues.forEach((d, i) => {
      if (d.date.endsWith("-01") || d.date === "2022-02") {
        svg.append(svgEl("text", { x: x(i), y: height - 19, "text-anchor": "middle", class: "axis-label" }, d.date === "2022-02" ? "FEB ’22" : d.date.slice(0,4)));
      }
    });
    const invasionIndex = monthValues.findIndex(d => d.date === "2022-02");
    svg.append(svgEl("rect", { x: x(invasionIndex) - 7, y: margin.top, width: 14, height: height - margin.top - margin.bottom, fill: colors.orange, opacity: .13 }));
    svg.append(svgEl("text", { x: x(invasionIndex) - 10, y: margin.top + 12, "text-anchor": "end", class: "axis-label" }, "INVASION MONTH"));

    data.monthlyPublishedTopics.forEach((series, seriesIndex) => {
      const color = seriesIndex ? colors.orange : colors.blue;
      const path = series.values.map((d, i) => `${i ? "L" : "M"}${x(i)},${y(d.value)}`).join(" ");
      svg.append(svgEl("path", { d: path, fill: "none", stroke: color, "stroke-width": 3, "stroke-linejoin": "round" }));
      series.values.forEach((d, i) => {
        const dot = svgEl("circle", { cx: x(i), cy: y(d.value), r: 7, fill: "transparent", class: "dot" });
        tip(dot, `<b>${series.label}</b><br>${d.date}: ${d.value.toFixed(3)} z`);
        svg.append(dot);
      });
    });
    host.append(svg);
  }

  renderThemes("Preceding week");
  renderTerm("gun");
  renderMonthly();

  let resizeTimer;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      const activeWeek = document.querySelector(".control button.active").dataset.week;
      const activeTerm = document.querySelector("#term-buttons button.active").textContent;
      renderThemes(activeWeek);
      renderTerm(activeTerm);
      document.querySelector("#monthly-chart").replaceChildren();
      renderMonthly();
    }, 120);
  });
})();
