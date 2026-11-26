(() => {
  const D = window.DREAM_ATLAS;
  const N = D.ingridNetwork;
  const NS = "http://www.w3.org/2000/svg";
  const colors = ["#999ccc", "#5cc4e9", "#9d82f4", "#dfa152", "#f1ae43", "#ef7fb4", "#ff8066", "#5bc9be", "#87d254", "#86a9ed", "#dce64a", "#df84d7"];
  const short = ["Everyday stories", "Water & disasters", "Lucid & sleep", "Animals & demons", "Songs & food", "Romance", "Partners & family", "Recall & tips", "Places & maps", "Deceased grandparents", "Snakes", "Teeth"];
  let cohesionMetric = "retention";
  let selectedMix = 1;
  let selectedWord = 0;
  let activeScene = "city";
  let routeFrame = null;
  let actualPositions = [];
  let cityPositions = [];
  let adjacency = [];
  const sceneCopy = {
    city: ["01 / 05", "THE GLOBAL GRAPH", "102,653 REPORTS", "Before classification, every post is simply a point in the city.", "Color is withheld until the network structure is revealed."],
    route: ["02 / 05", "LOCAL GRAPH", "15 NEAREST NEIGHBORS", "One report lights its semantic neighborhood.", "Focus moves between high-degree posts while the global graph remains faintly visible."],
    atlas: ["03 / 05", "THE SEPARATION", "SCORE · K = 12", "The global graph separates into twelve fitted SCORE communities.", "Position, color, links, and hulls now encode the fitted structure."],
    islands: ["04 / 05", "THE ISLANDS", "SPECIALIST MOTIFS", "Small, concrete motifs pull away from the mainland.", "Teeth, snakes, deceased grandparents, and lucid experiences become legible."],
    bridges: ["05 / 05", "THE BRIDGES", "7 ABOVE-CHANCE PAIRS", "The partition has borders, not walls.", "Line width shows cross-community lift above the chance baseline."]
  };

  const $ = (id) => document.getElementById(id);
  const el = (name, attrs = {}) => {
    const node = document.createElementNS(NS, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    return node;
  };
  const fmt = (v, digits = 1) => Number(v).toLocaleString(undefined, { minimumFractionDigits: digits, maximumFractionDigits: digits });
  const tooltip = $("tooltip");
  const showTip = (event, html) => { tooltip.innerHTML = html; tooltip.style.left = `${event.clientX}px`; tooltip.style.top = `${event.clientY}px`; tooltip.classList.add("show"); };
  const hideTip = () => tooltip.classList.remove("show");
  const hullPath = (points, sx, sy) => points.map((p, i) => `${i ? "L" : "M"}${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(" ") + " Z";
  const centroid = (community) => {
    const nodes = N.post.nodes.filter((node) => node[2] === community);
    return [nodes.reduce((s, n) => s + n[0], 0) / nodes.length, nodes.reduce((s, n) => s + n[1], 0) / nodes.length];
  };

  function renderHero() {
    const svg = $("hero-network");
    const sx = (x) => 25 + x * 700, sy = (y) => 25 + (1 - y) * 570;
    N.post.hulls.forEach((hull, c) => svg.appendChild(el("path", { d: hullPath(hull, sx, sy), fill: colors[c], "fill-opacity": ".16", stroke: colors[c], "stroke-opacity": ".2", "stroke-width": "20", "stroke-linejoin": "round", class: "hero-hull" })));
    N.post.nodes.forEach(([x, y, c], i) => svg.appendChild(el("circle", { cx: sx(x), cy: sy(y), r: c > 8 ? 3.1 : 2.1, fill: colors[c], "fill-opacity": c === 0 ? ".48" : ".88", class: "hero-dot", style: `animation-delay:${Math.min(i * .0015, .65)}s` })));
  }

  function renderPostNetwork() {
    const svg = $("post-network");
    const nodes = N.post.nodes;
    const sx = (x) => 55 + x * 840, sy = (y) => 40 + (1 - y) * 600;
    actualPositions = nodes.map(([x, y]) => ({ x: sx(x), y: sy(y) }));
    cityPositions = nodes.map((_, i) => {
      const angle = i * 2.399963;
      const radius = 8.2 * Math.sqrt(i);
      return { x: 455 + Math.cos(angle) * radius * 1.12, y: 338 + Math.sin(angle) * radius * .74 };
    });
    adjacency = Array.from({ length: nodes.length }, () => []);
    N.post.edges.forEach(([a, b]) => { adjacency[a].push(b); adjacency[b].push(a); });
    const hulls = el("g", { class: "post-hulls" });
    N.post.hulls.forEach((hull, c) => {
      const shape = el("path", { d: hullPath(hull, sx, sy), fill: colors[c], "fill-opacity": ".14", stroke: colors[c], "stroke-opacity": ".2", "stroke-width": "24", "stroke-linejoin": "round", class: "post-hull", "data-community": c });
      shape.addEventListener("click", () => selectCommunity(c)); hulls.appendChild(shape);
    });
    svg.appendChild(hulls);
    const edges = el("g", { class: "post-edges" });
    N.post.edges.forEach(([a, b]) => edges.appendChild(el("line", { x1: cityPositions[a].x, y1: cityPositions[a].y, x2: cityPositions[b].x, y2: cityPositions[b].y, class: "post-edge", "data-a": nodes[a][2], "data-b": nodes[b][2], "data-ai": a, "data-bi": b })));
    svg.appendChild(edges);
    const dots = el("g", { class: "post-dots" });
    nodes.forEach(([,, c], i) => {
      const radius = 2.2 + Math.min(3.8, Math.sqrt(adjacency[i].length) * .45);
      const dot = el("circle", { cx: cityPositions[i].x, cy: cityPositions[i].y, r: radius.toFixed(2), fill: colors[c], class: "post-dot", "data-community": c, "data-index": i });
      dot.addEventListener("click", () => selectCommunity(c));
      dot.addEventListener("pointerenter", (event) => focusLocalGraph(i, event));
      dot.addEventListener("pointermove", (event) => showTip(event, `<b>${D.communities[c].label}</b><br>${adjacency[i].length} displayed semantic neighbors`));
      dot.addEventListener("pointerleave", () => { hideTip(); clearLocalGraph(); });
      dots.appendChild(dot);
    });
    svg.appendChild(dots);
    const labels = el("g", { class: "island-labels", display: "none" });
    [2, 9, 10, 11].forEach((c) => { const [x, y] = centroid(c); const label = el("text", { x: sx(x), y: sy(y) - 28, "text-anchor": "middle", class: "island-label" }); label.textContent = short[c]; labels.appendChild(label); });
    svg.appendChild(labels);
    const route = el("g", { class: "route-layer", display: "none" });
    route.appendChild(el("circle", { class: "route-ring", id: "route-ring", r: 12 }));
    route.appendChild(el("circle", { class: "route-train", id: "route-train", r: 6 }));
    svg.appendChild(route);
    renderBridgeLayer(svg, sx, sy);
    setupStory();
    applyScene("city");
  }

  function renderBridgeLayer(svg, sx, sy) {
    const group = el("g", { class: "bridge-layer", display: "none" });
    const points = D.communities.map((_, c) => { const [x, y] = centroid(c); return { x: sx(x), y: sy(y), c }; });
    const links = N.communityLinks.filter((d) => d.lift >= .9).sort((a, b) => a.lift - b.lift);
    links.forEach((link) => {
      const a = points[link.a], b = points[link.b];
      group.appendChild(el("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, "stroke-width": 1 + link.lift * 1.4 }));
      if (link.lift >= 1.1) { const t = el("text", { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 - 7, "text-anchor": "middle", class: "bridge-lift" }); t.textContent = `${link.lift.toFixed(1)}×`; group.appendChild(t); }
    });
    points.forEach((p) => {
      const r = 10 + Math.sqrt(D.communities[p.c].share) * 3.2;
      group.appendChild(el("circle", { cx: p.x, cy: p.y, r, fill: colors[p.c] }));
      const label = el("text", { x: p.x, y: p.y + r + 16, class: "bridge-label" }); label.textContent = short[p.c]; group.appendChild(label);
    });
    svg.appendChild(group);
  }

  function selectCommunity(id) {
    applyScene("atlas");
    document.querySelectorAll(".post-dot").forEach((n) => n.classList.toggle("dim", Number(n.dataset.community) !== id));
    document.querySelectorAll(".post-hull").forEach((n) => { n.classList.toggle("dim", Number(n.dataset.community) !== id); n.classList.toggle("active", Number(n.dataset.community) === id); });
    document.querySelectorAll(".post-edge").forEach((n) => n.classList.toggle("dim", Number(n.dataset.a) !== id && Number(n.dataset.b) !== id));
    const c = D.communities[id];
    $("scene-hud").innerHTML = `<span>COMMUNITY ${String(id + 1).padStart(2, "0")} · ${fmt(c.share)}% OF POSTS</span><strong>${c.label}</strong><p>${fmt(c.withinRetention, 0)}% link retention · ${fmt(c.withinLift, 2)}× chance-adjusted lift · ${c.words.slice(0, 5).join(" · ")}</p>`;
  }

  function setupStory() {
    const steps = [...document.querySelectorAll(".story-step")];
    let scheduled = false;
    const update = () => {
      scheduled = false;
      const center = window.innerHeight * .5;
      const closest = steps.map((step) => ({ step, distance: Math.abs(step.getBoundingClientRect().top + step.offsetHeight / 2 - center) })).sort((a, b) => a.distance - b.distance)[0].step;
      if (closest.dataset.scene !== activeScene) applyScene(closest.dataset.scene);
    };
    window.addEventListener("scroll", () => { if (!scheduled) { scheduled = true; requestAnimationFrame(update); } }, { passive: true });
    window.addEventListener("resize", update);
    update();
  }

  function applyScene(scene) {
    activeScene = scene;
    const svg = $("post-network");
    svg.setAttribute("class", `scene-${scene}`);
    document.querySelectorAll(".post-dot,.post-edge,.post-hull").forEach((n) => n.classList.remove("dim", "active", "local-focus", "local-neighbor"));
    const useCity = scene === "city" || scene === "route";
    const positions = useCity ? cityPositions : actualPositions;
    document.querySelectorAll(".post-dot").forEach((dot) => { const p = positions[Number(dot.dataset.index)]; dot.setAttribute("cx", p.x); dot.setAttribute("cy", p.y); });
    document.querySelectorAll(".post-edge").forEach((edge) => { const a = positions[Number(edge.dataset.ai)], b = positions[Number(edge.dataset.bi)]; edge.setAttribute("x1", a.x); edge.setAttribute("y1", a.y); edge.setAttribute("x2", b.x); edge.setAttribute("y2", b.y); });
    document.querySelector(".bridge-layer").setAttribute("display", scene === "bridges" ? "block" : "none");
    document.querySelector(".island-labels").setAttribute("display", scene === "islands" ? "block" : "none");
    if (scene === "islands") document.querySelectorAll('.post-dot[data-community="0"],.post-hull[data-community="0"]').forEach((n) => n.classList.add("dim"));
    const [count, name, tag, title, note] = sceneCopy[scene];
    $("scene-count").textContent = count; $("scene-name").textContent = name; $("story-progress").style.width = `${Number(count.slice(0, 2)) * 20}%`;
    $("scene-hud").innerHTML = `<span>${tag}</span><strong>${title}</strong><p>${note}</p>`;
    document.querySelectorAll(".story-step").forEach((step) => step.classList.toggle("active", step.dataset.scene === scene));
    if (routeFrame) cancelAnimationFrame(routeFrame);
    document.querySelector(".route-layer").setAttribute("display", scene === "route" ? "block" : "none");
    if (scene === "route") startRoute();
  }

  function startRoute() {
    const route = [];
    for (let c = 0; c < 12; c++) {
      const ids = N.post.nodes.map((node, i) => [node, i]).filter(([node]) => node[2] === c).map(([, i]) => i);
      route.push(ids.sort((a, b) => adjacency[b].length - adjacency[a].length)[0]);
    }
    const order = [0, 2, 7, 8, 3, 10, 9, 11, 6, 5, 1, 4];
    const points = order.map((c) => cityPositions[route[c]]);
    const train = $("route-train");
    const ring = $("route-ring");
    const begun = performance.now();
    let lastSegment = -1;
    const animate = (now) => {
      const progress = Math.min(.999, (now - begun) / 10000) * (points.length - 1);
      const segment = Math.floor(progress);
      const raw = progress - segment;
      const t = raw * raw * (3 - 2 * raw);
      const a = points[segment], b = points[Math.min(segment + 1, points.length - 1)];
      train.setAttribute("cx", a.x + (b.x - a.x) * t); train.setAttribute("cy", a.y + (b.y - a.y) * t);
      ring.setAttribute("cx", a.x + (b.x - a.x) * t); ring.setAttribute("cy", a.y + (b.y - a.y) * t); ring.setAttribute("r", 10 + 8 * Math.sin(raw * Math.PI)); ring.setAttribute("stroke-opacity", .75 - raw * .35);
      if (segment !== lastSegment) { focusLocalGraph(route[order[Math.min(segment, order.length - 1)]]); lastSegment = segment; }
      if (progress < points.length - 1 && activeScene === "route") routeFrame = requestAnimationFrame(animate);
    };
    routeFrame = requestAnimationFrame(animate);
  }

  function focusLocalGraph(index, event) {
    const local = new Set([index, ...adjacency[index]]);
    document.querySelectorAll(".post-dot").forEach((dot) => {
      const id = Number(dot.dataset.index);
      dot.classList.toggle("dim", !local.has(id));
      dot.classList.toggle("local-focus", id === index);
      dot.classList.toggle("local-neighbor", id !== index && local.has(id));
    });
    document.querySelectorAll(".post-edge").forEach((edge) => { const touches = Number(edge.dataset.ai) === index || Number(edge.dataset.bi) === index; edge.classList.toggle("dim", !touches); edge.classList.toggle("local-focus", touches); });
    if (event) $("scene-hud").innerHTML = `<span>LOCAL GRAPH · ${adjacency[index].length} NEIGHBORS</span><strong>${D.communities[N.post.nodes[index][2]].label}</strong><p>Hovering exposes only the immediate semantic neighborhood, following Obsidian’s local-graph pattern.</p>`;
  }

  function clearLocalGraph() {
    document.querySelectorAll(".post-dot,.post-edge").forEach((n) => n.classList.remove("dim", "local-focus", "local-neighbor"));
    if (activeScene === "islands") document.querySelectorAll('.post-dot[data-community="0"]').forEach((n) => n.classList.add("dim"));
    if (activeScene !== "route") {
      const [, , tag, title, note] = sceneCopy[activeScene];
      $("scene-hud").innerHTML = `<span>${tag}</span><strong>${title}</strong><p>${note}</p>`;
    }
  }

  function renderCohesion() {
    const svg = $("cohesion-chart"); svg.replaceChildren();
    const data = [...D.communities].sort((a, b) => cohesionMetric === "retention" ? b.withinRetention - a.withinRetention : b.withinLift - a.withinLift);
    const W = 900, H = 580, left = 225, right = 70, top = 22, bottom = 44;
    const scale = cohesionMetric === "retention" ? (v) => v / 100 : (v) => Math.log10(v) / Math.log10(150);
    const ticks = cohesionMetric === "retention" ? [0, 25, 50, 75, 100] : [1, 5, 25, 150];
    const x = (v) => left + scale(v) * (W - left - right), y = (i) => top + (i + .5) * (H - top - bottom) / data.length;
    ticks.forEach((v) => { svg.appendChild(el("line", { class: "grid-line", x1: x(v), x2: x(v), y1: top, y2: H - bottom })); const t = el("text", { class: "chart-label", x: x(v), y: H - 14, "text-anchor": "middle" }); t.textContent = cohesionMetric === "retention" ? `${v}%` : `${v}×`; svg.appendChild(t); });
    data.forEach((d, i) => {
      const value = cohesionMetric === "retention" ? d.withinRetention : d.withinLift;
      const lab = el("text", { class: "chart-label", x: left - 12, y: y(i) + 4, "text-anchor": "end" }); lab.textContent = d.label; svg.appendChild(lab);
      const bar = el("rect", { x: left, y: y(i) - 8, width: Math.max(2, x(value) - left), height: 16, rx: 2, fill: colors[d.id] });
      bar.addEventListener("click", () => updateCohesionCallout(d)); bar.addEventListener("pointermove", (event) => showTip(event, `<b>${d.label}</b><br>${fmt(d.withinRetention, 0)}% retention · ${fmt(d.withinLift, 2)}× lift`)); bar.addEventListener("pointerleave", hideTip); svg.appendChild(bar);
      const v = el("text", { class: "bar-value", x: Math.min(x(value) + 7, W - right + 8), y: y(i) + 4 }); v.textContent = cohesionMetric === "retention" ? `${fmt(value, 0)}%` : `${fmt(value, 2)}×`; svg.appendChild(v);
    });
  }

  function updateCohesionCallout(c) {
    $("cohesion-number").textContent = cohesionMetric === "retention" ? `${fmt(c.withinRetention, 0)}%` : `${fmt(c.withinLift, 2)}×`;
    $("cohesion-title").textContent = cohesionMetric === "retention" ? `of ${c.label.toLowerCase()} links stay inside` : `the chance-adjusted lift for ${c.label.toLowerCase()}`;
    $("cohesion-note").textContent = `This community is ${fmt(c.share)}% of posts. Its two cohesion numbers answer different questions and should be reported together.`;
    $("cohesion-formula").innerHTML = `<span>${fmt(c.share, 1)}% baseline</span><b>×</b><span>${fmt(c.withinLift, 2)} lift</span><b>=</b><span>${fmt(c.withinRetention, 1)}% retention</span>`;
  }

  function renderPurity() {
    const svg = $("purity-chart"), hist = N.purityHistogram, max = Math.max(...hist);
    const left = 54, right = 610, top = 28, bottom = 290, bw = (right - left) / hist.length;
    hist.forEach((count, i) => { const h = count / max * (bottom - top); const bar = el("rect", { x: left + i * bw + 1, y: bottom - h, width: bw - 2, height: h, rx: 2, fill: i < 10 ? "#9c82ff" : "#ff8066", "fill-opacity": i < 10 ? ".72" : ".95" }); bar.addEventListener("pointermove", (event) => showTip(event, `<b>${i * 5}–${(i + 1) * 5}% largest membership</b><br>${count.toLocaleString()} posts`)); bar.addEventListener("pointerleave", hideTip); svg.appendChild(bar); });
    [0, .5, 1].forEach((v) => { const t = el("text", { class: "chart-label", x: left + v * (right - left), y: bottom + 23, "text-anchor": "middle" }); t.textContent = `${v * 100}%`; svg.appendChild(t); });
    const axis = el("text", { class: "axis-title", x: (left + right) / 2, y: 345, "text-anchor": "middle" }); axis.textContent = "largest single-community membership"; svg.appendChild(axis);
    const note = el("text", { class: "hist-note", x: right, y: top + 15, "text-anchor": "end" }); note.textContent = "83.3% have no majority community"; svg.appendChild(note);
    $("mix-tabs").innerHTML = N.purityExamples.map((e, i) => `<button type="button" data-mix="${i}" aria-pressed="${i === selectedMix}">${["very mixed", "typical", "fairly pure", "very pure"][i]}</button>`).join("");
    $("mix-tabs").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { selectedMix = Number(b.dataset.mix); renderMix(); })); renderMix();
  }

  function renderMix() {
    $("mix-tabs").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.mix === String(selectedMix)));
    $("mix-range").value = selectedMix;
    const e = N.purityExamples[selectedMix]; const rows = e.mix.map((value, id) => ({ value, id })).filter((d) => d.value > .005).sort((a, b) => b.value - a.value);
    $("mix-example").innerHTML = `<p class="micro">LARGEST MEMBERSHIP · ${Math.round(e.purity * 100)}%</p><div class="mix-stack">${rows.map((d) => `<i style="width:${d.value * 100}%;background:${colors[d.id]}"></i>`).join("")}</div><div class="mix-rows">${rows.map((d) => `<div><i style="background:${colors[d.id]}"></i><span>${D.communities[d.id].label}</span><strong>${Math.round(d.value * 100)}%</strong></div>`).join("")}</div>`;
  }

  function renderBridgeList() {
    const links = N.communityLinks.filter((d) => d.lift >= .9).sort((a, b) => b.lift - a.lift);
    $("bridge-list").innerHTML = links.map((d, i) => `<div class="bridge-row" data-bridge="${i}"><span class="from">${D.communities[d.a].label}</span><strong>${d.lift.toFixed(1)}×</strong><span class="to">${D.communities[d.b].label}</span></div>`).join("");
    const svg = $("bridge-explorer");
    const points = D.communities.map((_, c) => { const [x, y] = centroid(c); return { x: 45 + x * 660, y: 28 + (1 - y) * 430, c }; });
    links.forEach((link, i) => {
      const a = points[link.a], b = points[link.b];
      const line = el("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, "stroke-width": 1 + link.lift * 1.25, class: "bridge-map-edge", "data-bridge": i, "data-a": link.a, "data-b": link.b });
      line.addEventListener("pointerenter", () => focusBridge(i)); line.addEventListener("pointerleave", clearBridge); svg.appendChild(line);
      const label = el("text", { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 - 7, class: "bridge-map-lift", "data-bridge": i }); label.textContent = `${link.lift.toFixed(1)}×`; svg.appendChild(label);
    });
    points.forEach((p) => {
      const g = el("g", { class: "bridge-map-node", "data-community": p.c });
      g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 7 + Math.sqrt(D.communities[p.c].share) * 3, fill: colors[p.c] }));
      const label = el("text", { x: p.x, y: p.y + 21, class: "bridge-map-label" }); label.textContent = short[p.c]; g.appendChild(label); svg.appendChild(g);
    });
    document.querySelectorAll(".bridge-row").forEach((row) => { const id = Number(row.dataset.bridge); row.addEventListener("pointerenter", () => focusBridge(id)); row.addEventListener("pointerleave", clearBridge); row.addEventListener("click", () => focusBridge(id)); });
  }

  function focusBridge(index) {
    const link = N.communityLinks.filter((d) => d.lift >= .9).sort((a, b) => b.lift - a.lift)[index];
    document.querySelectorAll(".bridge-row").forEach((row) => { row.classList.toggle("active", Number(row.dataset.bridge) === index); row.classList.toggle("dim", Number(row.dataset.bridge) !== index); });
    document.querySelectorAll(".bridge-map-edge").forEach((edge) => { edge.classList.toggle("active", Number(edge.dataset.bridge) === index); edge.classList.toggle("dim", Number(edge.dataset.bridge) !== index); });
    document.querySelectorAll(".bridge-map-node").forEach((node) => node.classList.toggle("dim", ![link.a, link.b].includes(Number(node.dataset.community))));
  }

  function clearBridge() {
    document.querySelectorAll(".bridge-row,.bridge-map-edge,.bridge-map-node").forEach((node) => node.classList.remove("active", "dim"));
  }

  function renderWordNetwork() {
    const svg = $("word-network"), W = N.words;
    const groups = Array.from({ length: 12 }, (_, c) => ({ c, ids: W.nodes.map((n, i) => [n, i]).filter(([n]) => n[2] === c).map(([, i]) => i), x: 110 + (c % 4) * 225, y: 112 + Math.floor(c / 4) * 205 }));
    const pos = {};
    groups.forEach((g) => g.ids.forEach((id, i) => { const a = -Math.PI / 2 + 2 * Math.PI * i / g.ids.length; pos[id] = { x: g.x + 56 * Math.cos(a), y: g.y + 56 * Math.sin(a), a }; }));
    groups.forEach((g) => { const h = el("circle", { cx: g.x, cy: g.y, r: 78, fill: colors[g.c], "fill-opacity": ".1", stroke: colors[g.c], "stroke-opacity": ".28", class: "word-hull", "data-community": g.c }); h.addEventListener("click", () => selectWordCommunity(g.c)); svg.appendChild(h); });
    W.edges.forEach(([a, b]) => svg.appendChild(el("line", { x1: pos[a].x, y1: pos[a].y, x2: pos[b].x, y2: pos[b].y, class: "word-edge", "data-a": W.nodes[a][2], "data-b": W.nodes[b][2] })));
    W.nodes.forEach((node, id) => { const [,, c, word] = node, p = pos[id], right = Math.cos(p.a) >= 0; const g = el("g", { class: "word-node", "data-community": c }); g.appendChild(el("circle", { cx: p.x, cy: p.y, r: 3.2, fill: colors[c] })); const t = el("text", { x: p.x + (right ? 6 : -6), y: p.y + 4, "text-anchor": right ? "start" : "end", fill: colors[c] }); t.textContent = word; g.appendChild(t); g.addEventListener("click", () => selectWordCommunity(c)); svg.appendChild(g); });
    groups.forEach((g) => { const t = el("text", { x: g.x, y: g.y - 84, "text-anchor": "middle", class: "word-group-label" }); t.textContent = N.wordNames[g.c]; svg.appendChild(t); }); selectWordCommunity(0);
  }

  function selectWordCommunity(id) {
    selectedWord = id;
    document.querySelectorAll(".word-node,.word-hull").forEach((n) => n.classList.toggle("dim", Number(n.dataset.community) !== id));
    document.querySelectorAll(".word-edge").forEach((n) => n.classList.toggle("dim", Number(n.dataset.a) !== id && Number(n.dataset.b) !== id));
    const words = N.words.nodes.filter((n) => n[2] === id).map((n) => n[3]);
    $("word-community-name").textContent = N.wordNames[id]; $("word-list").innerHTML = words.map((w) => `<span style="border-color:${colors[id]}">${w}</span>`).join("");
    $("word-note").textContent = `${fmt(N.wordSameCommunityShare * 100)}% of displayed word links stay within a word community, yet these groups agree very little with Topic-SCORE themes (ARI ${D.methodAgreement.wordVsThemeAri.toFixed(3)}).`;
  }

  function renderSpectrum() {
    const svg = $("spectrum-chart"), values = D.network.topEigenvalues.slice(0, 20); const W = 900, H = 460, left = 65, right = 35, top = 38, bottom = 60;
    const min = Math.min(...values) - 1, max = Math.max(...values) + 1; const x = (i) => left + i * (W - left - right) / (values.length - 1), y = (v) => H - bottom - (v - min) / (max - min) * (H - top - bottom);
    [35, 40, 45].forEach((v) => { svg.appendChild(el("line", { class: "grid-line", x1: left, x2: W - right, y1: y(v), y2: y(v) })); const t = el("text", { class: "chart-label", x: left - 10, y: y(v) + 4, "text-anchor": "end" }); t.textContent = v; svg.appendChild(t); });
    const p = values.map((v, i) => `${i ? "L" : "M"}${x(i)},${y(v)}`).join(" "); svg.appendChild(el("path", { d: p, class: "eigen-line" }));
    values.forEach((v, i) => { svg.appendChild(el("circle", { cx: x(i), cy: y(v), r: 4, class: "eigen-dot" })); if ([0, 4, 11, 19].includes(i)) { const t = el("text", { class: "chart-label", x: x(i), y: H - 30, "text-anchor": "middle" }); t.textContent = i + 1; svg.appendChild(t); } });
    [5, 12].forEach((k) => { svg.appendChild(el("line", { x1: x(k - 1), x2: x(k - 1), y1: top, y2: H - bottom, class: "k-marker", "stroke-opacity": k === 5 ? "1" : ".45" })); const t = el("text", { x: x(k - 1) + 7, y: top + (k === 5 ? 14 : 32), class: "k-label" }); t.textContent = k === 5 ? "eigengap → K=5" : "analysis uses K=12"; svg.appendChild(t); });
  }

  function setMethod(method) {
    $("method-tabs").querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", b.dataset.method === method));
    $("word-panel").hidden = method !== "words"; $("spectrum-panel").hidden = method !== "spectrum";
  }

  renderHero(); renderPostNetwork(); renderCohesion(); renderPurity(); renderBridgeList(); renderWordNetwork(); renderSpectrum();
  $("mix-range").addEventListener("input", (event) => { selectedMix = Number(event.target.value); renderMix(); });
  $("cohesion-tabs").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { cohesionMetric = b.dataset.metric; $("cohesion-tabs").querySelectorAll("button").forEach((n) => n.setAttribute("aria-pressed", n === b)); renderCohesion(); updateCohesionCallout(D.communities[11]); }));
  $("method-tabs").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => setMethod(b.dataset.method)));
})();
