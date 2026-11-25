(() => {
  const D = window.DREAM_ATLAS;
  const N = D.ingridNetwork;
  const NS = "http://www.w3.org/2000/svg";
  const colors = ["#9b9dcc", "#5bbce8", "#a081f4", "#dda052", "#f0b03f", "#ee78ad", "#ff7a61", "#59c8be", "#85d052", "#86a9ed", "#d7e342", "#df83d5"];
  let selectedCommunity = 0;
  let selectedWordCommunity = 0;
  let selectedMix = 1;

  const $ = (id) => document.getElementById(id);
  const svgEl = (name, attrs = {}) => {
    const node = document.createElementNS(NS, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  };
  const fmt = (value, digits = 1) => Number(value).toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  const tooltip = $("tooltip");
  const tip = (event, html) => { tooltip.innerHTML = html; tooltip.style.left = `${event.clientX}px`; tooltip.style.top = `${event.clientY}px`; tooltip.classList.add("show"); };
  const hideTip = () => tooltip.classList.remove("show");
  const path = (points, sx, sy) => points.map((point, i) => `${i ? "L" : "M"}${sx(point[0]).toFixed(1)},${sy(point[1]).toFixed(1)}`).join(" ") + " Z";

  $("hero-posts").textContent = D.meta.posts.toLocaleString();
  $("hero-same").textContent = `${fmt(N.post.same_comm_link_share * 100)}%`;
  $("hero-mixed").textContent = `${fmt(D.mixture.underHalf)}%`;
  $("under-half").textContent = `${fmt(D.mixture.underHalf)}%`;
  $("over-eighty").textContent = `${fmt(D.mixture.overEighty)}%`;
  $("hard-agree").textContent = `${fmt(D.mixture.hardAgreement)}%`;
  $("score-mod").textContent = D.network.scoreModularity.toFixed(3);
  $("post-ari").textContent = D.methodAgreement.postVsThemeAri.toFixed(3);
  $("word-ari").textContent = D.methodAgreement.wordVsThemeAri.toFixed(3);

  function renderPostNetwork() {
    const svg = $("post-network");
    const nodes = N.post.nodes;
    const sx = (x) => 40 + x * 680;
    const sy = (y) => 25 + (1 - y) * 490;
    N.post.hulls.forEach((hull, community) => {
      const shape = svgEl("path", { d: path(hull, sx, sy), fill: colors[community], "fill-opacity": ".15", stroke: colors[community], "stroke-opacity": ".24", "stroke-width": "22", "stroke-linejoin": "round", class: "post-hull", "data-community": community });
      shape.addEventListener("click", () => selectCommunity(community));
      svg.appendChild(shape);
    });
    const edges = svgEl("g", { class: "post-edges" });
    N.post.edges.forEach(([a, b]) => edges.appendChild(svgEl("line", { x1: sx(nodes[a][0]), y1: sy(nodes[a][1]), x2: sx(nodes[b][0]), y2: sy(nodes[b][1]), "data-a": nodes[a][2], "data-b": nodes[b][2] })));
    svg.appendChild(edges);
    nodes.forEach(([x, y, community]) => {
      const dot = svgEl("circle", { cx: sx(x), cy: sy(y), r: "3.8", fill: colors[community], class: "post-node", "data-community": community, tabindex: "0" });
      dot.addEventListener("click", () => selectCommunity(community));
      dot.addEventListener("pointermove", (event) => tip(event, `<b>${D.communities[community].label}</b><br>sampled post`));
      dot.addEventListener("pointerleave", hideTip);
      svg.appendChild(dot);
    });
    $("community-legend").innerHTML = D.communities.map((community, id) => `<button type="button" data-community="${id}"><i style="background:${colors[id]}"></i><span>${community.label}</span><strong>${fmt(community.share)}%</strong></button>`).join("");
    $("community-legend").querySelectorAll("button").forEach((button) => button.addEventListener("click", () => selectCommunity(Number(button.dataset.community))));
    selectCommunity(0);
  }

  function selectCommunity(id) {
    selectedCommunity = id;
    document.querySelectorAll(".post-node").forEach((node) => node.classList.toggle("dim", Number(node.dataset.community) !== id));
    document.querySelectorAll(".post-hull").forEach((node) => node.classList.toggle("active", Number(node.dataset.community) === id));
    document.querySelectorAll(".post-edges line").forEach((line) => line.classList.toggle("dim", Number(line.dataset.a) !== id && Number(line.dataset.b) !== id));
    document.querySelectorAll("#community-legend button").forEach((button) => button.classList.toggle("active", Number(button.dataset.community) === id));
    const c = D.communities[id];
    $("community-detail").innerHTML = `<span class="community-id">COMMUNITY ${String(id + 1).padStart(2, "0")}</span><h3>${c.label}</h3><div class="detail-share">${fmt(c.share)}% <small>of all posts</small></div><div class="word-list">${c.words.slice(0, 9).map((word) => `<span>${word}</span>`).join("")}</div><div class="detail-measures"><div><span>Within-community link lift</span><strong>${fmt(c.withinLift, 2)}×</strong></div><div><span>Question / help posts</span><strong>${fmt(c.questionShare)}%</strong></div><div><span>Nightmare flair</span><strong>${fmt(c.nightmareShare)}%</strong></div><div><span>Closest Topic-SCORE theme</span><strong>${fmt(c.topThemeShare)}%</strong></div></div><p class="detail-signal">${c.withinLift > 40 ? "A tiny but extremely cohesive specialist island." : c.withinLift < 3 ? "A broad, heterogeneous community that connects much of the map." : "A recognizable community with meaningful internal concentration."}</p>`;
  }

  function renderCohesion() {
    const svg = $("cohesion-chart");
    const data = [...D.communities].sort((a, b) => b.withinLift - a.withinLift);
    const W = 980, H = 560, left = 235, right = 75, top = 24, bottom = 44;
    const max = 150;
    const x = (v) => left + v / max * (W - left - right);
    const y = (i) => top + (i + .5) * (H - top - bottom) / data.length;
    [0, 50, 100, 150].forEach((value) => {
      svg.appendChild(svgEl("line", { class: "grid-line", x1: x(value), x2: x(value), y1: top, y2: H - bottom }));
      const label = svgEl("text", { class: "chart-label", x: x(value), y: H - 14, "text-anchor": "middle" }); label.textContent = `${value}×`; svg.appendChild(label);
    });
    data.forEach((d, i) => {
      const label = svgEl("text", { class: "chart-label", x: left - 12, y: y(i) + 4, "text-anchor": "end" }); label.textContent = d.label; svg.appendChild(label);
      const width = x(d.withinLift) - left;
      const bar = svgEl("rect", { x: left, y: y(i) - 8, width, height: 16, rx: 3, fill: colors[d.id] });
      bar.addEventListener("pointermove", (event) => tip(event, `<b>${d.label}</b><br>${fmt(d.withinLift, 2)}× within-community lift<br>${fmt(d.share)}% of posts`)); bar.addEventListener("pointerleave", hideTip); svg.appendChild(bar);
      const value = svgEl("text", { class: "bar-value", x: Math.min(x(d.withinLift) + 8, W - right + 5), y: y(i) + 4 }); value.textContent = `${fmt(d.withinLift, 2)}×`; svg.appendChild(value);
    });
  }

  function renderPurity() {
    const svg = $("purity-chart");
    const hist = N.purityHistogram;
    const max = Math.max(...hist);
    const left = 48, right = 530, top = 24, bottom = 270;
    const bw = (right - left) / hist.length;
    hist.forEach((count, i) => {
      const height = count / max * (bottom - top);
      const rect = svgEl("rect", { x: left + i * bw + 1, y: bottom - height, width: bw - 2, height, fill: i < 10 ? "#9a7cf3" : "#f07b61", rx: 2 });
      rect.addEventListener("pointermove", (event) => tip(event, `<b>${i * 5}–${(i + 1) * 5}% largest membership</b><br>${count.toLocaleString()} posts`)); rect.addEventListener("pointerleave", hideTip); svg.appendChild(rect);
    });
    [0, .5, 1].forEach((value) => { const label = svgEl("text", { class: "chart-label", x: left + value * (right - left), y: bottom + 22, "text-anchor": "middle" }); label.textContent = `${value * 100}%`; svg.appendChild(label); });
    const axis = svgEl("text", { class: "axis-title", x: (left + right) / 2, y: 318, "text-anchor": "middle" }); axis.textContent = "largest single-community membership"; svg.appendChild(axis);
    const note = svgEl("text", { class: "hist-note", x: right, y: top + 16, "text-anchor": "end" }); note.textContent = `${fmt(D.mixture.underHalf)}% below 50%`; svg.appendChild(note);
    $("mix-tabs").innerHTML = N.purityExamples.map((example, i) => `<button type="button" data-mix="${i}" aria-pressed="${i === selectedMix}">${["Very mixed", "Typical", "Fairly pure", "Very pure"][i]}</button>`).join("");
    $("mix-tabs").querySelectorAll("button").forEach((button) => button.addEventListener("click", () => { selectedMix = Number(button.dataset.mix); renderMixExample(); }));
    renderMixExample();
  }

  function renderMixExample() {
    const example = N.purityExamples[selectedMix];
    $("mix-tabs").querySelectorAll("button").forEach((button) => button.setAttribute("aria-pressed", button.dataset.mix === String(selectedMix)));
    const rows = example.mix.map((value, id) => ({ value, id })).filter((d) => d.value > .005).sort((a, b) => b.value - a.value);
    $("mix-example").innerHTML = `<p class="mini-label">LARGEST SHARE · ${Math.round(example.purity * 100)}%</p><div class="stacked-bar">${rows.map((d) => `<i style="width:${d.value * 100}%;background:${colors[d.id]}" title="${D.communities[d.id].label}: ${Math.round(d.value * 100)}%"></i>`).join("")}</div><div class="mix-rows">${rows.map((d) => `<div><i style="background:${colors[d.id]}"></i><span>${D.communities[d.id].label}</span><strong>${Math.round(d.value * 100)}%</strong></div>`).join("")}</div>`;
  }

  function renderWordNetwork() {
    const svg = $("word-network");
    const W = N.words;
    const groups = Array.from({ length: 12 }, (_, community) => ({ community, ids: W.nodes.map((node, id) => [node, id]).filter(([node]) => node[2] === community).map(([, id]) => id) }));
    const cells = groups.map((g, i) => ({ ...g, x: 105 + (i % 4) * 200, y: 110 + Math.floor(i / 4) * 195 }));
    const positions = {};
    cells.forEach((group) => group.ids.forEach((id, i) => { const angle = -Math.PI / 2 + 2 * Math.PI * i / group.ids.length; positions[id] = { x: group.x + 54 * Math.cos(angle), y: group.y + 54 * Math.sin(angle), angle }; }));
    cells.forEach((group) => { const circle = svgEl("circle", { cx: group.x, cy: group.y, r: 76, fill: colors[group.community], "fill-opacity": ".11", stroke: colors[group.community], "stroke-opacity": ".32", class: "word-hull", "data-community": group.community }); circle.addEventListener("click", () => selectWordCommunity(group.community)); svg.appendChild(circle); });
    const edgeGroup = svgEl("g", { class: "word-edges" });
    W.edges.forEach(([a, b]) => edgeGroup.appendChild(svgEl("line", { x1: positions[a].x, y1: positions[a].y, x2: positions[b].x, y2: positions[b].y, "data-a": W.nodes[a][2], "data-b": W.nodes[b][2] })));
    svg.appendChild(edgeGroup);
    W.nodes.forEach((node, id) => {
      const [,, community, word] = node; const p = positions[id]; const right = Math.cos(p.angle) >= 0;
      const group = svgEl("g", { class: "word-node", "data-community": community, tabindex: "0" });
      group.appendChild(svgEl("circle", { cx: p.x, cy: p.y, r: 3.5, fill: colors[community] }));
      const label = svgEl("text", { x: p.x + (right ? 6 : -6), y: p.y + 4, "text-anchor": right ? "start" : "end", fill: colors[community] }); label.textContent = word; group.appendChild(label);
      group.addEventListener("click", () => selectWordCommunity(community)); svg.appendChild(group);
    });
    cells.forEach((group) => { const label = svgEl("text", { x: group.x, y: group.y - 82, "text-anchor": "middle", class: "word-group-label" }); label.textContent = N.wordNames[group.community]; svg.appendChild(label); });
    selectWordCommunity(0);
  }

  function selectWordCommunity(id) {
    selectedWordCommunity = id;
    document.querySelectorAll(".word-node,.word-hull").forEach((node) => node.classList.toggle("dim", Number(node.dataset.community) !== id));
    document.querySelectorAll(".word-edges line").forEach((line) => line.classList.toggle("dim", Number(line.dataset.a) !== id && Number(line.dataset.b) !== id));
    const words = N.words.nodes.filter((node) => node[2] === id).map((node) => node[3]);
    $("word-community-name").textContent = N.wordNames[id];
    $("word-list").innerHTML = words.map((word) => `<span style="border-color:${colors[id]}">${word}</span>`).join("");
    $("word-note").textContent = `These ${words.length} words cluster by co-occurrence. This word community is not meant to match post community ${id + 1}; the two graphs encode different relations.`;
  }

  renderPostNetwork();
  renderCohesion();
  renderPurity();
  renderWordNetwork();
})();
