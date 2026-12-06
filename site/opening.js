/* Opening screens (Sumin): "What are people dreaming about now?", the contents menu and the
   birthday recall. Data: window.DREAM_EXTRAS from extras.js (src/site_now_birthday.py in the
   analysis repository; aggregates and word lists only, no post text). */
(() => {
  const X = window.DREAM_EXTRAS;
  if (!X) return;
  const $ = (s, r = document) => r.querySelector(s);
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const DAYS_IN = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  const fmtInt = (v) => Math.round(v).toLocaleString("en-US");
  const pct = (v) => (v >= 1 ? v.toFixed(1) : v.toFixed(2)).replace(/\.?0+$/, "") + "%";
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  /* ---------- a quiet starfield ---------- */
  function starfield(canvas, count) {
    const ctx = canvas.getContext("2d");
    let w = 0, h = 0, stars = [], visible = true, raf = 0;
    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      w = canvas.clientWidth; h = canvas.clientHeight;
      canvas.width = w * dpr; canvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      stars = Array.from({ length: count }, () => ({ x: Math.random() * w, y: Math.random() * h, r: Math.random() * 1.2 + 0.2, p: Math.random() * 6.28, s: 0.4 + Math.random() * 1.2 }));
    };
    const draw = (t) => {
      ctx.clearRect(0, 0, w, h);
      for (const s of stars) {
        ctx.globalAlpha = reduce ? 0.5 : 0.25 + 0.55 * (0.5 + 0.5 * Math.sin(s.p + (t / 1000) * s.s));
        ctx.fillStyle = "#f2f0ea";
        ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, 6.283); ctx.fill();
      }
      ctx.globalAlpha = 1;
      if (!reduce && visible) raf = requestAnimationFrame(draw);
    };
    resize(); draw(0);
    window.addEventListener("resize", () => { resize(); if (reduce) draw(0); });
    new IntersectionObserver(([e]) => {
      visible = e.isIntersecting;
      cancelAnimationFrame(raf);
      if (visible && !reduce) raf = requestAnimationFrame(draw);
    }).observe(canvas);
  }

  /* ---------- screen 1: dreaming now ---------- */
  const N = X.now.three_months;
  const cloud = $("#now-words"), hint = $("#now-hint");
  const defaultHint = "Words rising in dream reports this summer, compared with last summer. Tap one.";
  const size = (z) => Math.max(1.15, Math.min(3.3, 1.15 + (z - 2.5) * 0.72));
  let picked = null;

  function addWord(w, isStyle, delay) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "now-word" + (isStyle ? " style" : "");
    b.textContent = w.word;
    b.style.fontSize = size(w.z) + "rem";
    b.style.setProperty("--dy", (Math.random() * 18 - 9).toFixed(0) + "px");
    // after fading in, each word drifts on its own slow loop (different speed, phase and sway)
    b.style.setProperty("--dur", (7 + Math.random() * 5).toFixed(1) + "s");
    b.style.setProperty("--delay", (-Math.random() * 10).toFixed(1) + "s");
    b.style.setProperty("--sx", (Math.random() * 8 - 4).toFixed(1) + "px");
    b.style.setProperty("--sy", (3 + Math.random() * 4).toFixed(1) + "px");
    b.style.setProperty("--o", Math.min(1, 0.62 + (w.z - 2.5) * 0.14).toFixed(2));
    b.addEventListener("click", () => {
      if (picked) picked.classList.remove("picked");
      picked = b; b.classList.add("picked");
      const base = `<b>${esc(w.word)}</b> is in ${pct(w.pct_now)} of dream posts this summer, up from ${pct(w.pct_year_before)} a year ago.`;
      hint.innerHTML = isStyle ? base + " It rose with AI-style writing, not with new dreams (Act IV)." : base;
    });
    cloud.appendChild(b);
    setTimeout(() => b.classList.add("on"), reduce ? 0 : delay);
    return b;
  }

  if (cloud) {
    const words = N.rising.filter((w) => !w.sensitive).slice(0, 14);
    // biggest words first, then the rest, interleaved so the cloud fills from the middle out
    const order = words.map((w, i) => ({ w, i })).sort((a, b) => b.w.z - a.w.z);
    const slots = [];
    order.forEach((o, k) => (k % 2 ? slots.push(o) : slots.unshift(o)));
    slots.forEach((o) => addWord(o.w, false, 500 + order.indexOf(o) * 170));
    hint.textContent = defaultHint;

    const styleBtn = $("#now-style");
    let styleEls = [];
    styleBtn.addEventListener("click", () => {
      if (styleEls.length) {
        styleEls.forEach((e) => e.remove()); styleEls = [];
        styleBtn.textContent = "…and how they write them";
        hint.textContent = defaultHint;
        return;
      }
      styleEls = N.rising_style.slice(0, 6).map((w, k) => addWord(w, true, 60 + k * 140));
      styleBtn.textContent = "Hide writing words";
      hint.innerHTML = "<b>In violet:</b> words that rose because the <em>writing</em> changed, not the dreams.";
    });
    starfield($("#now-sky"), 140);
  }

  /* ---------- contents menu ---------- */
  const menu = $("#contents"), openBtn = $("#contents-open"), closeBtn = $("#contents-close");
  function openMenu() {
    menu.hidden = false;
    requestAnimationFrame(() => menu.classList.add("open"));
    openBtn.setAttribute("aria-expanded", "true");
    menu.querySelector("a").focus();
  }
  function closeMenu(focusBack = true) {
    menu.classList.remove("open");
    openBtn.setAttribute("aria-expanded", "false");
    setTimeout(() => (menu.hidden = true), reduce ? 0 : 250);
    if (focusBack) openBtn.focus();
  }
  if (menu) {
    openBtn.addEventListener("click", openMenu);
    closeBtn.addEventListener("click", () => closeMenu());
    menu.addEventListener("click", (e) => { if (e.target === menu) closeMenu(); });
    menu.querySelectorAll("a").forEach((a) => a.addEventListener("click", () => closeMenu(false)));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !menu.hidden) closeMenu(); });
  }

  /* ---------- screen 2: your birthday ---------- */
  const B = X.birthday;
  const mSel = $("#bday-month"), dSel = $("#bday-day");
  if (!mSel) return;
  MONTHS.forEach((m, i) => mSel.add(new Option(m, i)));
  const fillDays = () => {
    const keep = +dSel.value || 1;
    dSel.innerHTML = "";
    for (let d = 1; d <= DAYS_IN[+mSel.value]; d++) dSel.add(new Option(d, d));
    dSel.value = Math.min(keep, DAYS_IN[+mSel.value]);
  };
  const today = new Date();
  mSel.value = today.getMonth(); fillDays(); dSel.value = today.getDate();
  mSel.addEventListener("change", fillDays);

  const recall = $("#recall"), rCanvas = $("#recall-canvas"), rYear = $("#recall-year"), rLabel = $("#recall-label");
  const result = $("#bday-result");

  function ritual(words, total, label, done) {
    if (reduce) { done(); return; }
    recall.hidden = false;
    requestAnimationFrame(() => recall.classList.add("on"));
    const ctx = rCanvas.getContext("2d");
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = rCanvas.clientWidth, h = rCanvas.clientHeight;
    rCanvas.width = w * dpr; rCanvas.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const R = Math.hypot(w, h) / 2;
    const pool = words.length ? words : B.words.slice(0, 40);
    const parts = Array.from({ length: 70 }, (_, k) => {
      const a = Math.random() * 6.283, r0 = R * (0.55 + Math.random() * 0.5);
      return { text: k < 34 ? pool[k % pool.length] : null, a, r0, spin: (Math.random() - 0.5) * 1.4, size: 11 + Math.random() * 16, lag: Math.random() * 0.35 };
    });
    const T = 1600, t0 = performance.now();
    rLabel.textContent = label;
    const years = B.years;
    const tick = (now) => {
      const t = Math.min(1, (now - t0) / T);
      rYear.textContent = years[Math.min(years.length - 1, Math.floor(t * years.length))];
      ctx.clearRect(0, 0, w, h);
      for (const p of parts) {
        const u = Math.max(0, Math.min(1, (t - p.lag) / (1 - p.lag)));
        const e = 1 - Math.pow(1 - u, 3);
        const r = p.r0 * (1 - e), a = p.a + p.spin * e;
        const x = w / 2 + Math.cos(a) * r, y = h / 2 + Math.sin(a) * r * 0.62;
        const alpha = Math.sin(Math.PI * u) * 0.9;
        ctx.globalAlpha = alpha;
        if (p.text) {
          ctx.font = `italic ${p.size}px Newsreader, Georgia, serif`;
          ctx.fillStyle = u > 0.6 ? "#dce84d" : "#9887ef";
          ctx.textAlign = "center";
          ctx.fillText(p.text, x, y);
        } else {
          ctx.fillStyle = "#f2f0ea";
          ctx.beginPath(); ctx.arc(x, y, 1.4, 0, 6.283); ctx.fill();
        }
      }
      ctx.globalAlpha = 1;
      if (t < 1) requestAnimationFrame(tick);
      else {
        recall.classList.remove("on");
        setTimeout(() => { recall.hidden = true; }, 300);
        done();
      }
    };
    requestAnimationFrame(tick);
  }

  const STRONG = 4.5;
  const dateKey = (mi, d) => String(mi + 1).padStart(2, "0") + "-" + String(d).padStart(2, "0");
  const list = (ws) => ws.length === 1 ? `<em>${esc(ws[0])}</em>` : ws.slice(0, -1).map((w) => `<em>${esc(w)}</em>`).join(", ") + ` and <em>${esc(ws[ws.length - 1])}</em>`;

  // Words on a spiral around the date, biggest first, each placed where it overlaps nothing.
  function constellation(box, entry, label, hintEl) {
    box.innerHTML = "";
    const W = box.clientWidth, H = box.clientHeight;
    const scale = Math.max(0.68, Math.min(1, W / 980));
    const moon = document.createElement("div");
    moon.className = "c-moon";
    moon.innerHTML = `<span>${esc(label)}</span>`;
    box.appendChild(moon);
    const mr = moon.offsetWidth / 2 + 10;
    const placed = [{ x: W / 2 - mr, y: H / 2 - mr, w: 2 * mr, h: 2 * mr }];
    const hits = (r) => placed.some((p) => r.x < p.x + p.w && r.x + r.w > p.x && r.y < p.y + p.h && r.y + r.h > p.y);
    const zMax = Math.max(...entry.words.map((w) => w[1]));
    const els = [];
    entry.words.forEach(([wi, z, yrs], k) => {
      const el = document.createElement("button");
      el.type = "button";
      el.className = "c-word" + (z >= STRONG ? " strong" : z < 3.2 ? " faint" : "");
      el.textContent = B.words[wi];
      const fs = (z >= STRONG ? 1.9 + Math.min(1.6, (z - STRONG) / 6) : 0.95 + (z - 2.5) * 0.42) * scale;
      el.style.fontSize = fs.toFixed(2) + "rem";
      el.style.animationDelay = (-Math.random() * 6).toFixed(1) + "s";
      box.appendChild(el);
      const w = el.offsetWidth + 8, h = el.offsetHeight + 2;
      let ok = null;
      for (let t = 0; t < 900 && !ok; t++) {
        const a = t * 0.37 + k * 2.4, r = 6 + t * 1.15;
        const x = W / 2 + Math.cos(a) * r * (W / H) * 0.9 - w / 2, y = H / 2 + Math.sin(a) * r - h / 2;
        const rect = { x, y, w, h };
        if (x < 4 || y < 4 || x + w > W - 4 || y + h > H - 4) continue;
        if (!hits(rect)) ok = rect;
      }
      if (!ok) { el.remove(); return; }
      placed.push(ok);
      el.style.left = ok.x + 4 + "px"; el.style.top = ok.y + "px";
      const years = entry.years_covered;
      el.addEventListener("click", () => {
        box.querySelectorAll(".c-word.picked").forEach((e) => e.classList.remove("picked"));
        el.classList.add("picked");
        const strength = z >= STRONG ? "far more common" : z >= 3.5 ? "clearly more common" : "a little more common";
        hintEl.innerHTML = `<b>${esc(B.words[wi])}</b> is ${strength} in dreams around ${esc(label)} than the rest of the year, and shows up in ${yrs} of ${years} years.`;
      });
      els.push([el, z]);
    });
    els.sort((p, q) => q[1] - p[1]).forEach(([el], k) => setTimeout(() => el.classList.add("on"), reduce ? 0 : 120 + k * 70));
    setTimeout(() => moon.classList.add("on"), reduce ? 0 : 40);
  }

  function render(mi, d, quiet) {
    const i = B.days.indexOf(dateKey(mi, d));
    const e = B.dates[i];
    const label = `${MONTHS[mi]} ${d}`;
    const short = `${MONTHS[mi].slice(0, 3)} ${d}`;
    const words = e.words.map(([w, z]) => ({ w: B.words[w], z }));
    const strong = words.filter((x) => x.z >= STRONG).slice(0, 3).map((x) => x.w);
    const head = strong.length
      ? `Around ${label}, people dream of ${list(strong)}.`
      : `Around ${label}, dreams drift toward ${list(words.slice(0, 3).map((x) => x.w))}.`;
    const nm = e.nightmare_pct, all = B.nightmare_pct_all;
    const mood = nm - all >= 2 ? `a little darker than usual: ${nm.toFixed(0)}% are nightmares (usually ${all.toFixed(0)}%)`
      : all - nm >= 2 ? `a little calmer than usual: ${nm.toFixed(0)}% are nightmares (usually ${all.toFixed(0)}%)`
      : `${nm.toFixed(0)}% are nightmares, about as usual`;
    result.innerHTML = `
      <p class="bday-headline">${head}</p>
      <p class="bday-kicker">${fmtInt(e.posts)} dreams posted within three days of ${esc(label)}, 2016–2026 · ${mood}.</p>
      <div class="bday-sky" id="bday-sky" aria-label="Words that stand out around ${esc(label)}"></div>
      <p class="c-hint" id="c-hint" aria-live="polite">Bigger words stand out more. Tap one.</p>
      <p class="bday-foot">Words more common in dreams posted within three days of ${esc(label)} (every year 2016–2026, pooled) than in all other dreams. Bright words are strong signals; small faint ones may be chance. Aggregates only: no post is shown, and your date never leaves this page.</p>
      <div class="bday-again"><button class="pill ghost" type="button" id="bday-again">Try another date</button><a class="pill primary" href="#story">Start the story ↓</a></div>`;
    result.hidden = false;
    constellation($("#bday-sky"), e, short, $("#c-hint"));
    $("#bday-again").addEventListener("click", () => { $("#bday").scrollIntoView({ behavior: reduce ? "auto" : "smooth" }); mSel.focus(); });
    if (!quiet) result.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
  }

  $("#bday-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const mi = +mSel.value, d = +dSel.value;
    const e = B.dates[B.days.indexOf(dateKey(mi, d))];
    const words = e.words.map(([w]) => B.words[w]);
    ritual(words, e.posts, `Gathering ${fmtInt(e.posts)} dreams from around ${MONTHS[mi]} ${d}…`, () => render(mi, d));
  });

  let lastSize = window.innerWidth;
  window.addEventListener("resize", () => {
    if (result.hidden || Math.abs(window.innerWidth - lastSize) < 60) return;
    lastSize = window.innerWidth;
    render(+mSel.value, +dSel.value, true);
  });
})();
