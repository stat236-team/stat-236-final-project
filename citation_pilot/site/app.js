(() => {
  "use strict";
  const data = window.CITATION_PILOT;
  const svg = document.querySelector("#network");
  const detail = document.querySelector("#detail");
  const live = document.querySelector("#live-count");
  const ns = "http://www.w3.org/2000/svg";
  const short = {
    attention: "Attention",
    bert: "BERT",
    xlnet: "XLNet",
    roberta: "RoBERTa",
    t5: "T5",
    gpt3: "GPT-3",
    lora: "LoRA",
    instructgpt: "InstructGPT",
    palm: "PaLM",
    llama: "LLaMA",
    gpt4: "GPT-4",
    llama2: "Llama 2"
  };
  let threshold = 5000;
  let intent = "all";
  let selectedNode = null;
  let selectedEdge = null;

  const el = (name, attrs = {}, text = "") => {
    const node = document.createElementNS(ns, name);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (text) node.textContent = text;
    return node;
  };
  const paperMap = Object.fromEntries(data.papers.map(paper => [paper.slug, paper]));
  const contextMap = new Map();
  data.contexts.forEach(row => {
    const key = `${row.source}->${row.target}`;
    if (!contextMap.has(key)) contextMap.set(key, []);
    contextMap.get(key).push(row);
  });

  function edgeClass(value) {
    if (value === "method/uses") return "method";
    if (value === "result/compare") return "result";
    return "background";
  }

  function visibleData() {
    const papers = data.papers.filter(p => p.citations >= threshold);
    const ids = new Set(papers.map(p => p.slug));
    const edges = data.edges.filter(e => ids.has(e.source) && ids.has(e.target) && (intent === "all" || e.primary_intent_auto === intent));
    return { papers, edges };
  }

  function showPaper(paper, edges) {
    const incoming = edges.filter(e => e.target === paper.slug).length;
    const outgoing = edges.filter(e => e.source === paper.slug).length;
    detail.innerHTML = `<p class="detail-label">PAPER · ${paper.year}</p><h2>${short[paper.slug]}</h2><p>${paper.title}</p><span class="intent">${paper.citations.toLocaleString()} citations</span><p class="micro">${incoming} incoming and ${outgoing} outgoing edges in the current view. Click a colored arrow for its citation context.</p>`;
  }

  function showEdge(edge) {
    const contexts = contextMap.get(`${edge.source}->${edge.target}`) || [];
    const first = contexts[0];
    const snippet = first ? first.context : "No citation sentence was recovered.";
    const clipped = snippet.length > 520 ? `${snippet.slice(0, 517)}…` : snippet;
    detail.innerHTML = `<p class="detail-label">CITATION EDGE · ${edge.contexts_found} CONTEXT${edge.contexts_found === 1 ? "" : "S"}</p><h2>${short[edge.source]} → ${short[edge.target]}</h2><span class="intent">${edge.primary_intent_auto.replace("/", " / ")}</span><p class="context">“${clipped}”</p><p class="micro">Automatic context counts: ${edge.method_contexts} method · ${edge.result_contexts} comparison · ${edge.background_contexts} background. Human validation is still required.</p>`;
  }

  function draw() {
    const { papers, edges } = visibleData();
    svg.replaceChildren();
    const width = 1120;
    const height = window.innerWidth < 560 ? 760 : 620;
    const top = 65;
    const bottom = 45;
    const left = 72;
    const right = 70;
    const years = [2017, 2018, 2019, 2020, 2021, 2022, 2023];
    const x = year => left + (year - 2017) * ((width - left - right) / 6);
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const defs = el("defs");
    ["method", "result", "background"].forEach(kind => {
      const marker = el("marker", { id: `arrow-${kind}`, viewBox: "0 0 10 10", refX: "9", refY: "5", markerWidth: "5", markerHeight: "5", orient: "auto-start-reverse" });
      marker.append(el("path", { d: "M 0 0 L 10 5 L 0 10 z", fill: kind === "method" ? "#2458d3" : kind === "result" ? "#df5c33" : "#6d8278" }));
      defs.append(marker);
    });
    svg.append(defs);

    years.forEach(year => {
      svg.append(el("line", { x1: x(year), x2: x(year), y1: top - 25, y2: height - bottom, class: "year-line" }));
      svg.append(el("text", { x: x(year), y: 20, "text-anchor": "middle", class: "year-label" }, String(year)));
    });

    const byYear = Object.groupBy ? Object.groupBy(papers, p => p.year) : papers.reduce((acc, p) => ((acc[p.year] ||= []).push(p), acc), {});
    const positions = {};
    years.forEach(year => {
      const column = (byYear[year] || []).sort((a, b) => b.citations - a.citations);
      column.forEach((paper, index) => {
        const spacing = (height - top - bottom) / Math.max(1, column.length);
        positions[paper.slug] = { x: x(year), y: top + spacing * (index + .5) };
      });
    });

    const edgeLayer = el("g");
    edges.forEach(edge => {
      const source = positions[edge.source];
      const target = positions[edge.target];
      if (!source || !target) return;
      const bend = Math.max(38, Math.abs(source.x - target.x) * .42);
      const d = `M ${source.x - 55} ${source.y} C ${source.x - bend} ${source.y}, ${target.x + bend} ${target.y}, ${target.x + 55} ${target.y}`;
      const kind = edgeClass(edge.primary_intent_auto);
      const active = selectedEdge && selectedEdge.source === edge.source && selectedEdge.target === edge.target;
      const adjacent = !selectedNode || edge.source === selectedNode || edge.target === selectedNode;
      const path = el("path", { d, class: `edge ${kind}${active ? " is-active" : ""}${adjacent ? "" : " is-muted"}`, "marker-end": `url(#arrow-${kind})` });
      edgeLayer.append(path);
      const hit = el("path", { d, class: "edge-hit", "aria-label": `${short[edge.source]} cites ${short[edge.target]}: ${edge.primary_intent_auto}` });
      hit.addEventListener("click", () => {
        selectedEdge = edge;
        selectedNode = null;
        showEdge(edge);
        draw();
      });
      edgeLayer.append(hit);
    });
    svg.append(edgeLayer);

    const nodeLayer = el("g");
    papers.forEach(paper => {
      const pos = positions[paper.slug];
      const adjacent = !selectedNode || paper.slug === selectedNode || edges.some(e => (e.source === selectedNode && e.target === paper.slug) || (e.target === selectedNode && e.source === paper.slug));
      const group = el("g", { class: `paper-node${paper.slug === selectedNode ? " is-active" : ""}${adjacent ? "" : " is-muted"}`, transform: `translate(${pos.x},${pos.y})`, role: "button", "aria-label": `${paper.title}, ${paper.citations.toLocaleString()} citations` });
      group.append(el("rect", { x: -55, y: -24, width: 110, height: 48, rx: 3 }));
      const radius = Math.max(3, Math.min(8, 2 + Math.log10(paper.citations) - 3));
      group.append(el("circle", { cx: -43, cy: -11, r: radius }));
      group.append(el("text", { x: -31, y: -7, class: "node-title" }, short[paper.slug]));
      group.append(el("text", { x: -43, y: 13, class: "node-count" }, `${(paper.citations / 1000).toFixed(paper.citations >= 100000 ? 0 : 1)}k cites`));
      group.addEventListener("click", () => {
        selectedNode = selectedNode === paper.slug ? null : paper.slug;
        selectedEdge = null;
        if (selectedNode) showPaper(paper, edges);
        else detail.innerHTML = `<p class="detail-label">SELECTION CLEARED</p><h2>Read the relationship, not just the arrow.</h2><p>Click a paper to isolate its lineage. Click a citation arrow to inspect its dominant intent and an extracted citation context.</p>`;
        draw();
      });
      nodeLayer.append(group);
    });
    svg.append(nodeLayer);
    live.textContent = `${papers.length} papers · ${edges.length} visible edges`;
  }

  document.querySelectorAll("#thresholds button").forEach(button => button.addEventListener("click", () => {
    threshold = Number(button.dataset.threshold);
    document.querySelectorAll("#thresholds button").forEach(x => x.classList.toggle("active", x === button));
    selectedNode = selectedEdge = null;
    draw();
  }));
  document.querySelectorAll("#intents button").forEach(button => button.addEventListener("click", () => {
    intent = button.dataset.intent;
    document.querySelectorAll("#intents button").forEach(x => x.classList.toggle("active", x === button));
    selectedNode = selectedEdge = null;
    draw();
  }));

  const excluded = document.querySelector("#excluded");
  data.excluded_papers.forEach(paper => {
    const article = document.createElement("article");
    article.innerHTML = `<strong>${paper.title}</strong><span>${paper.year} · ${paper.citations.toLocaleString()} citations · below 5k cutoff</span>`;
    excluded.append(article);
  });
  draw();
})();
