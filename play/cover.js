/*
  What is there before the game: a quilt with a zip across the whole window. The zip opens as far as the download has come, Oi pulls it along from the inside, and when the
  game is ready the two halves slide apart and the hills are behind them.
  Everything is drawn in "tiles", like in the game. The two halves are put together once and then bent in narrow strips, so that the cloth gives way where the zip gapes.
*/
(() => {
  const canvas = document.getElementById('cover'), ctx = canvas.getContext('2d'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const PER = 256, TEETH = .30, TAPE = .70, HIGH = 1, WIDE = .96, NAMES = ['quilt', 'logo', 'up', 'low', 'slider', 'pull', 'oi'], art = {};      // pixels per tile in the pictures; how far teeth and tape reach from the middle; how far the open zip gapes to each side
  const STEP = 8; let W = 0, H = 0, tile = 100, seam = 0, upper = null, lower = null, ready = false, done = false;
  let goal = 0, at = 0, speed = 0, swing = 0, swingV = 0, hop = 0, blink = 2, gape = 0, opening = -1, left = null, last = 0, asked = 0;

  const load = (n, more) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(art[n] = i); i.onerror = () => more ? setTimeout(() => load(n, more - 1).then(ok, no), 900) : no(new Error('no picture ' + n)); i.src = 'art/' + n + '.webp'; });
  const sheet = (w, h) => { const c = document.createElement('canvas'); c.width = Math.max(1, Math.ceil(w)); c.height = Math.max(1, Math.ceil(h)); return c; };

  /* both halves of the cover for this window */
  function cut() {
    const dpr = Math.min(2, window.devicePixelRatio || 1); W = canvas.width = Math.round(innerWidth * dpr); H = canvas.height = Math.round(innerHeight * dpr);
    tile = Math.max(56 * dpr * .75, Math.min(W / 17, H / 8.6)); const tall = H > W; seam = Math.round(H * (tall ? .56 : .61));
    const root = document.documentElement.style; root.setProperty('--seam', seam / dpr + 'px'); root.setProperty('--tape', tile * (TAPE + WIDE) / dpr + 2 + 'px'); if (!ready) return;
    const over = tile * TEETH; upper = sheet(W, seam + over); lower = sheet(W, H - seam + over);
    const q = art.quilt, k = Math.max(W / q.width, H / q.height), qw = q.width * k, qh = q.height * k, band = art.up.width / PER * tile, high = HIGH * tile;
    const halves = [[upper, 0, 0, seam, art.up, seam - TAPE * tile], [lower, over, seam, H - seam, art.low, over - (HIGH - TAPE) * tile]];
    for (const [c, y, from, h, tape, ty] of halves) {
      const g = c.getContext('2d'); g.save(); g.beginPath(); g.rect(0, y, W, h); g.clip(); g.drawImage(q, (W - qw) / 2, y - from + (H - qh) / 2, qw, qh); g.restore();
      if (c === upper) { const l = art.logo, lw = Math.min(W * (tall ? .86 : .52), (seam - TAPE * tile) * .70 * l.width / l.height), lh = lw * l.height / l.width; g.drawImage(l, (W - lw) / 2, (seam - TAPE * tile - lh) * .52, lw, lh); }
      const s = c === upper ? -1 : 1, e = c === upper ? seam - (TAPE - .17) * tile : over + (TAPE - .17) * tile, shade = g.createLinearGradient(0, e, 0, e + s * tile * .34); shade.addColorStop(0, 'rgba(14,8,36,.55)'); shade.addColorStop(1, 'rgba(14,8,36,0)'); g.fillStyle = shade; g.fillRect(0, Math.min(e, e + s * tile * .34), W, tile * .34);      // the tape lies on the quilt
      for (let x = (W % band) / 2 - band; x < W; x += band) g.drawImage(tape, x, ty, band + .5, high);
    }
  }

  /* how far each half has moved away at x, in tiles, while the slider is at s: nothing in front of it, wider and wider behind it */
  const mouth = (x, s) => { const d = (s - x) / tile; return d <= 0 ? gape : gape + WIDE * (1 - Math.exp(-d / 2.4)) * Math.min(1, d / .9) * Math.min(1, s / (tile * 3)); };

  function draw(t) {
    ctx.clearRect(0, 0, W, H); const s = -.8 * tile + at * (W + 1.6 * tile), wide = (WIDE + .16) * tile;
    if (opening < 0) {      // the light from inside, and Oi in it
      const top = seam - wide, g = ctx.createLinearGradient(0, top, 0, top + 2 * wide); g.addColorStop(0, '#b4472f'); g.addColorStop(.3, '#ff9a3c'); g.addColorStop(.5, '#ffd98a'); g.addColorStop(.7, '#ff9a3c'); g.addColorStop(1, '#b4472f'); ctx.fillStyle = g; ctx.fillRect(0, top, Math.max(0, s), 2 * wide);
      const o = art.oi, h = 1.24 * tile, w = h * o.width / o.height, up = calm ? 0 : Math.abs(Math.sin(hop)) * .10 * tile, lean = calm ? 0 : Math.max(-.16, Math.min(.22, speed * .5)), x = s - 3.1 * tile;
      ctx.save(); ctx.translate(x, seam + h * .5 - up); ctx.rotate(lean + (calm ? 0 : Math.sin(hop) * .05)); ctx.drawImage(o, -w / 2, -h, w, h);
      if (blink < .13 && !calm) { const y = -h * (1.325 / 1.95), r = h * .052; ctx.fillStyle = '#fdf3e0'; for (const e of [-.1024, .2016]) ctx.fillRect((e * h) / 1.95 - r, y - r * 1.5, r * 2, r * 3); ctx.strokeStyle = '#1f184c'; ctx.lineWidth = r * .5; ctx.lineCap = 'round'; for (const e of [-.1024, .2016]) { ctx.beginPath(); ctx.moveTo((e * h) / 1.95 - r * .8, y); ctx.lineTo((e * h) / 1.95 + r * .8, y); ctx.stroke(); } }
      ctx.restore();
    }
    const over = tile * TEETH; let m = mouth(0, s) * tile; for (let x = 0; x < W; x += STEP) {      // every strip leans a little, so that it meets the next one
      const w = Math.min(STEP, W - x), n = mouth(x + w, s) * tile, lean = (n - m) / w, least = Math.min(m, n); if (least < seam + over) { ctx.setTransform(1, -lean, 0, 1, x, -m); ctx.drawImage(upper, x, 0, w, upper.height, 0, 0, w, upper.height); } if (least < H - seam + over) { ctx.setTransform(1, lean, 0, 1, x, seam - over + m); ctx.drawImage(lower, x, 0, w, lower.height, 0, 0, w, lower.height); } m = n;
    }
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    if (opening < 0 && s > -tile) {
      const k = tile / PER * .96 * (PER / 384), sl = art.slider, pu = art.pull; ctx.drawImage(sl, s - sl.width * k * .5, seam - sl.height * k * .5, sl.width * k, sl.height * k);
      ctx.save(); ctx.translate(s + .02 * tile, seam + .03 * tile); ctx.rotate(swing); ctx.drawImage(pu, -pu.width * k * .5, -pu.height * k * .2, pu.width * k, pu.height * k); ctx.restore();
    }
  }

  function tick(now) {
    asked = 0; const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; const was = at;
    at += (goal - at) * (1 - Math.exp(-dt * 5)); if (Math.abs(goal - at) < .0004) at = goal; speed += ((at - was) / dt - speed) * (1 - Math.exp(-dt * 10));
    swingV += (-swing * 60 - swingV * 3.4 - Math.min(1.2, speed) * 26) * dt; swing = Math.max(-1, Math.min(1, swing + swingV * dt)); hop += dt * (5 + Math.min(8, speed * 60)); if ((blink -= dt) < 0) blink = 1.6 + Math.random() * 3.2;
    if (opening >= 0) { opening += dt; const q = Math.min(1, opening / (calm ? .25 : .95)), e = q < .5 ? 4 * q * q * q : 1 - Math.pow(2 - 2 * q, 3) / 2; gape = e * (Math.max(seam, H - seam) / tile + 1); if (calm) canvas.style.opacity = 1 - q; if (q >= 1) { done = true; left(); return; } }
    draw(now); wake();
  }
  const wake = () => { if (!asked && ready && !done && !document.hidden) asked = requestAnimationFrame(tick); };

  window.cover = {
    ready: Promise.all(NAMES.map(n => load(n, 2))).then(() => { ready = true; cut(); wake(); }, e => console.warn(e.message)),
    /* 0 to 1 */
    to(v) { goal = Math.max(goal, Math.min(1, v)); wake(); },
    /* takes the cover away; resolves when nothing of it is left */
    open() { return new Promise(ok => { if (!ready || done || document.hidden) { done = true; ok(); return; } goal = 1; left = ok; const wait = () => { if (at > .985 || document.hidden) { at = goal = 1; opening = 0; wake(); if (document.hidden) { done = true; ok(); } } else setTimeout(wait, 30); }; wait(); }); }
  };
  addEventListener('resize', () => { if (!done) { cut(); wake(); } }); document.addEventListener('visibilitychange', () => { last = performance.now(); wake(); }); cut();
})();
