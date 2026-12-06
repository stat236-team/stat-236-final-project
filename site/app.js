/* Dreamspace · STAT 236 — every number comes from window.DREAM_DATA (src/build_site_data.py). */
(() => {
  "use strict";
  const D = window.DREAM_DATA;
  const NS = "http://www.w3.org/2000/svg";
  const $ = (s, r = document) => r.querySelector(s);
  const months = D.monthly.month;
  const mIndex = (m) => months.indexOf(m);
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const C = {
    acid: "#dce84d", violet: "#9887ef", grey: "#8a8aa3", text: "#f2f0ea", dim: "#a8a7c0", faint: "#6f6f8c",
    card: "#121534", night: "#0b0d22",
    t: ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"],
    green: "#0aac23",
  };
  const TYPE_ORDER = ["Adventure & sci-fi stories", "Lucid dreams & everyday places",
    "Nightmares & sleep paralysis", "Romance", "Teeth"];
  const typeColor = (name) => C.t[TYPE_ORDER.indexOf(name)] ?? C.grey;

  // ------------------------------------------------------------------ helpers
  const fmtInt = (v) => Math.round(v).toLocaleString("en-US");
  const pct = (v, d = 1) => (v * 100).toFixed(d) + "%";
  const monthName = (m) => {
    const [y, mo] = m.split("-");
    return ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][+mo - 1] + " " + y;
  };
  const addMonths = (m, k) => {
    let [y, mo] = m.split("-").map(Number);
    mo += k; while (mo > 12) { mo -= 12; y += 1; } while (mo < 1) { mo += 12; y -= 1; }
    return `${y}-${String(mo).padStart(2, "0")}`;
  };
  function el(tag, attrs = {}, parent) {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs) if (attrs[k] !== undefined && attrs[k] !== null) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function text(parent, x, y, str, cls, attrs = {}) {
    const t = el("text", { x, y, class: cls, ...attrs }, parent);
    t.textContent = str;
    return t;
  }
  function lin(d0, d1, r0, r1) {
    const f = (v) => r0 + ((v - d0) / (d1 - d0 || 1)) * (r1 - r0);
    f.inv = (p) => d0 + ((p - r0) / (r1 - r0 || 1)) * (d1 - d0);
    return f;
  }
  function niceTicks(lo, hi, n = 5) {
    const span = hi - lo || 1;
    const step0 = span / n;
    const mag = Math.pow(10, Math.floor(Math.log10(step0)));
    const step = [1, 2, 2.5, 5, 10].map((s) => s * mag).find((s) => span / s <= n) || 10 * mag;
    const out = [];
    let v = Math.floor(lo / step + 1e-9) * step;
    out.push(+v.toFixed(10));
    while (v < hi - 1e-9) { v += step; out.push(+v.toFixed(10)); }
    return out;
  }
  function rng(seed) {
    let s = seed >>> 0;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }
  function shuffle(arr, rand) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a;
  }

  // tooltip
  const tip = $("#tooltip");
  function showTip(html, x, y) {
    tip.innerHTML = html;
    tip.style.left = Math.max(130, Math.min(window.innerWidth - 130, x)) + "px";
    tip.style.top = y + "px";
    tip.classList.add("show");
  }
  const hideTip = () => tip.classList.remove("show");

  // segmented control
  function seg(container, options, initial, onChange) {
    container.innerHTML = "";
    container.setAttribute("role", "group");
    let current = initial;
    const buttons = options.map((o) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = o.label;
      b.setAttribute("aria-pressed", String(o.key === initial));
      b.addEventListener("click", () => {
        current = o.key;
        buttons.forEach((bb, i) => bb.setAttribute("aria-pressed", String(options[i].key === current)));
        onChange(current);
      });
      container.appendChild(b);
      return b;
    });
    return { get: () => current };
  }

  // chart frame sized to its container (1 viewBox unit = 1 css px)
  function frame(container, height, m = { t: 16, r: 18, b: 30, l: 44 }) {
    container.innerHTML = "";
    const W = Math.max(280, container.clientWidth || 600);
    const svg = el("svg", { viewBox: `0 0 ${W} ${height}`, width: W, height }, container);
    return { svg, W, H: height, m, iw: W - m.l - m.r, ih: height - m.t - m.b };
  }
  function yAxis(f, y, ticks, fmt, gridW) {
    const g = el("g", { class: "axis grid" }, f.svg);
    ticks.forEach((v) => {
      el("line", { x1: f.m.l, x2: f.m.l + (gridW ?? f.iw), y1: y(v), y2: y(v) }, g);
      text(g, f.m.l - 8, y(v) + 3.5, fmt(v), "tick", { "text-anchor": "end" });
    });
  }
  function yearAxis(f, x, from = 2016, to = 2026, every = 1) {
    const g = el("g", { class: "axis" }, f.svg);
    el("line", { x1: f.m.l, x2: f.m.l + f.iw, y1: f.m.t + f.ih, y2: f.m.t + f.ih, class: "axis-line" }, g);
    for (let yr = from; yr <= to; yr += every) {
      const i = mIndex(`${yr}-01`);
      if (i < 0) continue;
      const px = x(i);
      el("line", { x1: px, x2: px, y1: f.m.t + f.ih, y2: f.m.t + f.ih + 4, class: "axis-line" }, g);
      text(g, px, f.m.t + f.ih + 17, String(yr), "tick", { "text-anchor": "middle" });
    }
  }
  function annotate(f, x, list, yTop) {
    const g = el("g", {}, f.svg);
    list.forEach((a, k) => {
      const i = mIndex(a.month);
      if (i < 0) return;
      const px = x(i);
      el("line", { x1: px, x2: px, y1: f.m.t + (yTop ?? 0), y2: f.m.t + f.ih, class: "ann-line" }, g);
      const anchor = px > f.m.l + f.iw - 120 ? "end" : "start";
      text(g, px + (anchor === "end" ? -5 : 5), f.m.t + 10 + (k % 2) * 13 + (yTop ?? 0), a.label, "ann-text", { "text-anchor": anchor });
    });
  }

  // hover crosshair over a monthly chart
  function monthHover(f, x, idxRange, render) {
    const g = el("g", { style: "pointer-events:none" }, f.svg);
    const line = el("line", { class: "hover-line", y1: f.m.t, y2: f.m.t + f.ih, opacity: 0 }, g);
    const dots = el("g", {}, g);
    const hit = el("rect", { x: f.m.l, y: f.m.t, width: f.iw, height: f.ih, fill: "transparent" }, f.svg);
    hit.addEventListener("mousemove", (ev) => {
      const r = f.svg.getBoundingClientRect();
      const px = ((ev.clientX - r.left) / r.width) * f.W;
      let i = Math.round(x.inv(px));
      i = Math.max(idxRange[0], Math.min(idxRange[1], i));
      line.setAttribute("x1", x(i)); line.setAttribute("x2", x(i)); line.setAttribute("opacity", 1);
      dots.innerHTML = "";
      const html = render(i, dots);
      if (html) showTip(html, ev.clientX, r.top + (f.m.t / f.H) * r.height + window.scrollY * 0 + 10);
    });
    hit.addEventListener("mouseleave", () => { line.setAttribute("opacity", 0); dots.innerHTML = ""; hideTip(); });
  }
  const pathOf = (pts) => pts.filter((p) => p && isFinite(p[1])).map((p, k) => (k ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join("");
  function linePath(values, x, y, start = 0) {
    let d = "", pen = false;
    values.forEach((v, k) => {
      if (v === null || v === undefined || !isFinite(v)) { pen = false; return; }
      d += (pen ? "L" : "M") + x(k + start).toFixed(1) + "," + y(v).toFixed(1);
      pen = true;
    });
    return d;
  }
  const movingAvg = (vals, w = 1) => vals.map((_, i) => {
    let s = 0, n = 0;
    for (let k = i - w; k <= i + w; k++) if (vals[k] !== null && vals[k] !== undefined) { s += vals[k]; n++; }
    return vals[i] === null || vals[i] === undefined ? null : s / n;
  });

  // re-render on resize
  const renderers = [];
  // render when the chart first scrolls into view (so its animation is seen), and on resize
  const onResize = (fn, sel) => {
    const target = sel && document.querySelector(sel);
    if (!target || reduced) { renderers.push(fn); fn(); return; }
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      io.disconnect(); renderers.push(fn); fn();
    }, { rootMargin: "0px 0px -12% 0px" });
    io.observe(target);
  };
  // animate a line drawing itself
  function drawIn(path) {
    if (reduced) return path;
    const len = path.getTotalLength ? path.getTotalLength() : 0;
    if (len) { path.style.setProperty("--len", len.toFixed(0)); path.classList.add("draw"); }
    return path;
  }
  let rT;
  window.addEventListener("resize", () => { clearTimeout(rT); rT = setTimeout(() => renderers.forEach((fn) => fn()), 180); });

  // ------------------------------------------------------------------ hero sky
  function heroSky() {
    const cv = $("#hero-sky"), ctx = cv.getContext("2d");
    let stars = [], W = 0, H = 0, dpr = 1, running = true;
    function size() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = cv.clientWidth; H = cv.clientHeight;
      cv.width = W * dpr; cv.height = H * dpr;
      const rand = rng(7);
      const n = Math.round((W * H) / 2600);
      stars = Array.from({ length: n }, () => ({
        x: rand() * W, y: rand() * H, r: 0.4 + rand() * 1.3, p: rand() * 6.28, s: 0.4 + rand() * 1.6,
        c: rand() < 0.06 ? C.violet : rand() < 0.08 ? C.acid : C.text,
      }));
    }
    function draw(t) {
      if (!running) return;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      for (const s of stars) {
        const a = 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(t / 1000 * s.s + s.p));
        ctx.globalAlpha = a;
        ctx.fillStyle = s.c;
        const y = (s.y - t * 0.004 * s.r) % H;
        ctx.beginPath(); ctx.arc(s.x, y < 0 ? y + H : y, s.r, 0, 6.283); ctx.fill();
      }
      drawWords(t);
      ctx.globalAlpha = 1;
      requestAnimationFrame(draw);
    }
    // Dream words drift through the empty half of the sky: words that define each dream type,
    // plus a few of the literary words that spread after 2024 (violet).
    const pool = [];
    D.types.groups.forEach((g) => {
      const seen = new Set();
      [...g.words, ...g.subtopics.flatMap((s) => s.words)].forEach((w) => {
        if (w.length > 3 && !seen.has(w) && seen.size < 7) { seen.add(w); pool.push({ w, c: typeColor(g.name) }); }
      });
    });
    D.writing.excess.words.slice(0, 10).forEach((w) => pool.push({ w, c: C.violet, late: true }));
    const live = [];
    let nextSpawn = 0, deck = [];
    function spawn(t) {
      if (!deck.length) deck = shuffle(pool.slice(), rng(Math.floor(t)));
      const p = deck.pop();
      const wide = W > 900;
      const x0 = wide ? W * 0.56 : W * 0.08, x1 = wide ? W * 0.94 : W * 0.86;
      let x, y, tries = 0;
      do {
        x = x0 + Math.random() * (x1 - x0); y = H * (wide ? 0.16 : 0.1) + Math.random() * H * (wide ? 0.62 : 0.25);
        tries++;
      } while (tries < 12 && live.some((o) => Math.abs(o.x - x) < 150 && Math.abs(o.y - y) < 46));
      live.push({ ...p, x, y, t0: t, life: 6500 + Math.random() * 4000, size: (wide ? 20 : 15) + Math.random() * (wide ? 18 : 8) });
    }
    function drawWords(t) {
      if (W <= 900) return; // on narrow screens the words would sit on the headline
      if (t > nextSpawn && live.length < 9) { spawn(t); nextSpawn = t + 900 + Math.random() * 700; }
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      for (let i = live.length - 1; i >= 0; i--) {
        const o = live[i], k = (t - o.t0) / o.life;
        if (k >= 1) { live.splice(i, 1); continue; }
        const a = Math.sin(Math.PI * k);
        ctx.globalAlpha = 0.62 * a * a;
        ctx.fillStyle = o.c;
        ctx.font = `italic 300 ${o.size}px Newsreader, Georgia, serif`;
        ctx.fillText(o.w, o.x, o.y - k * 26);
      }
    }

    size();
    window.addEventListener("resize", size);
    new IntersectionObserver(([e]) => { const was = running; running = e.isIntersecting; if (running && !was) requestAnimationFrame(draw); }).observe(cv);
    if (reduced) { running = false; draw(0); running = false; } else requestAnimationFrame(draw);
  }

  // ------------------------------------------------------------------ the story canvas
  function story() {
    const PER = 50;
    const cv = $("#story-canvas"), ctx = cv.getContext("2d");
    const legend = $("#story-legend");
    const iArchive = mIndex("2023-07");
    const em = D.monthly.markers.em_dash;
    const rand = rng(236);
    const dots = [];
    const perMonth = D.monthly.clean.map((c) => Math.round(c / PER));
    perMonth.forEach((n, m) => {
      const nEm = Math.round(n * (em[m] || 0));
      for (let k = 0; k < n; k++) {
        dots.push({ m, k, n, em: k >= n - nEm, A: m < iArchive, x: rand(), y: rand(), a: 0, r: 1.4,
          speed: 0.045 + rand() * 0.07, phase: rand() * 6.28, rx: rand(), ry: rand(), type: null, tx: 0, ty: 0, ta: 1, tc: C.text, tr: 1.4, c: C.text });
      }
    });
    $(".story-step[data-step='0'] p").innerHTML = $(".story-step[data-step='0'] p").innerHTML.replace("6,269", fmtInt(dots.length));
    // type assignment for Period A dots, proportional to the K = 5 pure groups + mixed
    const A = dots.filter((d) => d.A);
    const T = D.types;
    const labels = [];
    T.groups.forEach((g) => { for (let i = 0; i < Math.round((g.posts / T.n_posts) * A.length); i++) labels.push(g.name); });
    while (labels.length < A.length) labels.push("Mixed");
    labels.length = A.length;
    shuffle(labels, rng(5)).forEach((lab, i) => { A[i].type = lab; });

    let W = 0, H = 0, dpr = 1, state = 0, running = false;
    const layouts = {};

    function computeLayouts() {
      const padL = W < 700 ? 18 : Math.max(40, (W - 1240) / 2 + 20);
      const rightPanel = W < 900 ? 0 : 470;
      const plotW = Math.max(240, W - padL - rightPanel - 30);
      const colW = plotW / months.length;
      const maxN = Math.max(...perMonth);
      const top = H * (W < 900 ? 0.14 : 0.2), bottom = H * (W < 900 ? 0.5 : 0.86);
      const step = (bottom - top) / maxN;
      const timeline = (d) => [padL + (d.m + 0.5) * colW + (d.k % 2 ? 0.5 : -0.5) * Math.min(colW * 0.3, 2), bottom - d.k * step];
      layouts.timeline = timeline;
      layouts.tl = { padL, colW, bottom, top, step, plotW };
      // clusters
      const cx = W < 900 ? W / 2 : padL + plotW / 2;
      const cy = W < 900 ? H * 0.3 : H * 0.53;
      const avail = Math.min(W < 900 ? W - 70 : plotW, (W < 900 ? H * 0.46 : H * 0.72));
      const counts = {};
      A.forEach((d) => { counts[d.type] = (counts[d.type] || 0) + 1; });
      const nMax = Math.max(...T.groups.map((g) => counts[g.name] || 1));
      // ring radius R and spacing c so that 2*(R + c*sqrt(nMax)) fits
      const rMax = avail / 5.9;
      const c = Math.max(1.9, rMax / Math.sqrt(nMax));
      const R = c * Math.sqrt(nMax) * 1.9;
      const centers = {};
      T.groups.forEach((g, i) => {
        const ang = -Math.PI / 2 + (i * 2 * Math.PI) / T.groups.length;
        centers[g.name] = [cx + Math.cos(ang) * R * (W < 900 ? 1 : 1.25), cy + Math.sin(ang) * R];
      });
      centers.Mixed = [cx, cy];
      const idx = {};
      const typePos = (d) => {
        if (d.type === "Mixed") {
          // a blend: somewhere between two type centres
          const names = T.groups.map((g) => g.name);
          const a = names[Math.floor(d.rx * names.length)], b = names[Math.floor(d.ry * 997) % names.length];
          const t = 0.25 + 0.5 * ((d.phase / 6.28) % 1);
          const pa = centers[a], pb = centers[b === a ? names[(names.indexOf(a) + 2) % names.length] : b];
          const mx = cx + (pa[0] - cx) * 0.42, my = cy + (pa[1] - cy) * 0.42;
          const nx = cx + (pb[0] - cx) * 0.42, ny = cy + (pb[1] - cy) * 0.42;
          return [mx + (nx - mx) * t + (d.ry - 0.5) * c * 14, my + (ny - my) * t + (d.rx - 0.5) * c * 14];
        }
        const i = (idx[d.type] = (idx[d.type] ?? -1) + 1);
        const [ox, oy] = centers[d.type];
        const r = c * Math.sqrt(i + 0.5), th = i * 2.39996;
        return [ox + r * Math.cos(th), oy + r * Math.sin(th)];
      };
      A.forEach((d) => { d.cp = typePos(d); });
      layouts.centers = centers;
      layouts.clusterR = (name) => c * Math.sqrt(counts[name] || 1);
    }

    function setTargets() {
      const tl = layouts.timeline;
      dots.forEach((d) => {
        let p, a = 0.85, col = C.text, r = 1.35;
        if (state === 0) { p = [d.x * W, d.y * H]; a = 0.35 + 0.5 * d.rx; r = 0.8 + d.ry * 1.1; }
        else if (state === 1) { p = tl(d); a = 0.8; }
        else if (state === 2) { p = tl(d); a = d.A ? 0.9 : 0.16; col = d.A ? C.text : C.dim; }
        else if (state === 3) {
          if (d.A) { p = d.cp; col = d.type === "Mixed" ? C.grey : typeColor(d.type); a = d.type === "Mixed" ? 0.55 : 0.92; r = 1.5; }
          else { p = tl(d); a = 0; }
        } else {
          p = tl(d);
          if (d.em) { col = C.violet; a = 1; r = 2.1; } else { a = d.A ? 0.12 : 0.28; col = C.dim; }
        }
        d.tx = p[0]; d.ty = p[1]; d.ta = a; d.tc = col; d.tr = r;
      });
    }

    function drawLegend() {
      legend.innerHTML = "";
      const tl = layouts.tl;
      const add = (cls, style, html) => { const e = document.createElement("div"); e.className = cls; Object.assign(e.style, style); e.innerHTML = html; legend.appendChild(e); return e; };
      if (state >= 1 && state !== 3) {
        for (let yr = 2016; yr <= 2026; yr++) {
          const i = mIndex(`${yr}-01`);
          if (W < 700 && yr % 2) continue;
          add("axis", { left: tl.padL + i * tl.colW + "px", top: tl.bottom + 10 + "px" }, String(yr));
        }
        const vl = (m, label, rowOffset = 0) => {
          const px = tl.padL + mIndex(m) * tl.colW;
          add("vline", { left: px + "px", top: tl.top - 20 + "px", height: tl.bottom - tl.top + 26 + "px" }, "");
          add("vtag", { left: px + 6 + "px", top: tl.top - 22 + rowOffset + "px" }, label);
        };
        if (state === 1) { vl("2020-03", "COVID-19"); }
        if (state === 2) { vl("2023-07", "ARCHIVE CHANGE · JUL 2023"); add("vtag", { left: tl.padL + "px", top: tl.top - 46 + "px", color: "#f2f0ea" }, "PERIOD A · CONTENT"); add("vtag", { left: tl.padL + mIndex("2023-07") * tl.colW + 6 + "px", top: tl.top - 46 + "px", color: "#a8a7c0" }, "PERIOD B · WRITING"); }
        if (state === 4) { vl("2022-11", "CHATGPT", 0); vl("2024-11", "EM DASH > 2× PRE-CHATGPT MAX", 14); }
      }
      if (state === 3) {
        T.groups.forEach((g) => {
          const [x, y] = layouts.centers[g.name];
          const rr = layouts.clusterR(g.name);
          const below = y > layouts.centers.Mixed[1] + 1;
          add("lbl", { left: x + "px", top: (below ? y + rr + 22 : y - rr - 22) + "px" }, `${g.name}<small>${pct(g.share, 1)} of posts</small>`);
        });
        const [x, y] = layouts.centers.Mixed;
        add("lbl", { left: x + "px", top: y + "px", color: "#a8a7c0" }, `Mixed<small>${pct(T.mixed_share, 1)} · blends</small>`);
      }
    }

    function size() {
      dpr = Math.min(2, window.devicePixelRatio || 1);
      W = cv.clientWidth; H = cv.clientHeight;
      cv.width = W * dpr; cv.height = H * dpr;
      computeLayouts(); setTargets(); drawLegend();
    }

    let lastT = 0;
    function frameDraw(t) {
      const dt = Math.min(250, lastT ? t - lastT : 16.7) / 16.7;
      lastT = t;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      const fade = 1 - Math.pow(1 - 0.08, dt);
      for (const d of dots) {
        const k = reduced ? 1 : 1 - Math.pow(1 - d.speed, dt);
        d.px = d.px === undefined ? d.tx : d.px + (d.tx - d.px) * k;
        d.py = d.py === undefined ? d.ty : d.py + (d.ty - d.py) * k;
        d.a += (d.ta - d.a) * fade;
        d.r += (d.tr - d.r) * fade;
        if (d.a < 0.01) continue;
        const tw = state === 0 ? 0.6 + 0.4 * Math.sin(t / 900 + d.phase) : 1;
        ctx.globalAlpha = d.a * tw;
        ctx.fillStyle = d.tc;
        ctx.beginPath(); ctx.arc(d.px, d.py, d.r, 0, 6.283); ctx.fill();
      }
      if (running) requestAnimationFrame(frameDraw);
    }

    const steps = [...document.querySelectorAll(".story-step")];
    function setState(s) {
      if (s === state && layouts.timeline) return;
      state = s;
      steps.forEach((st) => st.classList.toggle("active", +st.dataset.step === s));
      $("#story-step-label").textContent = `0${s + 1} / 05`;
      $("#story-bar").style.width = ((s + 1) / 5) * 100 + "%";
      setTargets(); drawLegend();
    }
    const io = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) setState(+e.target.dataset.step); });
    }, { rootMargin: "-45% 0px -45% 0px" });
    steps.forEach((s) => io.observe(s));
    new IntersectionObserver(([e]) => {
      const was = running; running = e.isIntersecting;
      if (running && !was) { lastT = 0; requestAnimationFrame(frameDraw); }
    }).observe($(".story-sticky"));
    size();
    steps[0].classList.add("active");
    window.addEventListener("resize", size);
  }

  // ------------------------------------------------------------------ ACT I archive
  function archive() {
    const M = D.monthly;
    const yearAvg = (vals, y) => {
      const v = months.map((m, i) => (m.startsWith(y) ? vals[i] : null)).filter((x) => x !== null && x !== undefined);
      return v.reduce((a, b) => a + b, 0) / v.length;
    };
    const years = [...new Set(months.map((m) => m.slice(0, 4)))];
    const tagged = M.no_flair_share.map((v) => (v === null ? null : 1 - v));
    const removedPeak = years.filter((y) => y < "2023").reduce((b, y) => (yearAvg(M.removed_share, y) > yearAvg(M.removed_share, b) ? y : b), "2016");
    const shortest = years.reduce((b, y) => (yearAvg(M.median_words, y) < yearAvg(M.median_words, b) ? y : b), "2016");
    const tagPeak = years.filter((y) => y < "2023").reduce((b, y) => (yearAvg(tagged, y) > yearAvg(tagged, b) ? y : b), "2016");
    const round10 = (v) => fmtInt(Math.round(v / 10) * 10);
    const panels = [
      { title: "More people posting", vals: M.clean, fmt: fmtInt, axis: (v) => (v >= 1000 ? (v / 1000).toFixed(v % 1000 ? 1 : 0) + "k" : v),
        fromto: `about ${round10(yearAvg(M.clean, "2016"))} → ${round10(yearAvg(M.clean, "2025"))} posts a month <small>(2016 → 2025)</small>`,
        why: "More posts make any test find a “change” more easily, even between two ordinary years.",
        events: [["2020-03", "COVID"], ["2023-07", "archive change"]] },
      { title: "Deleted posts: lost, then kept", vals: M.removed_share, fmt: (v) => pct(v, 0), axis: (v) => pct(v, 0),
        fromto: `up to ${pct(yearAvg(M.removed_share, removedPeak), 0)} lost their text → about ${pct(yearAvg(M.removed_share, "2024"), 0)} <small>(${removedPeak} → 2024)</small>`,
        why: "Before mid-2023 deleted posts vanished; after, the archive keeps them. The posts we can read are a different mix.",
        events: [["2023-07", "archive change"]], shade: true },
      { title: "Posts got shorter, then longer", vals: M.median_words, fmt: (v) => fmtInt(v) + " words", axis: (v) => fmtInt(v),
        fromto: `${fmtInt(yearAvg(M.median_words, "2016"))} → ${fmtInt(yearAvg(M.median_words, shortest))} → ${fmtInt(yearAvg(M.median_words, "2026"))} words <small>(median, 2016 → ${shortest} → 2026)</small>`,
        why: "Shorter posts contain fewer of every word, so our word tests compare posts of similar length.",
        events: [] },
      { title: "Tags went from rare to common", vals: tagged, fmt: (v) => pct(v, 0), axis: (v) => pct(v, 0),
        fromto: `${pct(yearAvg(tagged, "2016"), 0)} → ${pct(yearAvg(tagged, tagPeak), 0)} of posts carry a tag <small>(2016 → ${tagPeak})</small>`,
        why: "Reddit tags (called “flair”), such as Nightmare, change which words people write. The quiz below shows one.",
        events: [["2020-11", "Nightmare tag"]] },
    ];
    const box = $("#archive-chart");
    box.innerHTML = "";
    const cells = panels.map((p) => {
      const d = document.createElement("div"); d.className = "drift";
      d.innerHTML = `<h4>${p.title}</h4><p class="fromto">${p.fromto}</p><div class="drift-chart"></div><p class="why">${p.why}</p>`;
      box.appendChild(d);
      return d;
    });
    function render() {
      panels.forEach((p, j) => {
        const holder = cells[j].querySelector(".drift-chart");
        const f = frame(holder, 140, { t: 18, r: 10, b: 24, l: 40 });
        const x = lin(0, months.length - 1, f.m.l, f.m.l + f.iw);
        const sm = movingAvg(p.vals, 1);
        const vv = sm.filter((v) => v !== null);
        const lo0 = Math.min(...vv), hi0 = Math.max(...vv);
        const lo = p.vals === M.clean || p.vals === M.removed_share ? 0 : Math.max(0, lo0 - (hi0 - lo0) * 0.15);
        const y = lin(lo, hi0 + (hi0 - lo) * 0.08, f.m.t + f.ih, f.m.t);
        if (p.shade) {
          const xa = x(mIndex("2023-07"));
          el("rect", { x: xa, y: f.m.t, width: f.m.l + f.iw - xa, height: f.ih, fill: "rgba(255,255,255,.04)" }, f.svg);
        }
        const nice = (v) => (p.vals === M.median_words ? Math.round(v / 10) * 10 : p.vals === M.clean ? Math.round(v / 500) * 500 : Math.round(v * 20) / 20);
        [...new Set([lo === 0 ? 0 : nice(lo0), nice(hi0)])].forEach((v) => {
          el("line", { x1: f.m.l, x2: f.m.l + f.iw, y1: y(v), y2: y(v), stroke: "rgba(255,255,255,.07)" }, f.svg);
          text(f.svg, f.m.l - 6, y(v) + 3.5, p.axis(v), "tick", { "text-anchor": "end" });
        });
        for (let yr = 2016; yr <= 2026; yr += 2) {
          const i = mIndex(`${yr}-01`);
          if (i >= 0) text(f.svg, x(i), f.H - 6, String(yr), "tick", { "text-anchor": "middle" });
        }
        p.events.forEach(([m, lab], k) => {
          const px = x(mIndex(m));
          el("line", { x1: px, x2: px, y1: f.m.t - 4, y2: f.m.t + f.ih, class: "ann-line" }, f.svg);
          const end = px > f.m.l + f.iw * 0.7;
          text(f.svg, px + (end ? -4 : 4), f.m.t + 4 + k * 12, lab, "ann-text", { "text-anchor": end ? "end" : "start" });
        });
        const pts = sm.map((v, i) => (v === null ? null : [x(i), y(v)])).filter(Boolean);
        const line = pathOf(pts);
        el("path", { d: `${line}L${pts[pts.length - 1][0]},${f.m.t + f.ih}L${pts[0][0]},${f.m.t + f.ih}Z`, fill: "rgba(242,240,234,.07)" }, f.svg);
        drawIn(el("path", { d: line, fill: "none", stroke: C.text, "stroke-width": 1.8 }, f.svg));
        monthHover(f, x, [0, months.length - 1], (i, g) => {
          if (p.vals[i] === null || p.vals[i] === undefined) return "";
          el("circle", { cx: x(i), cy: y(sm[i]), r: 3.5, fill: C.acid }, g);
          return `<span class="tt-k">${monthName(months[i])}</span><br><b>${p.fmt(p.vals[i])}</b>`;
        });
      });
    }
    onResize(render, "#archive-chart");
  }

  function nightmare() {
    const F = D.writing.flair;
    const box = $("#nightmare-guess");
    box.querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
      box.querySelectorAll("button").forEach((bb) => { bb.classList.add(bb.dataset.guess === "flair" ? "right" : "wrong"); bb.classList.toggle("chosen", bb === b); bb.disabled = true; });
      const ok = b.dataset.guess === "flair";
      $("#nightmare-hint").hidden = true;
      const vd = $("#nightmare-verdict");
      vd.hidden = false;
      vd.className = "verdict " + (ok ? "ok" : "no");
      vd.textContent = ok ? "Correct: B. Reddit added a “Nightmare” flair." : "Not quite. The answer is B: Reddit added a “Nightmare” flair.";
      $("#flair-def").hidden = false;
      $("#nightmare-chart").hidden = false;
      const rv = $("#nightmare-reveal");
      rv.hidden = false;
      rv.innerHTML = `<b>The label, not the pandemic.</b> The jump in posts saying “nightmare” is sharpest at the ${monthName(F.argmax)} flair launch (z = ${F.max_z.toFixed(2)}), not at the start of COVID (z = ${F.z_covid.toFixed(2)}), and it is a step, not a slow creep. Once a “Nightmare” tag existed, people started tagging and describing their bad dreams with that word. A nightmare measure that never uses the word itself shows no jump, so people changed how they <em>label</em> nightmares, not how often they have them.`;
      onResize(draw);
    }));
    function draw() {
      const rows = F.rows;
      const f = frame($("#nightmare-chart"), 210, { t: 20, r: 14, b: 28, l: 34 });
      const ms = rows.map((r) => r.cutoff);
      const x = lin(0, ms.length - 1, f.m.l, f.m.l + f.iw);
      const zs = rows.map((r) => r.z_nightmare_word);
      const ticks = niceTicks(Math.min(-2, ...zs), Math.max(...zs) + 0.5, 4);
      const y = lin(ticks[0], ticks[ticks.length - 1], f.m.t + f.ih, f.m.t);
      yAxis(f, y, ticks, (v) => v);
      drawIn(el("path", { d: pathOf(zs.map((z, i) => [x(i), y(z)])), fill: "none", stroke: C.text, "stroke-width": 2 }, f.svg));
      [["2020-03", "COVID onset"], [F.argmax, "Nightmare flair"]].forEach(([m, lab]) => {
        const i = ms.indexOf(m); if (i < 0) return;
        el("circle", { cx: x(i), cy: y(zs[i]), r: 5, fill: m === F.argmax ? C.acid : C.grey, stroke: C.card, "stroke-width": 2 }, f.svg);
        text(f.svg, x(i) + 8, y(zs[i]) + (m === F.argmax ? 4 : 14), `${lab} z = ${zs[i].toFixed(2)}`, "val-text");
      });
      [ms[0], ms[ms.length - 1]].forEach((m, k) => text(f.svg, k ? f.m.l + f.iw : f.m.l, f.H - 8, monthName(m), "tick", { "text-anchor": k ? "end" : "start" }));
      text(f.svg, f.m.l + 4, f.m.t - 6, "step z for “nightmare”, by cutoff month", "tick");
    }
  }

  function sampleSize() {
    const nat = D.covid.natural_size.sizes, pl = D.covid.placebo.median_sizes;
    const rows = [
      { lab: "COVID test", sub: "Mar–Jun 2020 vs 2019", a: nat[0], b: nat[1], col: C.acid },
      { lab: "Typical ordinary year", sub: `median of ${D.covid.placebo.n} year-pairs`, a: pl[0], b: pl[1], col: C.grey },
    ];
    function render() {
      const PER = 100, ROWS = 6;
      const f = frame($("#size-chart"), 190, { t: 8, r: 8, b: 26, l: 8 });
      const nMax = Math.round((rows[0].a + rows[0].b) / PER);
      const step = Math.min(9, (f.iw - 90) / Math.ceil(nMax / ROWS));
      rows.forEach((r, i) => {
        const y0 = f.m.t + i * 78;
        const t = text(f.svg, f.m.l, y0 + 12, r.lab + "  ", "lbl-text");
        const ts = el("tspan", { class: "tick", style: "stroke:none" }, t);
        ts.textContent = r.sub;
        const nA = Math.round(r.a / PER), nB = Math.round(r.b / PER);
        for (let k = 0; k < nA + nB; k++) {
          const col = Math.floor(k / ROWS), row = k % ROWS;
          el("circle", { cx: f.m.l + col * step + step / 2, cy: y0 + 22 + row * step + step / 2, r: step * 0.36, fill: r.col, opacity: k < nA ? 1 : 0.45, class: "drop", style: `--d:${(col * 0.025 + i * 0.4).toFixed(3)}s` }, f.svg);
        }
        text(f.svg, f.m.l + Math.ceil((nA + nB) / ROWS) * step + 10, y0 + 22 + ROWS * step / 2 + 4, fmtInt(r.a + r.b) + " posts", "val-text");
      });
      el("circle", { cx: f.m.l + 5, cy: f.H - 9, r: 4, fill: C.dim }, f.svg);
      text(f.svg, f.m.l + 14, f.H - 5, "later window", "tick");
      el("circle", { cx: f.m.l + 115, cy: f.H - 9, r: 4, fill: C.dim, opacity: 0.45 }, f.svg);
      text(f.svg, f.m.l + 124, f.H - 5, "year-earlier window · one dot = 100 posts", "tick");
    }
    const ratio = (nat[0] + nat[1]) / (pl[0] + pl[1]);
    $("#size-text").innerHTML = `The COVID window has about <b>${ratio.toFixed(1)} times</b> as many posts as a typical pair of ordinary years. With that many posts, even two ordinary years look “different”. <b>So we judge every event against ordinary year-pairs of the same size.</b>`;
    onResize(render, "#size-chart");
  }

  // ------------------------------------------------------------------ ACT II types
  function constellation() {
    const T = D.types;
    let active = "Nightmares & sleep paralysis";
    const detail = $("#type-detail");
    // Romance: its larger subtheme is built on question words, not dream images
    function romanceNote(g) {
      if (g.name !== "Romance") return "";
      const s = g.subtopics.find((t) => t.words.includes("mean") && t.words.includes("does"));
      if (!s) return "";
      return `<p class="type-note">The larger subtheme (${pct(s.weight, 0)}) is built on words like <em>mean</em> and <em>does</em>, not dream images. That suggests many of these posts ask what a dream about someone means for real life. We have not measured this directly.</p>`;
    }
    function showDetail(name) {
      active = name;
      document.querySelectorAll(".type-node").forEach((n) => n.classList.toggle("active", n.dataset.name === name));
      if (name === "Mixed") {
        detail.innerHTML = `<h3>Mixed</h3><div class="share">${pct(T.mixed_share, 1)} <small>${fmtInt(T.mixed_posts)} posts</small></div>
          <p class="meta">No type holds the majority of these posts’ weight (largest membership below ${T.tau}). They are blends, and the second layer leaves them alone.</p>
          <p class="card-text">Raise the cutoff to 0.6 and ${pct(T.mixed_by_tau["0.6"] / T.n_posts, 0)} of posts count as mixed; at 0.7, ${pct(T.mixed_by_tau["0.7"] / T.n_posts, 0)}.</p>
`;
        return;
      }
      const g = T.groups.find((x) => x.name === name);
      const col = typeColor(name);
      const subs = g.subtopics.length
        ? g.subtopics.slice().sort((a, b) => b.weight - a.weight).map((s) => `<div class="sub-row"><b>${s.name}</b><em>${pct(s.weight, 0)}</em><div class="bar"><i style="width:0;background:${col}" data-w="${s.weight * 100}"></i></div><div class="sw">${s.words.slice(0, 6).join(" · ")}</div></div>`).join("")
        : `<div class="sub-row"><b>Not split</b><em>—</em><div class="sw">Groups under 2,000 posts are not split into subthemes.</div></div>`;
      detail.innerHTML = `<h3 style="border-left:4px solid ${col};padding-left:12px">${g.name}</h3>
        <div class="share">${pct(g.share, 1)} <small>${fmtInt(g.posts)} posts</small></div>
        <p class="meta">Median ${g.median_words} words per post</p>
        <div class="words">${g.words.map((w) => `<span>${w}</span>`).join("")}</div>
        <p class="kicker">Subthemes inside</p>${subs}${romanceNote(g)}`;
      requestAnimationFrame(() => detail.querySelectorAll(".bar i").forEach((i) => { i.style.width = i.dataset.w + "%"; }));
    }
    function render() {
      const box = $("#constellation");
      box.innerHTML = "";
      const W = box.clientWidth, H = box.clientHeight;
      const svg = el("svg", { viewBox: `0 0 ${W} ${H}` }, box);
      const maxShare = Math.max(...T.groups.map((g) => g.share));
      // lay the ring out in unit space, then scale it so every bubble AND its label fits the box
      const unit = T.groups.map((g, i) => {
        const ang = -Math.PI / 2 + (i * 2 * Math.PI) / T.groups.length;
        return [Math.cos(ang) * 1.18, Math.sin(ang), 0.53 * Math.sqrt(g.share / maxShare)];
      });
      const top = Math.min(...unit.map((u) => u[1] - u[2])), bot = Math.max(...unit.map((u) => u[1] + u[2]));
      const lft = Math.min(...unit.map((u) => u[0] - u[2])), rgt = Math.max(...unit.map((u) => u[0] + u[2]));
      const padTop = 46, padBot = 58, padX = W < 520 ? 44 : 70;
      const k = Math.min((H - padTop - padBot) / (bot - top), (W - 2 * padX) / (rgt - lft));
      const cx = W / 2 - k * (lft + rgt) / 2, cy = padTop - k * top;
      const rMax = k * 0.53;
      const pos = {};
      T.groups.forEach((g, i) => { pos[g.name] = [cx + k * unit[i][0], cy + k * unit[i][1], Math.max(12, k * unit[i][2])]; });
      // blend threads through the mixed core
      const threads = el("g", { opacity: 0.5 }, svg);
      T.groups.forEach((g) => { const [x, y] = pos[g.name]; el("line", { x1: cx, y1: cy, x2: x, y2: y, stroke: C.grey, "stroke-opacity": 0.25, "stroke-dasharray": "2 5" }, threads); });
      const rand = rng(11);
      const mixedR = rMax * Math.sqrt(T.mixed_share / maxShare);
      const mixedG = el("g", { class: "type-node", "data-name": "Mixed", tabindex: 0, role: "button", "aria-label": "Mixed posts" }, svg);
      el("circle", { cx, cy, r: mixedR + 12, fill: C.grey, opacity: 0, class: "halo" }, mixedG);
      for (let i = 0; i < 160; i++) {
        const a = rand() * 6.283, rr = mixedR * Math.sqrt(rand()) * 1.1;
        el("circle", { cx: cx + Math.cos(a) * rr, cy: cy + Math.sin(a) * rr, r: 1.4, fill: C.grey, opacity: 0.6 }, mixedG);
      }
      text(mixedG, cx, cy + 4, "Mixed", "lbl-text", { "text-anchor": "middle" });
      T.groups.forEach((g) => {
        const [x, y, r] = pos[g.name];
        const col = typeColor(g.name);
        const node = el("g", { class: "type-node", "data-name": g.name, tabindex: 0, role: "button", "aria-label": `${g.name}, ${pct(g.share, 1)} of posts` }, svg);
        el("circle", { cx: x, cy: y, r: r + 14, fill: col, opacity: 0, class: "halo" }, node);
        el("circle", { cx: x, cy: y, r, fill: col, "fill-opacity": 0.12, stroke: col, "stroke-opacity": 0.55 }, node);
        const n = Math.round(g.posts / 120);
        const c = (r * 0.92) / Math.sqrt(n + 1);
        for (let i = 0; i < n; i++) {
          const rr = c * Math.sqrt(i + 0.5), th = i * 2.39996;
          el("circle", { cx: x + rr * Math.cos(th), cy: y + rr * Math.sin(th), r: Math.min(1.6, c * 0.42), fill: col, opacity: 0.9 }, node);
        }
        const below = y > cy;
        const SHORT = { "Adventure & sci-fi stories": "Adventure", "Lucid dreams & everyday places": "Lucid & everyday", "Nightmares & sleep paralysis": "Nightmares" };
        text(node, x, below ? y + r + 18 : y - r - 22, W < 520 ? (SHORT[g.name] || g.name) : g.name, "lbl-text", { "text-anchor": "middle" });
        text(node, x, below ? y + r + 32 : y - r - 8, pct(g.share, 1), "val-text", { "text-anchor": "middle" });
      });
      svg.querySelectorAll(".type-node").forEach((n) => {
        const go = () => showDetail(n.dataset.name);
        n.addEventListener("click", go);
        n.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
      });
      text(svg, 16, H - 14, W < 520 ? "Area ∝ posts · one dot ≈ 120 posts" : `Area ∝ posts · one dot ≈ 120 posts · ${fmtInt(T.n_posts)} Period-A dreams`, "tick");
      showDetail(active);
    }
    onResize(render);
  }

  function kDial() {
    const T = D.types;
    const rows = T.across_K;
    const slider = $("#k-slider");
    const waffle = $("#waffle");
    for (let i = 0; i < 100; i++) waffle.appendChild(document.createElement("i"));
    const cells = [...waffle.children];
    const COL = { pure: C.text, mid: "#6c6aa8", mixed: "#34365a" };
    function update() {
      const K = +slider.value;
      const r = rows.find((x) => x.K === K);
      $("#k-value").textContent = `K = ${K}`;
      const nP = Math.round(r.pure * 100), nM = Math.round(r.mixed * 100), nB = 100 - nP - nM;
      cells.forEach((c, i) => {
        const kind = i < nP ? "pure" : i < nP + nB ? "mid" : "mixed";
        c.style.background = COL[kind];
        c.style.boxShadow = kind === "pure" ? "0 0 8px rgba(242,240,234,.55)" : "none";
        c.style.transform = kind === "mixed" ? "scale(.82)" : "scale(1)";
      });
      const story = K === 4 ? "At four types, dreams are fairly distinct." : K === 5 ? "At five types, most dreams still belong mainly to one." : "From six types up, most dreams are blends of several themes.";
      $("#k-readout").innerHTML = `
        <div><i style="background:${COL.pure}"></i><span>Nearly pure <small>(one type &gt; 80%)</small></span><strong>${pct(r.pure, 0)}</strong></div>
        <div><i style="background:${COL.mid}"></i><span>In between</span><strong>${100 - Math.round(r.pure * 100) - Math.round(r.mixed * 100)}%</strong></div>
        <div><i style="background:${COL.mixed};outline:1px solid #6f6f8c"></i><span>Mixed <small>(no type &gt; 50%)</small></span><strong>${pct(r.mixed, 0)}</strong></div>
        <p>${story}</p>`;
      drawChart(K);
    }
    function drawChart(K) {
      const f = frame($("#k-chart"), 190, { t: 14, r: 60, b: 28, l: 40 });
      const x = lin(4, 20, f.m.l, f.m.l + f.iw);
      const y = lin(0, 1, f.m.t + f.ih, f.m.t);
      yAxis(f, y, [0, 0.5, 1], (v) => pct(v, 0));
      const band = rows.filter((r) => r.mixed_lo !== null);
      el("path", { d: pathOf(band.map((r) => [x(r.K), y(r.mixed_hi)])) + "L" + band.slice().reverse().map((r) => `${x(r.K)},${y(r.mixed_lo)}`).join("L") + "Z", fill: C.grey, opacity: 0.18 }, f.svg);
      el("path", { d: pathOf(rows.map((r) => [x(r.K), y(r.mixed)])), fill: "none", stroke: C.grey, "stroke-width": 2 }, f.svg);
      el("path", { d: pathOf(rows.map((r) => [x(r.K), y(r.pure)])), fill: "none", stroke: C.text, "stroke-width": 2 }, f.svg);
      const last = rows[rows.length - 1];
      text(f.svg, x(20) + 6, y(last.mixed) + 4, "mixed", "dim-text");
      text(f.svg, x(20) + 6, y(last.pure) + 4, "pure", "dim-text");
      const r = rows.find((q) => q.K === K);
      el("line", { x1: x(K), x2: x(K), y1: f.m.t, y2: f.m.t + f.ih, stroke: C.acid, "stroke-dasharray": "3 3" }, f.svg);
      el("circle", { cx: x(K), cy: y(r.mixed), r: 5, fill: C.grey, stroke: C.card, "stroke-width": 2 }, f.svg);
      el("circle", { cx: x(K), cy: y(r.pure), r: 5, fill: C.text, stroke: C.card, "stroke-width": 2 }, f.svg);
      [4, 8, 12, 16, 20].forEach((k) => text(f.svg, x(k), f.H - 8, "K=" + k, "tick", { "text-anchor": "middle" }));
      // hover
      const hit = el("rect", { x: f.m.l, y: f.m.t, width: f.iw, height: f.ih, fill: "transparent", style: "cursor:pointer" }, f.svg);
      hit.addEventListener("click", (ev) => {
        const rr = f.svg.getBoundingClientRect();
        slider.value = Math.round(x.inv(((ev.clientX - rr.left) / rr.width) * f.W));
        update();
      });
      hit.addEventListener("mousemove", (ev) => {
        const rr = f.svg.getBoundingClientRect();
        const k = Math.max(4, Math.min(20, Math.round(x.inv(((ev.clientX - rr.left) / rr.width) * f.W))));
        const q = rows.find((z) => z.K === k);
        showTip(`<span class="tt-k">K = ${k}</span><br>Mixed <b>${pct(q.mixed, 0)}</b>${q.mixed_lo !== null ? ` <span class="tt-k">(${pct(q.mixed_lo, 0)}–${pct(q.mixed_hi, 0)} over 6 settings)</span>` : ""}<br>Nearly pure <b>${pct(q.pure, 0)}</b>`, ev.clientX, rr.top + 10);
      });
      hit.addEventListener("mouseleave", hideTip);
    }
    slider.addEventListener("input", update);
    onResize(update);
  }

  function kVote() {
    const T = D.types;
    let mode = "eigen";
    seg($("#kvote-tabs"), [{ key: "eigen", label: "Eigenvalues" }, { key: "repro", label: "Reproducibility" }], mode, (k) => { mode = k; render(); });
    function render() {
      const f = frame($("#kvote-chart"), 200, { t: 18, r: 14, b: 28, l: 40 });
      if (mode === "eigen") {
        const ev = T.eigenvalues;
        const x = lin(0.5, ev.length + 0.5, f.m.l, f.m.l + f.iw);
        const ticks = niceTicks(Math.floor(Math.min(...ev) - 2), Math.ceil(Math.max(...ev) + 1), 4);
        const y = lin(ticks[0], ticks[ticks.length - 1], f.m.t + f.ih, f.m.t);
        yAxis(f, y, ticks, (v) => v);
        el("path", { d: pathOf(ev.map((v, i) => [x(i + 1), y(v)])), fill: "none", stroke: C.dim, "stroke-width": 1.5 }, f.svg);
        ev.forEach((v, i) => el("circle", { cx: x(i + 1), cy: y(v), r: i === 3 || i === 4 ? 5 : 3.5, fill: i < 4 ? C.acid : C.dim, stroke: C.card, "stroke-width": 1.5 }, f.svg));
        const gx = (x(4) + x(5)) / 2;
        el("line", { x1: gx, x2: gx, y1: f.m.t, y2: f.m.t + f.ih, stroke: C.acid, "stroke-dasharray": "3 3" }, f.svg);
        text(f.svg, gx + 6, f.m.t + 10, `largest gap: after the ${T.largest_gap_K}th (${(ev[3] - ev[4]).toFixed(1)})`, "ann-strong");
        ev.forEach((_, i) => text(f.svg, x(i + 1), f.H - 8, i + 1, "tick", { "text-anchor": "middle" }));
        $("#kvote-text").innerHTML = `The network’s eigenvalues drop most sharply after the 4th, a sign of four groups. <b>We show five anyway</b>, because the fifth type separates nightmares from lucid and everyday dreams, and the paper reports four as a check.`;
      } else {
        const S = T.stability;
        const x = lin(3.5, 20.5, f.m.l, f.m.l + f.iw);
        const y = lin(0.5, 0.95, f.m.t + f.ih, f.m.t);
        yAxis(f, y, [0.5, 0.6, 0.7, 0.8, 0.9], (v) => v.toFixed(1));
        S.K.forEach((k, i) => {
          const m = S.mean[i], se = S.se[i];
          const col = k === 4 ? C.acid : k === 5 ? C.violet : C.dim;
          el("line", { x1: x(k), x2: x(k), y1: y(m - 2 * se), y2: y(m + 2 * se), stroke: col, "stroke-width": 1.5 }, f.svg);
          el("circle", { cx: x(k), cy: y(m), r: k <= 5 ? 5 : 3.5, fill: col, stroke: C.card, "stroke-width": 1.5 }, f.svg);
        });
        text(f.svg, x(4) + 9, y(S.mean[0]) + 4, `K=4: ${S.mean[0].toFixed(2)}`, "val-text");
        text(f.svg, x(5) + 9, y(S.mean[1]) + 14, `K=5: ${S.mean[1].toFixed(2)}`, "val-text");
        [4, 8, 12, 16, 20].forEach((k) => text(f.svg, x(k), f.H - 8, "K=" + k, "tick", { "text-anchor": "middle" }));
        $("#kvote-text").innerHTML = `Refit on two random halves of the posts: how often do they agree? <b>Four types agree best</b>, clearly ahead of any other number. Keeping one post per author (${fmtInt(T.one_per_author.posts)} posts) still points the same way.`;
      }
    }
    onResize(render, "#kvote-chart");
  }

  // ------------------------------------------------------------------ ACT III covid
  function pandemicLine() {
    const M = D.monthly;
    let key = "pandemic";
    seg($("#event-tabs"), [{ key: "pandemic", label: "Pandemic words" }, { key: "war", label: "War words" }], key, (k) => { key = k; render(); });
    function render() {
      const vals = key === "pandemic" ? M.pandemic_share : M.war_share;
      const f = frame($("#pandemic-chart"), 290, { t: 30, r: 18, b: 30, l: 46 });
      const x = lin(-0.5, months.length - 0.5, f.m.l, f.m.l + f.iw);
      const ticks = niceTicks(0, Math.max(...vals) * 1.08, 4);
      const y = lin(0, ticks[ticks.length - 1], f.m.t + f.ih, f.m.t);
      el("rect", { x: x(-0.5), y: f.m.t, width: x(mIndex("2023-06") + 0.5) - x(-0.5), height: f.ih, fill: "rgba(220,232,77,.035)" }, f.svg);
      yAxis(f, y, ticks, (v) => pct(v, v < 0.1 ? 0 : 0));
      el("path", { d: linePath(vals, x, y) + `L${x(months.length - 1)},${y(0)}L${x(0)},${y(0)}Z`, fill: key === "pandemic" ? C.acid : C.t[1], opacity: 0.12 }, f.svg);
      drawIn(el("path", { d: linePath(vals, x, y), fill: "none", stroke: key === "pandemic" ? C.acid : C.t[1], "stroke-width": 2 }, f.svg));
      const iMax = vals.indexOf(Math.max(...vals));
      el("circle", { cx: x(iMax), cy: y(vals[iMax]), r: 4.5, fill: key === "pandemic" ? C.acid : C.t[1], stroke: C.card, "stroke-width": 2 }, f.svg);
      text(f.svg, x(iMax) + 9, y(vals[iMax]) + 4, `${monthName(months[iMax])}: ${pct(vals[iMax], 1)} of posts`, "val-text");
      text(f.svg, x(1), f.m.t - 10, "PERIOD A · tests use these months", "tick");
      yearAxis(f, x);
      monthHover(f, x, [0, months.length - 1], (i, g) => {
        el("circle", { cx: x(i), cy: y(vals[i]), r: 4, fill: C.text }, g);
        return `<span class="tt-k">${monthName(months[i])}</span><br><b>${pct(vals[i], 2)}</b> of posts name ${key === "pandemic" ? "the pandemic" : "a war"}`;
      });
    }
    onResize(render, "#pandemic-chart");
  }

  function game() {
    const CV = D.covid;
    const P = CV.placebos_lag1;
    const covid = { HC: CV.onset.HC_plus, maxz: CV.lfdr_covid.all_words.words[0].z, isCovid: true, start: "2020-03" };
    const bars = shuffle([...P.map((p) => ({ HC: p.HC_plus, maxz: p.max_abs_z, start: p.start })), covid], rng(2020));
    let revealed = false, guessed = null, mode = "hc", size = "natural";
    const tabs = $("#game-tabs");
    function stats() {
      const pl = P;
      return {
        hcMax: Math.max(...pl.map((p) => p.HC_plus)),
        zMax: Math.max(...pl.map((p) => p.max_abs_z)),
      };
    }
    let firstGame = true;
    function render() {
      const st = stats();
      const f = frame($("#game-chart"), 320, { t: 30, r: 120, b: 24, l: 40 });
      const val = (b) => (mode === "hc" ? b.HC : b.maxz);
      const top = Math.max(...bars.map(val)) * 1.15;
      const ticks = niceTicks(0, top, 4);
      const y = lin(0, ticks[ticks.length - 1], f.m.t + f.ih, f.m.t);
      yAxis(f, y, ticks, (v) => v);
      el("line", { x1: f.m.l, x2: f.m.l + f.iw, y1: y(0), y2: y(0), class: "axis-line" }, f.svg);
      const bw = f.iw / bars.length;
      const head = Math.max(4, Math.min(9, bw * 0.36));
      const animate = firstGame;
      firstGame = false;
      bars.forEach((b, i) => {
        const v = val(b);
        const isC = b.isCovid && revealed;
        const cx = f.m.l + (i + 0.5) * bw;
        let col = "#c7c2f5";
        if (revealed) col = isC ? C.acid : C.grey;
        if (!revealed && guessed === i) col = C.text;
        const outer = el("g", { class: "lantern" + (animate ? " rise" : ""), style: `--h:${y(0) - y(v)}px;--d:${(i * 0.035).toFixed(3)}s` }, f.svg);
        if (isC && size === "small") {
          const rg = mode === "hc" ? CV.shrunk.HC_range : CV.shrunk.maxz_range;
          el("line", { x1: cx, x2: cx, y1: y(0), y2: y(v), stroke: C.acid, "stroke-opacity": 0.35, "stroke-dasharray": "2 4" }, outer);
          el("circle", { cx, cy: y(v), r: head, fill: "none", stroke: C.acid, "stroke-dasharray": "2 3", opacity: 0.6 }, outer);
          el("line", { x1: cx, x2: cx, y1: y(0), y2: y(rg[0]), stroke: C.acid, "stroke-opacity": 0.5 }, outer);
          el("rect", { x: cx - head, y: y(rg[1]), width: 2 * head, height: y(rg[0]) - y(rg[1]), rx: head, fill: C.acid, opacity: 0.9, class: "grow" }, outer);
          text(outer, cx, y(rg[1]) - 10, `${rg[0]}–${rg[1]}`, "val-text", { "text-anchor": "middle" });
          return;
        }
        el("line", { x1: cx, x2: cx, y1: y(0), y2: y(v) + head, stroke: col, "stroke-opacity": revealed && !isC ? 0.3 : 0.5 }, outer);
        const bob = el("g", { class: "bob", style: `--d:${(-(i * 0.37) % 3.6).toFixed(2)}s` }, outer);
        el("circle", { cx, cy: y(v), r: head * 2.3, fill: col, opacity: isC ? 0.35 : 0.12, class: "glow" }, bob);
        el("circle", { cx, cy: y(v), r: head, fill: col, opacity: revealed && !isC ? 0.6 : 1 }, bob);
        if (isC) text(outer, cx, y(v) - head * 2.4 - 4, v.toFixed(1), "val-text", { "text-anchor": "middle" });
        const hit = el("rect", { x: cx - bw / 2, y: f.m.t, width: bw, height: f.ih, fill: "transparent" }, outer);
        hit.addEventListener("mouseenter", (ev) => {
          if (!revealed) { bob.querySelectorAll("circle").forEach((c) => c.setAttribute("fill", C.acid)); showTip("Is this one COVID? Click to guess.", ev.clientX, ev.clientY - 6); return; }
          const lab = b.isCovid ? "COVID onset" : "Ordinary year";
          showTip(`<b>${lab}</b><br><span class="tt-k">${monthName(b.start)}–${monthName(addMonths(b.start, 3)).split(" ")[0]} vs a year earlier</span><br>Broad (HC<sup>+</sup>) ${b.HC.toFixed(2)} · top word ${b.maxz.toFixed(1)}`, ev.clientX, ev.clientY - 6);
        });
        hit.addEventListener("mouseleave", () => { hideTip(); if (!revealed) bob.querySelectorAll("circle").forEach((c) => c.setAttribute("fill", col)); });
        hit.addEventListener("click", () => { if (!revealed) { hideTip(); guessed = i; reveal(); } });
      });
      if (revealed) {
        const ref = mode === "hc" ? st.hcMax : st.zMax;
        el("line", { x1: f.m.l, x2: f.m.l + f.iw + 6, y1: y(ref), y2: y(ref), stroke: C.text, "stroke-dasharray": "4 4", opacity: 0.7 }, f.svg);
        text(f.svg, f.m.l + f.iw + 10, y(ref) + 4, `highest ordinary`, "dim-text");
        text(f.svg, f.m.l + f.iw + 10, y(ref) + 17, `year: ${ref.toFixed(1)}`, "dim-text");
      }
      text(f.svg, f.m.l, f.m.t - 14, mode === "hc" ? "height = broad change across many words (HC⁺)" : "height = change in the single most-changed word (|z|)", "tick");
    }
    function reveal() {
      revealed = true;
      const ci = bars.findIndex((b) => b.isCovid);
      const right = guessed === ci;
      $("#game-title").textContent = right ? "Found it: COVID floats highest." : "Nope. COVID is the highest one.";
      $("#game-how").textContent = "Now flip the two switches.";
      tabs.hidden = false;
      $("#game-foot").hidden = false;
      setText();
      render();
    }
    function setText() {
      const st = stats();
      const sh = CV.shrunk;
      const msg = {
        "hc-natural": `COVID is highest, but it also has ${((CV.natural_size.sizes[0] + CV.natural_size.sizes[1]) / (CV.placebo.median_sizes[0] + CV.placebo.median_sizes[1])).toFixed(1)}× more posts. Try <b>Equal size</b>.`,
        "hc-small": `At equal size COVID wins only <b>${pct(sh.share_HC_beats, 0)}</b> of the time. Mostly a sample-size effect.`,
        "maxz-natural": `One word, <b>quarantine</b>, changed about twice as much as any word in a normal year.`,
        "maxz-small": `Even at equal size, <b>quarantine</b> wins every time. COVID changed words, not dreams.`,
      };
      $("#game-text").innerHTML = msg[`${mode}-${size}`];
    }
    seg($("#game-test"), [{ key: "hc", label: "Broad change" }, { key: "maxz", label: "Top word" }], "hc", (k) => { mode = k; setText(); render(); });
    seg($("#game-size"), [{ key: "natural", label: "Full size" }, { key: "small", label: "Equal size" }], "natural", (k) => { size = k; setText(); render(); });
    const words = CV.lfdr_covid.all_words;
    $("#game-foot").innerHTML = `
      <div><strong>${words.event_words_among_listed} of ${words.n}</strong><span>words that stood out were pandemic words</span></div>
      <div><strong>Normal</strong><span>without those words, COVID looks like an ordinary year</span></div>
      <div><strong>${pct(D.covid.context.share_context_only, 0)}</strong><span>of pandemic mentions are about waking life, ${pct(D.covid.context.share_inside_dream_only, 0)} inside the dream</span></div>`;
    onResize(render, "#game-chart");
  }

  function powerGrid() {
    const G = D.covid.power_grid;
    let key = "power_HC";
    seg($("#power-tabs"), [{ key: "power_HC", label: "HC⁺" }, { key: "power_maxz", label: "Top word" }], key, (k) => { key = k; render(); });
    const ks = [...new Set(G.map((g) => g.k_words))].sort((a, b) => a - b);
    const rs = [...new Set(G.map((g) => g.rel_increase))].sort((a, b) => a - b);
    function render() {
      const f = frame($("#power-chart"), 240, { t: 10, r: 6, b: 44, l: 48 });
      const cw = f.iw / rs.length, ch = f.ih / ks.length;
      ks.slice().reverse().forEach((k, ri) => {
        rs.forEach((r, ci) => {
          const cell = G.find((g) => g.k_words === k && g.rel_increase === r);
          const v = cell[key];
          const x0 = f.m.l + ci * cw, y0 = f.m.t + ri * ch;
          const rect = el("rect", { x: x0 + 1, y: y0 + 1, width: cw - 2, height: ch - 2, rx: 3, fill: C.violet, "fill-opacity": 0.06 + 0.86 * v, class: "drop", style: `--d:${((ri + ci) * 0.05).toFixed(2)}s` }, f.svg);
          const hl = k === 300 && r === 0.2 && key === "power_HC";
          if (hl) el("rect", { x: x0 + 1, y: y0 + 1, width: cw - 2, height: ch - 2, rx: 3, fill: "none", stroke: C.acid, "stroke-width": 2 }, f.svg);
          text(f.svg, x0 + cw / 2, y0 + ch / 2 + 4, v.toFixed(1).replace("1.0", "1").replace("0.0", "0"), "tick", { "text-anchor": "middle", fill: v > 0.55 ? C.night : C.dim, style: `fill:${v > 0.55 ? C.night : C.dim}` });
          rect.addEventListener("mousemove", (ev) => showTip(`+${Math.round(r * 100)}% in <b>${k}</b> words<br>power <b>${v.toFixed(2)}</b>`, ev.clientX, ev.clientY - 6));
          rect.addEventListener("mouseleave", hideTip);
        });
      });
      ks.slice().reverse().forEach((k, ri) => text(f.svg, f.m.l - 6, f.m.t + ri * ch + ch / 2 + 4, k, "tick", { "text-anchor": "end" }));
      rs.forEach((r, ci) => text(f.svg, f.m.l + ci * cw + cw / 2, f.m.t + f.ih + 14, "+" + Math.round(r * 100) + "%", "tick", { "text-anchor": "middle" }));
      text(f.svg, f.m.l, f.H - 4, "columns: rise per word · rows: how many words rise", "tick");
      const cell = G.find((g) => g.k_words === 300 && g.rel_increase === 0.2);
      $("#power-text").innerHTML = key === "power_HC"
        ? `We planted fake changes into ordinary years. If 300 words each rose by 20%, the broad test caught it <b>${Math.round(cell.power_HC * 100)}% of the time</b> (outlined). <b>So “no broad change” is not a blind spot.</b>`
        : `The top-word test catches a few words rising a lot (bottom right), the kind of change COVID made.`;
    }
    onResize(render, "#power-chart");
  }

  function ventBars() {
    const V = D.covid.vent;
    const rows = [
      { sub: "r/Dreams", col: C.t[0], hc: V.dreams["all words"].covid_HC_median / V.dreams["all words"].placebo_HC_max, z: V.dreams["all words"].covid_maxz_median / V.dreams["all words"].placebo_maxz_max },
      { sub: "r/Vent", col: C.t[1], hc: V.vent["all words"].covid_HC_median / V.vent["all words"].placebo_HC_max, z: V.vent["all words"].covid_maxz_median / V.vent["all words"].placebo_maxz_max },
    ];
    function render() {
      const f = frame($("#vent-chart"), 220, { t: 22, r: 44, b: 46, l: 92 });
      const max = Math.ceil(Math.max(...rows.map((r) => Math.max(r.hc, r.z))));
      const x = lin(0, max, f.m.l, f.m.l + f.iw);
      const groups = [["Broad (HC⁺)", "hc"], ["Top word", "z"]];
      const gh = f.ih / 2;
      el("rect", { x: x(1), y: f.m.t - 6, width: x(max) - x(1), height: f.ih + 6, fill: "rgba(220,232,77,.05)" }, f.svg);
      text(f.svg, x(max), f.m.t - 10, "bigger than any ordinary year →", "tick", { "text-anchor": "end" });
      const movers = [];
      groups.forEach(([lab, k], gi) => {
        text(f.svg, f.m.l - 10, f.m.t + gi * gh + gh / 2 + 4, lab, "dim-text", { "text-anchor": "end" });
        rows.forEach((r, ri) => {
          const yy = f.m.t + gi * gh + gh / 2 - 9 + ri * 20;
          el("line", { x1: x(0), x2: x(max), y1: yy, y2: yy, stroke: "rgba(255,255,255,.07)", "stroke-width": 6, "stroke-linecap": "round" }, f.svg);
          const stem = el("line", { x1: x(0), x2: x(r[k]), y1: yy, y2: yy, stroke: r.col, "stroke-width": 2.5, "stroke-linecap": "round", class: reduced ? "" : "growx", style: `--d:${(0.2 + ri * 0.25 + gi * 0.5).toFixed(2)}s` }, f.svg);
          const g = el("g", { class: "slide", style: `transform:translateX(${reduced ? x(r[k]) - x(0) : 0}px)` }, f.svg);
          el("circle", { cx: x(0), cy: yy, r: 7, fill: r.col, stroke: C.card, "stroke-width": 2 }, g);
          text(g, x(0) + 12, yy + 4, `${r[k].toFixed(1)}×`, "val-text");
          movers.push([g, x(r[k]) - x(0), 0.2 + ri * 0.25 + gi * 0.5]);
        });
      });
      el("line", { x1: x(1), x2: x(1), y1: f.m.t - 6, y2: f.m.t + f.ih, stroke: C.text, "stroke-dasharray": "4 4" }, f.svg);
      text(f.svg, x(1) - 4, f.m.t + f.ih + 14, "1× = highest ordinary year", "tick", { "text-anchor": "middle" });
      rows.forEach((r, i) => { el("circle", { cx: f.m.l + i * 90 + 5, cy: f.H - 9, r: 5, fill: r.col }, f.svg); text(f.svg, f.m.l + i * 90 + 15, f.H - 5, r.sub, "dim-text"); });
      requestAnimationFrame(() => requestAnimationFrame(() => movers.forEach(([g, dx, d]) => { g.style.transitionDelay = d + "s"; g.style.transform = `translateX(${dx}px)`; })));
    }
    $("#vent-text").innerHTML = `Dots past the 1× line beat every ordinary year. Both subreddits name the pandemic (top word), but <b>only r/Vent shifted broadly</b>. Same size in both: ${fmtInt(D.covid.vent_window)} posts per window, ${D.covid.vent_n_placebos} ordinary year-pairs.`;
    onResize(render, "#vent-chart");
  }

  // ------------------------------------------------------------------ ACT IV writing
  function markers() {
    const MK = D.monthly.markers;
    const defs = [
      { k: "em_dash", label: "em dash —", col: C.violet, grp: "AI-style" },
      { k: "genuinely", label: "genuinely", col: C.t[4], grp: "AI-style" },
      { k: "unsettling", label: "unsettling", col: C.t[1], grp: "AI-style" },
      { k: "lingering", label: "lingering", col: C.t[3], grp: "AI-style" },
      { k: "double_hyphen", label: "double hyphen --", col: C.t[0], grp: "Keyboard controls", dash: true },
      { k: "curly_apostrophe", label: "curly apostrophe ’", col: C.t[2], grp: "Keyboard controls", dash: true },
      { k: "slang_lol_idk", label: "lol / idk", col: C.green, grp: "Slang", dash: true },
    ];
    const on = new Set(["em_dash", "genuinely", "double_hyphen", "curly_apostrophe"]);
    let scale = "index";
    const chips = $("#marker-chips");
    let lastGrp = "";
    defs.forEach((d) => {
      if (d.grp !== lastGrp) { const s = document.createElement("span"); s.className = "group-label"; s.textContent = d.grp.toUpperCase(); chips.appendChild(s); lastGrp = d.grp; }
      const b = document.createElement("button");
      b.type = "button";
      b.innerHTML = `<i class="${d.dash ? "dash" : ""}" style="background:${d.col};color:${d.col}"></i>${d.label}`;
      b.setAttribute("aria-pressed", String(on.has(d.k)));
      b.addEventListener("click", () => { on.has(d.k) ? on.delete(d.k) : on.add(d.k); b.setAttribute("aria-pressed", String(on.has(d.k))); render(); });
      chips.appendChild(b);
    });
    seg($("#marker-scale"), [{ key: "index", label: "× pre-ChatGPT level" }, { key: "share", label: "% of posts" }], scale, (k) => { scale = k; render(); });
    const b0 = mIndex("2021-07"), b1 = mIndex("2022-11");
    const base = {};
    defs.forEach((d) => { const v = MK[d.k].slice(b0, b1 + 1).filter((z) => z !== null); base[d.k] = v.reduce((a, b) => a + b, 0) / v.length; });
    const P = D.writing.periods;
    const pre = P["pre_ChatGPT_2021-07..2022-11"], late = P["2025-01..2026-09"];
    $("#marker-note").textContent = `3-month moving average. Length-adjusted, the em dash goes from ${pct(pre.em_dash, 2)} of posts before ChatGPT to ${pct(late.em_dash, 2)} in 2025–26 (×${D.writing.ratio_late_to_pre.em_dash}); keyboard controls stay within ${Math.min(D.writing.ratio_late_to_pre.double_hyphen, D.writing.ratio_late_to_pre.spaced_hyphen, D.writing.ratio_late_to_pre.curly_apostrophe).toFixed(2)}–${Math.max(D.writing.ratio_late_to_pre.double_hyphen, D.writing.ratio_late_to_pre.spaced_hyphen, D.writing.ratio_late_to_pre.curly_apostrophe).toFixed(2)}× their baseline.`;
    function render() {
      const active = defs.filter((d) => on.has(d.k));
      const f = frame($("#marker-chart"), 360, { t: 36, r: 130, b: 30, l: 48 });
      const x = lin(-0.5, months.length - 0.5, f.m.l, f.m.l + f.iw);
      const sm = {};
      active.forEach((d) => { const s = movingAvg(MK[d.k], 1); sm[d.k] = scale === "index" ? s.map((v) => (v === null ? null : v / base[d.k])) : s; });
      const all = active.flatMap((d) => sm[d.k].filter((v) => v !== null));
      const hi = all.length ? Math.max(...all) : 1;
      const ticks = niceTicks(0, hi * 1.06, 5);
      const y = lin(0, ticks[ticks.length - 1], f.m.t + f.ih, f.m.t);
      yAxis(f, y, ticks, scale === "index" ? (v) => v + "×" : (v) => pct(v, v < 0.05 ? 1 : 0));
      if (scale === "index") { el("line", { x1: f.m.l, x2: f.m.l + f.iw, y1: y(1), y2: y(1), stroke: C.text, opacity: 0.35 }, f.svg); }
      el("rect", { x: x(b0), y: f.m.t, width: x(b1) - x(b0), height: f.ih, fill: "rgba(255,255,255,.035)" }, f.svg);
      text(f.svg, x(b0) + 3, f.m.t + f.ih - 6, "baseline", "tick");
      annotate(f, x, [{ month: "2022-11", label: "ChatGPT" }, { month: "2024-11", label: "Nov 2024 cutoff" }], -28);
      yearAxis(f, x);
      const ends = [];
      active.forEach((d) => {
        const pth = el("path", { d: linePath(sm[d.k], x, y), fill: "none", stroke: d.col, "stroke-width": d.k === "em_dash" ? 2.6 : 1.8, "stroke-dasharray": d.dash ? "5 4" : null }, f.svg);
        if (!d.dash) drawIn(pth); else pth.classList.add("fade-in");
        const li = sm[d.k].length - 1 - [...sm[d.k]].reverse().findIndex((v) => v !== null);
        ends.push({ d, y: y(sm[d.k][li]), x: x(li) });
      });
      ends.sort((a, b) => a.y - b.y);
      for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
      ends.forEach((e) => { el("circle", { cx: e.x, cy: y(sm[e.d.k][sm[e.d.k].length - 1 - [...sm[e.d.k]].reverse().findIndex((v) => v !== null)]), r: 3, fill: e.d.col }, f.svg); text(f.svg, e.x + 8, e.y + 4, e.d.label, "lbl-text"); });
      monthHover(f, x, [1, months.length - 2], (i, g) => {
        const lines = active.map((d) => {
          const v = sm[d.k][i];
          if (v === null) return "";
          el("circle", { cx: x(i), cy: y(v), r: 3.5, fill: d.col, stroke: C.card, "stroke-width": 1.5 }, g);
          return `<br><span style="color:${d.col}">●</span> ${d.label} <b>${scale === "index" ? v.toFixed(2) + "×" : pct(v, 2)}</b>`;
        }).join("");
        return `<span class="tt-k">${monthName(months[i])}</span>${lines}`;
      });
    }
    onResize(render, "#marker-chart");
  }

  function calibration() {
    const H = D.writing.headline;
    const samples = [
      { key: "full", label: "All posts" },
      { key: "no_em_dash_posts", label: "No em-dash posts" },
      { key: "restricted", label: "Restricted" },
    ];
    const statDefs = [
      { key: "hc", label: "HC⁺ (dense change)", short: "HC⁺" },
      { key: "sigma", label: "σ̂ (spread of z)", short: "σ̂" },
      { key: "hc_en", label: "Empirical-null HC", short: "empirical-null HC" },
    ];
    let sample = "full", stat = "hc";
    seg($("#calib-sample"), samples, sample, (k) => { sample = k; render(); });
    seg($("#calib-stat"), statDefs.map((s) => ({ key: s.key, label: s.label })), stat, (k) => { stat = k; render(); });
    let nodes = null;
    function render() {
      const box = $("#calib-chart");
      const h = H[sample];
      const pv = h.placebo.map((p) => p[stat]);
      const ev = h.event[stat];
      // fixed domain across samples so movement is visible
      const allVals = Object.values(H).flatMap((s) => [s.event[stat], ...s.placebo.map((p) => p[stat])]);
      let lo = Math.min(...allVals), hi = Math.max(...allVals);
      const pad = (hi - lo) * 0.08; lo -= pad; hi += pad;
      const fresh = !nodes || box.dataset.stat !== stat || box.dataset.w !== String(box.clientWidth);
      const f = fresh ? frame(box, 230, { t: 30, r: 24, b: 34, l: 24 }) : nodes.f;
      const x = lin(lo, hi, f.m.l, f.m.l + f.iw);
      const cy = f.m.t + f.ih * 0.55;
      // beeswarm
      const r = 6.5;
      const sorted = pv.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v);
      const placed = [];
      const pos = new Array(pv.length);
      sorted.forEach(({ v, i }) => {
        const px = x(v);
        let off = 0, k = 0;
        while (placed.some((p) => Math.abs(p[0] - px) < 2 * r && Math.abs(p[1] - (cy + off)) < 2 * r)) { k++; off = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (2 * r - 1); }
        placed.push([px, cy + off]);
        pos[i] = [px, cy + off];
      });
      const pmax = Math.max(...pv);
      const above = pv.filter((v) => v >= ev).length;
      if (fresh) {
        box.dataset.stat = stat; box.dataset.w = String(box.clientWidth);
        const ticks = niceTicks(lo, hi, 6).filter((t) => t >= lo && t <= hi);
        const ga = el("g", { class: "axis" }, f.svg);
        el("line", { x1: f.m.l, x2: f.m.l + f.iw, y1: f.m.t + f.ih, y2: f.m.t + f.ih, class: "axis-line" }, ga);
        ticks.forEach((t) => { el("line", { x1: x(t), x2: x(t), y1: f.m.t, y2: f.m.t + f.ih, stroke: "rgba(255,255,255,.05)" }, ga); text(ga, x(t), f.m.t + f.ih + 16, stat === "sigma" ? t.toFixed(3) : t, "tick", { "text-anchor": "middle" }); });
        const maxLine = el("line", { y1: f.m.t + 4, y2: f.m.t + f.ih, stroke: C.text, "stroke-dasharray": "4 4", opacity: 0.6, style: "transition:transform .7s cubic-bezier(.2,.7,.2,1)" }, f.svg);
        const maxLab = text(f.svg, 5, f.m.t + f.ih - 6, "largest placebo", "tick", { "text-anchor": "start", style: "transition:transform .7s cubic-bezier(.2,.7,.2,1)" });
        const gp = el("g", {}, f.svg);
        const circles = pv.map((_, i) => {
          const c = el("circle", { cx: 0, cy: 0, r: r - 0.8, fill: C.grey, opacity: 0.6, style: "transition:transform .7s cubic-bezier(.2,.7,.2,1)" }, gp);
          c.addEventListener("mousemove", (e) => showTip(`<b>Placebo split</b><br><span class="tt-k">cutoff ${monthName(H[sample].placebo[i].cutoff)} · 16 vs 23 months</span><br>${statDefs.find((s) => s.key === stat).short} = <b>${H[sample].placebo[i][stat]}</b>`, e.clientX, e.clientY - 8));
          c.addEventListener("mouseleave", hideTip);
          return c;
        });
        const evG = el("g", { style: "transition:transform .7s cubic-bezier(.2,.7,.2,1)" }, f.svg);
        el("circle", { r: 16, fill: C.violet, opacity: 0.18 }, evG);
        el("circle", { r: 8.5, fill: C.violet, stroke: C.card, "stroke-width": 2 }, evG);
        const evT = text(evG, 0, -22, "", "val-text", { "text-anchor": "middle" });
        nodes = { f, circles, evG, evT, maxLine, maxLab };
      }
      nodes.circles.forEach((c, i) => { c.style.transform = `translate(${pos[i][0]}px, ${pos[i][1]}px)`; });
      nodes.maxLine.style.transform = `translateX(${x(pmax)}px)`;
      nodes.maxLab.style.transform = `translateX(${x(pmax)}px)`;
      nodes.evG.style.transform = `translate(${x(ev)}px, ${f.m.t + f.ih * 0.18}px)`;
      nodes.evT.textContent = `Nov 2024 split: ${stat === "sigma" ? ev.toFixed(3) : ev.toFixed(1)}`;
      const anchor = x(ev) > f.m.l + f.iw * 0.7 ? "end" : x(ev) < f.m.l + f.iw * 0.3 ? "start" : "middle";
      nodes.evT.setAttribute("text-anchor", anchor);
      nodes.evT.setAttribute("x", anchor === "end" ? 10 : anchor === "start" ? -10 : 0);
      const sLab = samples.find((s) => s.key === sample).label.toLowerCase();
      const beats = above === 0;
      const reading = {
        hc: { full: "The dense test sees a shift no ordinary period matches.", no_em_dash_posts: "Drop the ~5% of later posts with an em dash and the shift falls back into ordinary drift.", restricted: "English, non-question posts with no em dash and no style or AI words: ordinary drift." },
        sigma: { full: "σ̂ above 1 means many words moved a little at once, a dense change.", no_em_dash_posts: "Without em-dash posts the spread is ordinary.", restricted: "Ordinary spread." },
        hc_en: { full: "The empirical null re-centres on the bulk of words and absorbs dense change, so by itself it would miss the shift.", no_em_dash_posts: "Inside the placebo range.", restricted: "Inside the placebo range." },
      };
      $("#calib-text").innerHTML = `<b>${sLab[0].toUpperCase() + sLab.slice(1)}, ${statDefs.find((s) => s.key === stat).short}:</b> 2024 scores ${stat === "sigma" ? ev.toFixed(3) : ev.toFixed(1)}; the highest of ${pv.length} ordinary periods is ${stat === "sigma" ? pmax.toFixed(3) : pmax.toFixed(1)}. ${beats ? `<b>It beats all of them.</b>` : `<b>${above} of ${pv.length}</b> ordinary periods score as high.`} ${reading[stat][sample]}`;
    }
    onResize(() => { nodes = null; render(); });
  }

  function rolling() {
    const R = D.writing.rolling;
    let key = "full";
    const labels = { full: "All posts", no_em_dash_posts: "No em-dash posts", restricted: "Restricted" };
    seg($("#roll-tabs"), Object.entries(labels).map(([k, v]) => ({ key: k, label: v })), key, (k) => { key = k; render(); });
    function render() {
      const r = R[key];
      const rows = r.period_b;
      const f = frame($("#roll-chart"), 220, { t: 20, r: 16, b: 28, l: 36 });
      const ms = rows.map((q) => q.cutoff);
      const x = lin(-0.5, ms.length - 0.5, f.m.l, f.m.l + f.iw);
      const ratios = rows.map((q) => q.hc / r.reference_max);
      const allMax = Math.max(...Object.values(R).flatMap((s) => s.period_b.map((q) => q.hc / s.reference_max)));
      const ticks = niceTicks(0, allMax * 1.08, 4);
      const y = lin(0, ticks[ticks.length - 1], f.m.t + f.ih, f.m.t);
      yAxis(f, y, ticks, (v) => v + "×");
      el("line", { x1: f.m.l, x2: f.m.l + f.iw, y1: y(1), y2: y(1), stroke: C.text, "stroke-dasharray": "4 4", opacity: 0.6 }, f.svg);
      text(f.svg, f.m.l + 4, y(1) - 5, `largest of ${r.placebo.length} placebo pairs`, "tick");
      const ci = ms.indexOf("2024-11");
      if (ci >= 0) { el("line", { x1: x(ci - 0.5), x2: x(ci - 0.5), y1: f.m.t, y2: f.m.t + f.ih, class: "ann-line" }, f.svg); text(f.svg, x(ci - 0.5) + 4, f.m.t + 8, "Nov 2024", "ann-text"); }
      drawIn(el("path", { d: pathOf(ratios.map((v, i) => [x(i), y(v)])), fill: "none", stroke: C.dim, "stroke-width": 1.5 }, f.svg));
      ratios.forEach((v, i) => {
        const c = el("circle", { cx: x(i), cy: y(v), r: 4.5, fill: v > 1 ? C.violet : C.card, stroke: v > 1 ? C.card : C.dim, "stroke-width": 1.5 }, f.svg);
        c.addEventListener("mousemove", (e) => showTip(`<span class="tt-k">cutoff ${monthName(ms[i])}</span><br>HC<sup>+</sup> ${rows[i].hc} = <b>${v.toFixed(2)}×</b> the largest placebo`, e.clientX, e.clientY - 8));
        c.addEventListener("mouseleave", hideTip);
      });
      [0, Math.floor(ms.length / 2), ms.length - 1].forEach((i) => text(f.svg, x(i), f.H - 8, monthName(ms[i]), "tick", { "text-anchor": i === 0 ? "start" : i === ms.length - 1 ? "end" : "middle" }));
      $("#roll-text").innerHTML = `Each point compares 7 months before and after a cutoff month; above 1 means bigger than every ordinary period. ${labels[key]}: above at <b>${r.post_above.hc_plus} of ${r.n_post}</b> cutoffs from November 2024, against ${r.pre_above.hc_plus} of ${r.n_pre} before.`;
    }
    onResize(render, "#roll-chart");
  }

  function authors() {
    const S = D.writing.same_author;
    const ev = S.event;
    const rows = [
      { lab: "Jul 2023–Oct 2024 → Nov 2024–Sep 2026", n: S.n, m: S.change_pp, ci: S.ci, col: C.violet },
    ];
    Object.entries(ev).forEach(([k, v]) => {
      if (!k.startsWith("placebo")) return;
      const yrs = k.match(/(\d{4})-\d{2}\.\.(\d{4})-\d{2}_vs_\d{4}-\d{2}\.\.(\d{4})/);
      rows.push({ lab: `Placebo ${yrs[1]}–${yrs[2].slice(2)} → ${yrs[3]}`, n: v.n_paired_authors, m: v.mean_change_pp, ci: v.bootstrap_95_ci_pp, col: C.grey });
    });
    function render() {
      const f = frame($("#author-chart"), 200, { t: 14, r: 20, b: 30, l: 20 });
      const x = lin(-1, 2.5, f.m.l, f.m.l + f.iw);
      [-1, 0, 1, 2].forEach((t) => { el("line", { x1: x(t), x2: x(t), y1: f.m.t, y2: f.m.t + f.ih, stroke: t === 0 ? "rgba(255,255,255,.4)" : "rgba(255,255,255,.06)" }, f.svg); text(f.svg, x(t), f.H - 12, (t > 0 ? "+" : "") + t + " pp", "tick", { "text-anchor": "middle" }); });
      const rh = f.ih / rows.length;
      rows.forEach((r, i) => {
        const yy = f.m.t + i * rh + rh * 0.62;
        text(f.svg, f.m.l, yy - 14, `${r.lab} · ${fmtInt(r.n)} authors`, "dim-text");
        el("line", { x1: x(r.ci[0]), x2: x(r.ci[1]), y1: yy, y2: yy, stroke: r.col, "stroke-width": 2.5, "stroke-linecap": "round" }, f.svg);
        el("circle", { cx: x(r.m), cy: yy, r: 6, fill: r.col, stroke: C.card, "stroke-width": 2 }, f.svg);
        text(f.svg, x(r.ci[1]) + 8, yy + 4, `${r.m > 0 ? "+" : ""}${r.m.toFixed(2)}`, "val-text");
      });
    }
    $("#author-text").innerHTML = `Among ${fmtInt(S.n)} people who posted both before and after November 2024, the share of their own posts with an em dash rose <b>${S.change_pp} points</b> (95% CI ${S.ci[0]}–${S.ci[1]}). Two fake splits before ChatGPT show no change. <b>So it is not just new people arriving.</b>`;
    onResize(render, "#author-chart");
  }

  function excessWords() {
    const X = D.writing.excess;
    const rain = $("#word-rain");
    X.words.forEach((w, i) => {
      const s = document.createElement("span");
      s.textContent = w;
      s.style.fontSize = (2.1 - i * 0.05).toFixed(2) + "rem";
      s.style.setProperty("--o", (1 - i * 0.025).toFixed(2));
      s.style.transitionDelay = i * 60 + "ms";
      s.style.fontStyle = i % 3 === 1 ? "italic" : "normal";
      s.style.color = i % 4 === 0 ? C.violet : C.text;
      rain.appendChild(s);
    });
    new IntersectionObserver(([e]) => { if (e.isIntersecting) rain.classList.add("on"); }, { threshold: 0.3 }).observe(rain);
    $("#excess-text").innerHTML = `We picked ${X.n_words} words that rose in em-dash posts using half of the authors, then checked the other half. Among their posts <b>without</b> an em dash, the share using these words still rose <b>${X.share.gap_pp} points</b> (95% CI ${X.share.bootstrap_95_ci_pp[0]}–${X.share.bootstrap_95_ci_pp[1]}). <b>Counting both, at least about 5–6% of later posts show this style.</b> No single post is labelled.`;
  }

  // ------------------------------------------------------------------ page chrome: info pop-ups, act rail, dividers
  function chrome() {
    const pop = $("#popover");
    let openBtn = null;
    const close = () => { pop.hidden = true; if (openBtn) openBtn.setAttribute("aria-expanded", "false"); openBtn = null; };
    document.querySelectorAll(".info").forEach((b) => {
      b.setAttribute("aria-expanded", "false");
      b.addEventListener("click", (e) => {
        e.stopPropagation();
        if (openBtn === b) { close(); return; }
        close();
        openBtn = b;
        b.setAttribute("aria-expanded", "true");
        pop.innerHTML = `<b>How to read this</b>${b.dataset.info}`;
        pop.hidden = false;
        const r = b.getBoundingClientRect();
        const w = pop.offsetWidth;
        pop.style.left = Math.max(12, Math.min(window.innerWidth - w - 12, r.right - w)) + window.scrollX + "px";
        pop.style.top = r.bottom + 10 + window.scrollY + "px";
      });
    });
    document.addEventListener("click", (e) => { if (!pop.contains(e.target)) close(); });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
    window.addEventListener("resize", close);

    // act dividers fade in; rail highlights the current act
    const rail = $("#act-rail"), links = [...rail.querySelectorAll("a")];
    const dividers = [...document.querySelectorAll(".act-divider")];
    const acts = dividers.filter((d) => !d.classList.contains("turn-divider"));
    const ioIn = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) e.target.classList.add("in"); }), { threshold: 0.35 });
    dividers.forEach((d) => ioIn.observe(d));
    function onScroll() {
      const first = acts[0].getBoundingClientRect().top;
      const end = $("#conclusion").getBoundingClientRect().top;
      rail.classList.toggle("show", first < window.innerHeight * 0.5 && end > window.innerHeight * 0.4);
      let cur = -1;
      acts.forEach((d, i) => { if (d.getBoundingClientRect().top < window.innerHeight * 0.5) cur = i; });
      links.forEach((a, i) => a.classList.toggle("on", i === cur));
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    new ResizeObserver(onScroll).observe(document.body);
    onScroll();
  }

  // ------------------------------------------------------------------ your turn: word search
  function wordSearch() {
    const input = $("#word-input"), form = $("#word-form"), suggest = $("#word-suggest");
    const picked = $("#word-picked"), chartBox = $("#word-chart"), readout = $("#word-readout");
    const SLOT = [C.t[0], C.t[1], C.t[2]];
    const START = ["teeth", "genuinely"];
    const TRY = { "#try-classic": ["teeth", "falling", "snake", "ghost", "flying", "crush", "exs", "wedding"],
      "#try-rising": ["tiktok", "liminal", "overthinking", "trauma", "genuinely", "uncanny", "therapy"],
      "#try-fading": ["facebook", "awesome", "television", "awoke", "edit", "school"] };
    let W = null, index = null, rank = null, words = [], loading = false;
    const queue = [];

    function load() {
      if (W || loading) return;
      loading = true;
      suggest.textContent = "Loading 7,909 words…";
      const s = document.createElement("script");
      s.src = "words.js?v=22";
      s.onload = () => { W = window.DREAM_WORDS; init(); };
      s.onerror = () => { suggest.textContent = "Could not load the word list."; };
      document.body.appendChild(s);
    }
    function init() {
      index = new Map(W.words.map((w, i) => [w, i]));
      const total = W.per_100k.map((row) => row.reduce((s, v, k) => s + v * W.n_posts[k], 0));
      const order = total.map((_, i) => i).sort((a, b) => total[b] - total[a]);
      rank = new Int32Array(W.words.length);
      order.forEach((i, r) => { rank[i] = r + 1; });
      suggest.textContent = "";
      Object.entries(TRY).forEach(([sel, list]) => {
        const box = $(sel); box.innerHTML = "";
        list.filter((w) => index.has(w)).forEach((w) => {
          const b = document.createElement("button"); b.type = "button"; b.textContent = w;
          b.addEventListener("click", () => add(w)); box.appendChild(b);
        });
      });
      (queue.length ? queue : START).forEach((w) => add(w, true));
      queue.length = 0;
      render();
    }
    const series = (w) => W.per_100k[index.get(w)].map((v) => v / 1e5);
    const oneIn = (v) => v > 0 ? Math.max(1, Math.round(1 / v)).toLocaleString("en-US") : "—";
    const pctW = (v) => (v * 100 < 0.1 ? (v * 100).toFixed(2) : (v * 100).toFixed(1)) + "%";

    function clean(raw) { return raw.toLowerCase().replace(/[’']/g, "").replace(/[^a-z]/g, ""); }
    function resolve(q) {
      if (index.has(q)) return q;
      for (const alt of [q.replace(/s$/, ""), q.replace(/es$/, ""), q + "s"]) if (alt.length >= 3 && index.has(alt)) return alt;
      return null;
    }
    function matches(q) {
      if (q.length < 2) return [];
      const out = [];
      for (const w of W.words) if (w.startsWith(q)) out.push(w);
      return out.sort((a, b) => rank[index.get(a)] - rank[index.get(b)]).slice(0, 6);
    }
    function add(raw, silent) {
      if (!W) { queue.push(raw); load(); return; }
      const q = clean(raw), w = resolve(q);
      if (!w) {
        const near = matches(q.slice(0, Math.max(2, q.length - 1)));
        suggest.innerHTML = "";
        const msg = document.createElement("span");
        msg.textContent = q.length < 3 ? "Words need at least three letters." :
          `“${q}” is not in our word list (it may be too rare, or a very common word like “the”).` + (near.length ? " Did you mean:" : "");
        suggest.appendChild(msg);
        near.forEach((m) => suggest.appendChild(chip(m)));
        return;
      }
      if (!words.find((o) => o.w === w)) {
        if (words.length === 3) words.shift();
        const used = new Set(words.map((o) => o.col));
        words.push({ w, col: SLOT.find((c) => !used.has(c)) });
      }
      input.value = ""; suggest.innerHTML = "";
      if (!silent) render();
    }
    function chip(w) {
      const b = document.createElement("button"); b.type = "button"; b.textContent = w;
      b.addEventListener("click", () => add(w)); return b;
    }
    function pills() {
      picked.innerHTML = "";
      words.forEach((o) => {
        const p = document.createElement("span"); p.className = "word-pill";
        p.innerHTML = `<i style="background:${o.col};color:${o.col}"></i>`;
        p.appendChild(document.createTextNode(o.w));
        const x = document.createElement("button"); x.type = "button"; x.textContent = "×";
        x.setAttribute("aria-label", `Remove ${o.w}`);
        x.addEventListener("click", () => { words = words.filter((z) => z !== o); render(); });
        p.appendChild(x); picked.appendChild(p);
      });
    }
    // smooth curve through points (Catmull-Rom as cubic Béziers)
    function smooth(pts) {
      let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`;
      for (let i = 0; i < pts.length - 1; i++) {
        const p0 = pts[i - 1] || pts[i], p1 = pts[i], p2 = pts[i + 1], p3 = pts[i + 2] || p2;
        const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
        const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
        d += `C${c1[0].toFixed(1)},${c1[1].toFixed(1)} ${c2[0].toFixed(1)},${c2[1].toFixed(1)} ${p2[0].toFixed(1)},${p2[1].toFixed(1)}`;
      }
      return d;
    }
    function chart() {
      const narrow = chartBox.clientWidth < 560;
      const f = frame(chartBox, narrow ? 280 : 340, { t: 24, r: narrow ? 14 : 26, b: 34, l: 52 });
      const yrs = W.years, n = yrs.length;
      const x = lin(0, n - 1, f.m.l + 8, f.m.l + f.iw - 8);
      const all = words.flatMap((o) => series(o.w));
      const hi = Math.max(0.002, ...all) * 1.18;
      const ticks = niceTicks(0, hi, 4).filter((v) => v <= hi * 1.001);
      const yMax = Math.max(hi, ticks[ticks.length - 1]);
      const y = lin(0, yMax, f.m.t + f.ih, f.m.t);
      const defs = el("defs", {}, f.svg);
      // the archive changes in July 2023; 2026 is a partial year
      const xa = x(yrs.indexOf("2023") + 0.5);
      el("rect", { x: xa, y: f.m.t, width: f.m.l + f.iw - xa, height: f.ih, fill: "rgba(255,255,255,.035)" }, f.svg);
      text(f.svg, f.m.l + f.iw, f.m.t - 8, narrow ? "archive change, mid-2023" : "archive keeps more posts from mid-2023", "ann-text", { "text-anchor": "end" });
      yAxis(f, y, ticks, (v) => (v * 100).toFixed(v * 100 < 1 && ticks[1] * 100 < 0.5 ? 2 : 1).replace(/\.0+$/, "") + "%");
      const g = el("g", { class: "axis" }, f.svg);
      yrs.forEach((yr, k) => {
        if (narrow && k % 2) return;
        text(g, x(k), f.m.t + f.ih + 20, yr + (yr === "2026" ? "*" : ""), "tick", { "text-anchor": "middle" });
      });
      words.forEach((o, j) => {
        const v = series(o.w), pts = v.map((val, k) => [x(k), y(val)]);
        const gid = `wg${j}`;
        const lg = el("linearGradient", { id: gid, x1: 0, x2: 0, y1: 0, y2: 1 }, defs);
        el("stop", { offset: "0%", "stop-color": o.col, "stop-opacity": 0.28 }, lg);
        el("stop", { offset: "100%", "stop-color": o.col, "stop-opacity": 0 }, lg);
        const line = smooth(pts);
        el("path", { d: `${line}L${pts[n - 1][0]},${f.m.t + f.ih}L${pts[0][0]},${f.m.t + f.ih}Z`, fill: `url(#${gid})`, class: "word-area" }, f.svg);
        drawIn(el("path", { d: line, fill: "none", stroke: o.col, "stroke-width": 2.2, "stroke-linecap": "round" }, f.svg));
        pts.forEach((p, k) => {
          const last = k === n - 1;
          el("circle", { cx: p[0], cy: p[1], r: 3.6, fill: last ? C.card : o.col, stroke: last ? o.col : C.card, "stroke-width": last ? 1.6 : 1.4, class: "word-dot",
            style: reduced ? "" : `animation:rise .5s ${0.25 + k * 0.05}s ease-out both` }, f.svg);
        });
        const lp = pts[n - 1];
        text(f.svg, Math.min(lp[0], f.W - 4), lp[1] - 10, o.w, "word-end", { "text-anchor": "end", fill: o.col, style: "font:italic 400 15px var(--font-serif)" });
      });
      // hover: one year at a time
      const hg = el("g", { style: "pointer-events:none" }, f.svg);
      const hl = el("line", { class: "hover-line", y1: f.m.t, y2: f.m.t + f.ih, opacity: 0 }, hg);
      const hit = el("rect", { x: f.m.l, y: f.m.t, width: f.iw, height: f.ih, fill: "transparent" }, f.svg);
      const move = (clientX) => {
        const r = f.svg.getBoundingClientRect();
        const k = Math.max(0, Math.min(n - 1, Math.round(x.inv(((clientX - r.left) / r.width) * f.W))));
        hl.setAttribute("x1", x(k)); hl.setAttribute("x2", x(k)); hl.setAttribute("opacity", 1);
        const rows = words.map((o) => {
          const v = series(o.w)[k];
          return `<br><span style="color:${o.col}">●</span> ${o.w} <b>${pctW(v)}</b> · 1 in ${oneIn(v)}`;
        }).join("");
        showTip(`<span class="tt-k">${yrs[k]}${yrs[k] === "2026" ? " (Jan–Sep)" : ""} · ${W.n_posts[k].toLocaleString("en-US")} posts</span>${rows}`, clientX, r.top + 20);
      };
      hit.addEventListener("mousemove", (e) => move(e.clientX));
      hit.addEventListener("touchstart", (e) => move(e.touches[0].clientX), { passive: true });
      hit.addEventListener("mouseleave", () => { hl.setAttribute("opacity", 0); hideTip(); });
      text(f.svg, f.m.l + f.iw, f.H - 2, "* Jan–Sep only", "tick", { "text-anchor": "end" });
    }
    function say() {
      const o = words[words.length - 1];
      if (!o) { readout.innerHTML = "Pick a word to start."; return; }
      const v = series(o.w), yrs = W.years;
      const i25 = yrs.indexOf("2025"), early = (v[0] + v[1] + v[2] + v[3]) / 4, late = v[i25];
      const r = (late + 1e-4) / (early + 1e-4);
      const trend = r >= 1.5 ? "rising" : r <= 1 / 1.5 ? "fading" : "roughly steady";
      readout.innerHTML = `<em>${o.w}</em> shows up in about <b>1 in ${oneIn(late)}</b> dream reports in 2025.` +
        `<small>${pctW(early)} on average in 2016–2019, ${pctW(late)} in 2025: ${trend}. Number ${rank[index.get(o.w)].toLocaleString("en-US")} of 7,909 words by how many posts use it.</small>`;
    }
    function render() { pills(); say(); chart(); }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      if (!input.value.trim()) return;
      if (!W) { queue.push(input.value); load(); input.value = ""; return; }
      const q = clean(input.value), w = resolve(q);
      if (!w) { const m = matches(q); if (m.length === 1) return add(m[0]); }
      add(input.value);
    });
    input.addEventListener("focus", load);
    input.addEventListener("input", () => {
      if (!W) return;
      const q = clean(input.value);
      suggest.innerHTML = "";
      matches(q).forEach((m) => suggest.appendChild(chip(m)));
    });
    document.querySelectorAll('a[href="#search"]').forEach((a) => a.addEventListener("click", load));
    new IntersectionObserver(([e], io) => { if (e.isIntersecting) { io.disconnect(); load(); } }, { rootMargin: "900px 0px" }).observe($("#search"));
    renderers.push(() => { if (W) chart(); });
  }

  // ------------------------------------------------------------------ glossary: hover a dotted term
  function glossary() {
    const G = [
      [/\bplacebos?\b/i, "A fake “event”: the same test run on two ordinary periods where nothing special happened, with the same number of posts. A real event should beat all of them."],
      [/\bHigher Criticism\b|\bHC[⁺+]/, "Higher Criticism: one score for the whole vocabulary that adds up many small word changes. Big when lots of words move a little at once (a dense change)."],
      [/\bempirical[- ]null\b/i, "A version of the test that first re-centres on how most words behave. It absorbs changes that hit almost every word, so it only flags words that stand out from the crowd."],
      [/σ̂/, "The spread of all word scores. About 1 in an ordinary period; above 1 means many words shifted a little at the same time."],
      [/\bdense\b/i, "A dense change: many words each move a little. Hard to see word by word, easy to see added up."],
      [/\bsparse\b/i, "A sparse change: a few words move a lot, like “quarantine” in 2020."],
      [/\bz-statistic\b/i, "How unusual one word’s change is, in standard units. Around ±2 is common by chance; 10 is extreme."],
      [/\beigengap\b|\beigenvalues?\b/i, "Numbers that summarise how a network splits into groups. A big drop after the k-th one suggests k groups."],
      [/\bMixed-SCORE\b/, "A method that gives each post a share in every type (say 70% nightmare, 30% everyday) instead of forcing one label."],
      [/\bTopic-SCORE\b/, "A method that finds the topics inside a set of documents from which words appear together."],
      [/(?<!-)\bSCORE\b/, "A network method that finds groups by looking at the network’s main directions, while correcting for very connected nodes."],
      [/\bembeddings?\b/i, "A list of numbers a language model makes for each post, so that posts with similar meaning get similar numbers."],
      [/\bModernBERT\b/, "The language model we used to turn each dream into numbers (an embedding)."],
      [/\bnearest-neighbour\b/i, "Each post is linked to the posts most similar to it, which turns 161,702 dreams into a network."],
      [/\breproducibility\b|\breproducible\b/i, "Refit on two random halves of the data and check how often the halves give the same groups."],
      [/\b95% CI\b/, "95% confidence interval: the range the true value plausibly lies in. If it does not include 0, the change is unlikely to be chance."],
      [/\bbootstrap\b/i, "Resampling the data many times to see how much a number would wobble."],
      [/\bPeriod A\b/, "January 2016 to June 2023, before the archive changed how it saves posts. Used for questions about dream content."],
      [/\bPeriod B\b/, "July 2023 to September 2026, after the archive started keeping deleted posts. Used for questions about writing."],
      [/\blength-adjusted\b/i, "Compared within posts of similar length, since long posts use more of every word."],
      [/\barchive\b/i, "A public copy of Reddit that saved r/Dreams posts over ten years; we downloaded our posts from it. From July 2023 it also keeps posts that were later deleted."],
      [/\bsubreddit\b/i, "A forum on Reddit about one topic, named like r/Dreams."],
      [/\bem dash\b/i, "The long dash (—). Rare in casual typing, and widely reported as over-used by AI chat assistants."],
    ];
    const SKIP = "svg,button,input,textarea,label,h1,h2,h3,nav,footer,code,.term,.tooltip,.popover,.word-picked,.word-suggest,.word-tries,.chips,.seg,.act-rail,.story-legend,.k-readout";
    const roots = ["main", ".hero-copy"].map((s) => $(s)).filter(Boolean);
    let busy = false;
    function wrapIn(el) {
      const used = new Set([...el.querySelectorAll(".term")].map((t) => +t.dataset.g));
      if (el.closest(".term")) return;
      const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, {
        acceptNode: (n) => (n.nodeValue.trim() && !n.parentElement.closest(SKIP) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT),
      });
      const nodes = [];
      while (walker.nextNode()) nodes.push(walker.currentNode);
      nodes.forEach((node) => {
        for (let gi = 0; gi < G.length; gi++) {
          if (used.has(gi)) continue;
          const m = G[gi][0].exec(node.nodeValue);
          if (!m) continue;
          used.add(gi);
          const after = node.splitText(m.index);
          after.splitText(m[0].length);
          const span = document.createElement("span");
          span.className = "term"; span.tabIndex = 0; span.dataset.g = gi;
          span.textContent = after.nodeValue;
          after.replaceWith(span);
          return; // one term per text node keeps it light; the rest of the node is a new text node
        }
      });
    }
    // one underline per term per paragraph-like block
    function run() {
      if (busy) return;
      busy = true;
      roots.forEach((r) => r.querySelectorAll("p,li,summary,.card-text,.card-note,.sub-row .sw,.type-note,details p").forEach(wrapIn));
      busy = false;
    }
    let t = null;
    const mo = new MutationObserver(() => { if (!busy) { clearTimeout(t); t = setTimeout(run, 60); } });
    roots.forEach((r) => mo.observe(r, { childList: true, subtree: true, characterData: true }));
    run();
    const show = (span) => {
      const r = span.getBoundingClientRect();
      showTip(`<span class="tt-def">${G[span.dataset.g][1]}</span>`, r.left + r.width / 2, r.top);
    };
    document.addEventListener("mouseover", (e) => { const s = e.target.closest && e.target.closest(".term"); if (s) show(s); });
    document.addEventListener("mouseout", (e) => { if (e.target.closest && e.target.closest(".term")) hideTip(); });
    document.addEventListener("focusin", (e) => { if (e.target.classList && e.target.classList.contains("term")) show(e.target); });
    document.addEventListener("focusout", (e) => { if (e.target.classList && e.target.classList.contains("term")) hideTip(); });
    document.addEventListener("click", (e) => { const s = e.target.closest && e.target.closest(".term"); if (s) show(s); }, true);
    window.addEventListener("scroll", hideTip, { passive: true });
  }

  // ------------------------------------------------------------------ boot
  const run = (fn) => { try { fn(); } catch (e) { console.error(fn.name, e); } };

  // under the title: guess which changed, then see the em dash line
  function heroGuess() {
    const box = $("#guess");
    if (!box) return;
    box.classList.add("ask");
    const btns = [...box.querySelectorAll(".guess-btns button")];
    btns.forEach((b) => b.addEventListener("click", () => {
      const right = b.dataset.a === "writing";
      btns.forEach((o) => { o.disabled = true; o.classList.toggle("picked", o === b); o.classList.toggle("right", o.dataset.a === "writing"); });
      box.querySelector(".guess-verdict").textContent = right ? "You're right. " : "Not quite. ";
      box.classList.remove("ask");
      box.classList.add("told");
      drawSpark();
    }));
    function drawSpark() {
      const host = $("#guess-spark");
      const f = frame(host, 96, { t: 14, r: 64, b: 20, l: 4 });
      const v = movingAvg(D.monthly.markers.em_dash, 1);
      const x = lin(0, months.length - 1, f.m.l, f.m.l + f.iw);
      const top = Math.max(...v.filter((z) => z !== null));
      const y = lin(0, top, f.m.t + f.ih, f.m.t);
      const g = el("g", { class: "axis" }, f.svg);
      [2016, 2020, 2024].forEach((yr) => {
        const i = mIndex(yr + "-01");
        if (i >= 0) text(g, x(i), f.H - 4, String(yr), "tick", { "text-anchor": yr === 2016 ? "start" : "middle" });
      });
      const c = mIndex("2022-11");
      if (c >= 0) {
        el("line", { x1: x(c), x2: x(c), y1: f.m.t, y2: f.m.t + f.ih, stroke: C.faint, "stroke-dasharray": "2 3" }, f.svg);
        text(f.svg, x(c) - 6, f.m.t + 8, "ChatGPT", "tick", { "text-anchor": "end" });
      }
      drawIn(el("path", { d: linePath(v, x, y), fill: "none", stroke: C.violet, "stroke-width": 2 }, f.svg));
      let k = v.length - 1;
      while (k > 0 && v[k] === null) k--;
      el("circle", { cx: x(k), cy: y(v[k]), r: 4, fill: C.violet }, f.svg);
      text(f.svg, x(k) + 8, y(v[k]) + 4, pct(v[k]) + " use —", "tick strong");
    }
    window.addEventListener("resize", () => { if (box.classList.contains("told")) drawSpark(); });
  }

  [chrome, heroSky, heroGuess, story, archive, nightmare, sampleSize, constellation, kDial, kVote, pandemicLine, game, powerGrid, ventBars, markers, calibration, rolling, authors, excessWords, wordSearch, glossary].forEach(run);
})();
