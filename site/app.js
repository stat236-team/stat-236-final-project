(() => {
  const D = window.DREAM_ATLAS;
  const NS = "http://www.w3.org/2000/svg";
  const colors = ["#8f91c8", "#5ec5e8", "#9a7cf3", "#dfa151", "#efae45", "#ee79ae", "#f07b61", "#59c8be", "#83cf58", "#86a9ed", "#d8e54b", "#df83d5"];
  const positions = [
    [430, 275], [220, 150], [655, 145], [710, 340], [235, 390], [555, 430],
    [785, 245], [90, 310], [805, 440], [92, 108], [425, 485], [842, 90]
  ];
  let selectedCommunity = 0;
  let selectedMotif = "sleep paralysis";
  let longRunGroup = "motif";

  const $ = (id) => document.getElementById(id);
  const svgEl = (name, attrs = {}) => {
    const el = document.createElementNS(NS, name);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
    return el;
  };
  const fmt = (n, digits = 1) => Number(n).toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: digits });
  const tooltip = $("tooltip");
  const showTip = (event, html) => {
    tooltip.innerHTML = html;
    tooltip.style.left = `${event.clientX}px`;
    tooltip.style.top = `${event.clientY}px`;
    tooltip.classList.add("show");
  };
  const hideTip = () => tooltip.classList.remove("show");

  $("hero-posts").textContent = D.meta.posts.toLocaleString();
  $("hero-mixed").textContent = `${fmt(D.mixture.underHalf)}%`;
  $("hero-ari").textContent = D.methodAgreement.postVsThemeAri.toFixed(3);
  $("score-mod").textContent = D.network.scoreModularity.toFixed(3);
  $("post-theme-ari").textContent = D.methodAgreement.postVsThemeAri.toFixed(3);
  $("word-nmi").textContent = D.methodAgreement.wordVsThemeNmi.toFixed(3);
  $("mixed-value").textContent = `${fmt(D.mixture.underHalf)}%`;
  $("pure-value").textContent = `${fmt(D.mixture.overEighty)}%`;
  requestAnimationFrame(() => $("mixed-bar").style.width = `${D.mixture.underHalf}%`);

  function wrapLabel(text, max = 18) {
    const words = text.split(" ");
    const lines = [""];
    words.forEach((word) => {
      const last = lines.length - 1;
      if ((lines[last] + " " + word).trim().length > max) lines.push(word);
      else lines[last] = (lines[last] + " " + word).trim();
    });
    return lines.slice(0, 3);
  }

  function renderBubbles() {
    const svg = $("bubble-map");
    D.communities.forEach((c, i) => {
      const [x, y] = positions[i];
      const radius = 24 + Math.sqrt(c.share / D.communities[0].share) * 118;
      const g = svgEl("g", { class: `community-bubble${i === selectedCommunity ? " active" : ""}`, role: "button", tabindex: "0", "aria-label": `${c.label}, ${fmt(c.share)} percent of posts`, transform: `translate(${x} ${y})`, "data-id": i });
      g.appendChild(svgEl("circle", { r: radius, fill: colors[i], "fill-opacity": i === 0 ? ".48" : ".72" }));
      const lines = wrapLabel(c.label, radius > 55 ? 19 : 12);
      lines.forEach((line, lineIndex) => {
        const t = svgEl("text", { y: (lineIndex - (lines.length - 1) / 2) * 16 - 4, "font-size": radius > 55 ? "13" : "10" });
        t.textContent = line;
        g.appendChild(t);
      });
      const share = svgEl("text", { class: "bubble-share", y: (lines.length / 2) * 16 + 10 });
      share.textContent = `${fmt(c.share)}%`;
      g.appendChild(share);
      g.addEventListener("click", () => selectCommunity(i));
      g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectCommunity(i); } });
      g.addEventListener("pointermove", (e) => showTip(e, `<b>${c.label}</b><br>${fmt(c.share)}% of posts`));
      g.addEventListener("pointerleave", hideTip);
      svg.appendChild(g);
    });
  }

  function selectCommunity(id) {
    selectedCommunity = id;
    document.querySelectorAll(".community-bubble").forEach((node) => {
      const current = Number(node.dataset.id) === id;
      node.classList.toggle("active", current);
      node.classList.toggle("inactive", !current);
    });
    renderCommunityDetail();
    renderTimeline();
  }

  function renderCommunityDetail() {
    const c = D.communities[selectedCommunity];
    const direction = c.covidChange >= 0 ? "+" : "";
    $("community-detail").innerHTML = `
      <span class="community-id">COMMUNITY ${String(c.id + 1).padStart(2, "0")}</span>
      <h3>${c.label}</h3>
      <div class="detail-share">${fmt(c.share)}% <small>of posts</small></div>
      <div class="word-list">${c.words.slice(0, 8).map((w) => `<span>${w}</span>`).join("")}</div>
      <div class="detail-measures">
        <div><span>Question / help posts</span><strong>${fmt(c.questionShare)}%</strong></div>
        <div><span>Nightmare flair</span><strong>${fmt(c.nightmareShare)}%</strong></div>
        <div><span>Closest text theme</span><strong>${fmt(c.topThemeShare)}%</strong></div>
        <div><span>COVID share change</span><strong>${direction}${fmt(c.covidChange, 2)} pts</strong></div>
      </div>
      <p class="detail-signal ${c.beyondPlacebos ? "good" : ""}">${c.beyondPlacebos ? "This change exceeds every matched placebo window." : `This change stays inside the placebo range (±${fmt(c.placeboMax, 2)} pts).`}</p>`;
  }

  function linePath(points) {
    return points.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
  }

  function renderTimeline() {
    const svg = $("timeline");
    svg.replaceChildren();
    const c = D.communities[selectedCommunity];
    $("timeline-title").textContent = c.label;
    const values = D.monthly.map((d) => d.shares[selectedCommunity]);
    const W = 980, H = 310, m = { l: 60, r: 18, t: 18, b: 42 };
    const yMax = Math.max(...values) * 1.12;
    const x = (i) => m.l + i * (W - m.l - m.r) / (values.length - 1);
    const y = (v) => H - m.b - v / yMax * (H - m.t - m.b);
    const covidStart = D.monthly.findIndex((d) => d.month === "2020-03");
    const covidEnd = D.monthly.findIndex((d) => d.month === "2020-06");
    svg.appendChild(svgEl("rect", { x: x(covidStart) - 8, y: m.t, width: x(covidEnd) - x(covidStart) + 16, height: H - m.t - m.b, fill: "#f07b61", "fill-opacity": ".14" }));
    for (let i = 0; i <= 4; i++) {
      const value = yMax * i / 4;
      const yy = y(value);
      svg.appendChild(svgEl("line", { class: "grid-line", x1: m.l, x2: W - m.r, y1: yy, y2: yy }));
      const label = svgEl("text", { class: "chart-label", x: m.l - 10, y: yy + 4, "text-anchor": "end" });
      label.textContent = `${fmt(value)}%`;
      svg.appendChild(label);
    }
    [0, 12, 24, 36, 47].forEach((i) => {
      const label = svgEl("text", { class: "chart-label", x: x(i), y: H - 14, "text-anchor": i === 0 ? "start" : i === 47 ? "end" : "middle" });
      label.textContent = D.monthly[i].month.slice(0, 4);
      svg.appendChild(label);
    });
    svg.appendChild(svgEl("path", { d: linePath(values.map((v, i) => [x(i), y(v)])), fill: "none", stroke: colors[selectedCommunity], "stroke-width": "4", "stroke-linejoin": "round", "stroke-linecap": "round" }));
    values.forEach((v, i) => {
      const point = svgEl("circle", { cx: x(i), cy: y(v), r: "9", fill: "transparent", tabindex: "0", role: "button", "aria-label": `${D.monthly[i].month}: ${fmt(v, 2)} percent` });
      point.addEventListener("pointermove", (e) => showTip(e, `<b>${D.monthly[i].month}</b><br>${fmt(v, 2)}%`));
      point.addEventListener("pointerleave", hideTip);
      svg.appendChild(point);
    });
  }

  function renderChange() {
    const svg = $("change-chart");
    const data = [...D.communities].sort((a, b) => b.covidChange - a.covidChange);
    const W = 980, H = 570, m = { l: 230, r: 70, t: 34, b: 42 };
    const max = 2.35;
    const x = (v) => m.l + (v + max) / (2 * max) * (W - m.l - m.r);
    const row = (i) => m.t + i * (H - m.t - m.b) / data.length + 18;
    [-2, -1, 0, 1, 2].forEach((v) => {
      svg.appendChild(svgEl("line", { class: "grid-line", x1: x(v), x2: x(v), y1: m.t, y2: H - m.b }));
      const label = svgEl("text", { class: "chart-label", x: x(v), y: H - 14, "text-anchor": "middle" });
      label.textContent = `${v > 0 ? "+" : ""}${v} pts`;
      svg.appendChild(label);
    });
    data.forEach((d, i) => {
      const yy = row(i);
      const name = svgEl("text", { class: "chart-label", x: m.l - 14, y: yy + 4, "text-anchor": "end" });
      name.textContent = d.label;
      svg.appendChild(name);
      svg.appendChild(svgEl("line", { x1: x(-d.placeboMax), x2: x(d.placeboMax), y1: yy, y2: yy, stroke: "#b5b2c9", "stroke-opacity": ".5", "stroke-width": "7", "stroke-linecap": "round" }));
      const dot = svgEl("circle", { cx: x(d.covidChange), cy: yy, r: d.beyondPlacebos ? "7" : "5", fill: d.beyondPlacebos ? "#d8e54b" : "#9a7cf3", tabindex: "0", role: "button", "aria-label": `${d.label}: ${d.covidChange} percentage points, placebo maximum ${d.placeboMax}` });
      dot.addEventListener("pointermove", (e) => showTip(e, `<b>${d.label}</b><br>COVID: ${d.covidChange > 0 ? "+" : ""}${fmt(d.covidChange, 2)} pts<br>Placebo range: ±${fmt(d.placeboMax, 2)}`));
      dot.addEventListener("pointerleave", hideTip);
      svg.appendChild(dot);
      if (d.beyondPlacebos) {
        const mark = svgEl("text", { x: x(d.covidChange) + (d.covidChange >= 0 ? 13 : -13), y: yy + 4, fill: "#d8e54b", "font-family": "DM Mono", "font-size": "11", "text-anchor": d.covidChange >= 0 ? "start" : "end" });
        mark.textContent = "beyond all";
        svg.appendChild(mark);
      }
    });
  }

  function motifGraph() {
    const svg = $("motif-network");
    const pairs = D.motifPairs.filter((d) => d.lift >= 3);
    const names = [...new Set(pairs.flatMap((d) => [d.source, d.target]))];
    const nodes = names.map((name, i) => ({ name, x: 380 + Math.cos(i * 2.399) * (120 + (i % 4) * 34), y: 280 + Math.sin(i * 2.399) * (110 + (i % 3) * 45), vx: 0, vy: 0 }));
    const byName = Object.fromEntries(nodes.map((n) => [n.name, n]));
    for (let iter = 0; iter < 260; iter++) {
      for (let i = 0; i < nodes.length; i++) for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j];
        let dx = b.x - a.x, dy = b.y - a.y, dist2 = dx * dx + dy * dy || 1;
        const force = 550 / dist2;
        a.vx -= dx * force; a.vy -= dy * force; b.vx += dx * force; b.vy += dy * force;
      }
      pairs.forEach((p) => {
        const a = byName[p.source], b = byName[p.target];
        const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy) || 1;
        const force = (dist - 105) * .0025;
        a.vx += dx / dist * force; a.vy += dy / dist * force; b.vx -= dx / dist * force; b.vy -= dy / dist * force;
      });
      nodes.forEach((n) => {
        n.vx += (380 - n.x) * .0008; n.vy += (280 - n.y) * .0008;
        n.vx *= .82; n.vy *= .82; n.x = Math.max(68, Math.min(692, n.x + n.vx)); n.y = Math.max(55, Math.min(505, n.y + n.vy));
      });
    }
    pairs.forEach((p) => {
      const a = byName[p.source], b = byName[p.target];
      const line = svgEl("line", { class: "motif-edge", x1: a.x, y1: a.y, x2: b.x, y2: b.y, "stroke-width": Math.max(1, (p.lift - 2) * .8), "data-source": p.source, "data-target": p.target });
      svg.appendChild(line);
    });
    nodes.forEach((n) => {
      const degree = pairs.filter((p) => p.source === n.name || p.target === n.name).length;
      const g = svgEl("g", { class: `motif-node${n.name === selectedMotif ? " active" : ""}`, transform: `translate(${n.x} ${n.y})`, tabindex: "0", role: "button", "aria-label": n.name, "data-name": n.name });
      g.appendChild(svgEl("circle", { r: 15 + degree * 2.4 }));
      const lines = wrapLabel(n.name, 16);
      lines.forEach((line, i) => { const t = svgEl("text", { y: (i - (lines.length - 1) / 2) * 12 + 4 }); t.textContent = line; g.appendChild(t); });
      g.addEventListener("click", () => selectMotif(n.name));
      g.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); selectMotif(n.name); } });
      svg.appendChild(g);
    });
    selectMotif(selectedMotif);
  }

  function selectMotif(name) {
    selectedMotif = name;
    const links = D.motifPairs.filter((p) => p.source === name || p.target === name).sort((a, b) => b.lift - a.lift);
    $("motif-name").textContent = name;
    $("motif-links").innerHTML = links.length ? links.map((p) => `<div class="motif-link-row"><span>${p.source === name ? p.target : p.source}</span><strong>${fmt(p.lift, 2)}×</strong></div>`).join("") : `<p class="caveat">No pair above the display threshold.</p>`;
    document.querySelectorAll(".motif-node").forEach((node) => {
      const connected = node.dataset.name === name || links.some((p) => p.source === node.dataset.name || p.target === node.dataset.name);
      node.classList.toggle("active", node.dataset.name === name);
      node.classList.toggle("dim", !connected);
    });
    document.querySelectorAll(".motif-edge").forEach((edge) => edge.classList.toggle("active", edge.dataset.source === name || edge.dataset.target === name));
  }

  function renderLongRunTabs() {
    const labels = { motif: "Dream content", person: "People", tone: "Tone" };
    $("long-run-tabs").innerHTML = Object.entries(labels).map(([key, label]) => `<button type="button" data-group="${key}" aria-pressed="${key === longRunGroup}">${label}</button>`).join("");
    $("long-run-tabs").querySelectorAll("button").forEach((button) => button.addEventListener("click", () => {
      longRunGroup = button.dataset.group;
      renderLongRunTabs(); renderLongRun();
    }));
  }

  function renderLongRun() {
    const svg = $("long-run-chart"); svg.replaceChildren();
    const all = D.longRun.filter((d) => d.group === longRunGroup);
    const up = [...all].sort((a, b) => b.percentChange - a.percentChange).slice(0, 6);
    const down = [...all].sort((a, b) => a.percentChange - b.percentChange).slice(0, 6);
    const data = [...up, ...down.filter((d) => !up.includes(d))].sort((a, b) => b.percentChange - a.percentChange);
    const W = 980, H = 540, m = { l: 210, r: 80, t: 30, b: 46 };
    const bound = Math.max(32, ...data.map((d) => Math.abs(d.percentChange))) * 1.1;
    const x = (v) => m.l + (v + bound) / (2 * bound) * (W - m.l - m.r);
    const y = (i) => m.t + i * (H - m.t - m.b) / data.length + 15;
    [-bound, -bound / 2, 0, bound / 2, bound].forEach((v) => {
      svg.appendChild(svgEl("line", { class: "grid-line", x1: x(v), x2: x(v), y1: m.t, y2: H - m.b }));
      const t = svgEl("text", { class: "chart-label", x: x(v), y: H - 14, "text-anchor": "middle" }); t.textContent = `${v > 0 ? "+" : ""}${Math.round(v)}%`; svg.appendChild(t);
    });
    data.forEach((d, i) => {
      const yy = y(i), xx = x(d.percentChange), zero = x(0);
      const label = svgEl("text", { class: "chart-label", x: m.l - 12, y: yy + 4, "text-anchor": "end" }); label.textContent = d.label; svg.appendChild(label);
      svg.appendChild(svgEl("rect", { x: Math.min(zero, xx), y: yy - 8, width: Math.max(2, Math.abs(xx - zero)), height: 16, fill: d.percentChange >= 0 ? "#f07b61" : "#5ec5e8", rx: "2" }));
      const value = svgEl("text", { x: xx + (d.percentChange >= 0 ? 8 : -8), y: yy + 4, fill: "#1d211f", "font-family": "DM Mono", "font-size": "11", "text-anchor": d.percentChange >= 0 ? "start" : "end" }); value.textContent = `${d.percentChange > 0 ? "+" : ""}${fmt(d.percentChange)}%`; svg.appendChild(value);
    });
  }

  renderBubbles();
  renderCommunityDetail();
  renderTimeline();
  renderChange();
  motifGraph();
  renderLongRunTabs();
  renderLongRun();
})();
