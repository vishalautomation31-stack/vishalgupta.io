/* One signature motion per inner page, each on top of Stage (js/stage.js).
   The page tells us which with <body data-page="...">; geometry comes from #page-data (written by tools/build.py). */
(function () {
  'use strict';
  /* Phones: the page links sit behind a Menu button. */
  const mb = document.querySelector('.menu-btn');
  if (mb) mb.addEventListener('click', () => {
    const top = mb.closest('.top'), open = !top.classList.contains('open');
    top.classList.toggle('open', open); mb.setAttribute('aria-expanded', String(open));
  });
  const page = document.body.dataset.page;
  const data = JSON.parse(document.getElementById('page-data').textContent);
  const plate = document.getElementById('plate');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const secs = Array.from(document.querySelectorAll('[data-sec]'));
  const over = data.overview;

  /* What I've fixed: the old city at dusk. Window n lights when story n reaches the middle of the screen;
     the ones before it stay lit, and at the end every window is lit. Scrolling back turns them off again. */
  if (page === 'fixed') {
    const lits = Array.from(plate.querySelectorAll('.win-lit'));
    const glows = Array.from(plate.querySelectorAll('.win-glow'));
    const light = n => lits.forEach((l, i) => { const on = i < n; l.classList.toggle('on', on); glows[i].classList.toggle('on', on); });
    /* The lit city comes in two sizes: the big one only where it is drawn large on a sharp screen. */
    const bigLit = !window.matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)').matches && window.devicePixelRatio > 1.4;
    lits.forEach(l => { l.style.backgroundImage = 'url(' + (bigLit ? data.lit.big : data.lit.small) + ')'; });
    /* The whole city stays in view and is never enlarged much past what the painting holds: on wide screens it
       fills the height beside the words, on phones it spans the width at the foot of the screen under its own sky.
       A story only leans the camera a little toward its window, anchored there, so no edge ever opens up. */
    const lean = (w, z) => ({ u: w.cx - (w.cx - 0.5) / z, v: w.cy - (w.cy - 0.5) / z, z: z });
    Stage({
      plate: plate, aspect: 1,
      fit: (W, H, cx) => Math.max(H, W - (2 * cx - W) + 160),
      fitTall: W => W,
      tallFocus: (W, H, S) => 1 - 0.5 * S / H,
      sections: secs.map(el => ({ el: el, u: 0.5, v: 0.5, z: 1 })),
      pose: (i, isTall) => {
        const w = secs[i].dataset.win !== undefined ? data.windows[+secs[i].dataset.win] : null;
        return w && !reduce ? lean(w, isTall ? data.zoomTall : data.zoom) : { u: 0.5, v: 0.5, z: 1 };
      },
      onSection: a => {
        const el = secs[a];
        if (reduce || el.dataset.sec === 'end') return light(lits.length);
        light(el.dataset.win !== undefined ? +el.dataset.win + 1 : 0);
      }
    });
  }

  /* Square-to-quad projective map (as on Home's laptop): puts a flat element onto a painted surface. */
  function homography(w, h, q) {
    const [[x0, y0], [x1, y1], [x2, y2], [x3, y3]] = q;
    const dx1 = x1 - x2, dx2 = x3 - x2, dx3 = x0 - x1 + x2 - x3;
    const dy1 = y1 - y2, dy2 = y3 - y2, dy3 = y0 - y1 + y2 - y3;
    const det = dx1 * dy2 - dx2 * dy1;
    const g = (dx3 * dy2 - dx2 * dy3) / det, k = (dx1 * dy3 - dx3 * dy1) / det;
    const a = x1 - x0 + g * x1, b = x3 - x0 + k * x3, c = x0;
    const d = y1 - y0 + g * y1, e = y3 - y0 + k * y3, f = y0;
    return 'matrix3d(' + [a / w, d / w, 0, g / w, b / h, e / h, 0, k / h, 0, 0, 1, 0, c, f, 0, 1].map(v => v.toFixed(10)).join(',') + ')';
  }

  /* Writing: into the notebook. The lamp switches on as you arrive; scrolling pushes the camera in from the
     desk to the open notebook, where the pieces sit on the right-hand page as real links. */
  if (page === 'writing') {
    const lamp = plate.querySelector('.lamp');
    const sheet = plate.querySelector('.sheet');
    const nb = data.notebook;                       /* the close-up's box in the plate, fractions */
    const place = st => {
      const base = st.size.base, bw = base * nb.w, bh = base * nb.h;
      const q = data.page.map(([x, y]) => [x * bw, y * bh]);
      sheet.style.transform = homography(800, 1040, q);
    };
    const st = Stage({
      plate: plate, aspect: 1, tallFocus: 0.56, continuous: true,
      sections: secs.map(el => el.dataset.sec === 'list' || el.dataset.sec === 'end'
        ? { el: el, u: nb.x + nb.w * data.focus[0], v: nb.y + nb.h * data.focus[1],
            z: reduce ? 1 : (window.matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)').matches ? (data.zoomTall || data.zoom) : data.zoom) }
        : { el: el, u: over.u, v: over.v, z: 1 }),
      onFrame: s => { sheet.style.opacity = reduce ? 1 : Math.min(1, Math.max(0, (s.prog - 0.45) / 0.4)).toFixed(3); }
    });
    place(st);
    window.addEventListener('resize', () => place(st));
    requestAnimationFrame(() => setTimeout(() => lamp.classList.add('on'), reduce ? 0 : 350));
  }

  /* Resources: take one. Close on the shelf; when a resource is read, its tool comes off the shelf toward
     you and goes back for the next one. */
  if (page === 'resources') {
    const shelfObj = {}, hero = {};
    plate.querySelectorAll('.obj').forEach(o => { shelfObj[o.dataset.obj] = o; });
    document.querySelectorAll('.hero').forEach(h => { hero[h.dataset.obj] = h; });
    const stageEl = plate.parentElement;
    let out = null;
    const rectOf = name => {
      const pr = plate.getBoundingClientRect(), b = data.objects[name];
      return { x: pr.left + (b.cx) * pr.width, y: pr.top + (b.cy) * pr.height, w: b.w * pr.width };
    };
    const target = () => {
      const W = stageEl.clientWidth, H = stageEl.clientHeight, tallNow = window.matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)').matches;
      if (tallNow) return { x: W / 2, y: H * 0.62, size: Math.min(W * 0.94, H * 0.5) };
      const colR = parseFloat(getComputedStyle(stageEl).getPropertyValue('--colR')) || W * 0.45;
      return { x: colR + (W - colR) / 2, y: H * 0.52, size: Math.min((W - colR) * 0.8, H * 0.72) };
    };
    const send = (name, forward) => {
      const h = hero[name], o = shelfObj[name];
      if (!h || !o) return;
      const t = target(), from = rectOf(name);
      const k = from.w / (t.size * data.heroFill);           /* the hero's tool matches the shelf tool's width */
      const at = (x, y, s) => `translate(${(x - t.size / 2).toFixed(1)}px,${(y - t.size / 2).toFixed(1)}px) scale(${s.toFixed(4)})`;
      h.style.width = h.style.height = t.size + 'px';
      const a = at(from.x, from.y, k), b = at(t.x, t.y, 1);
      const frames = forward ? [{ transform: a, opacity: 1 }, { transform: b, opacity: 1 }] : [{ transform: b, opacity: 1 }, { transform: a, opacity: 1 }];
      if (forward) { o.style.opacity = 0; h.style.visibility = 'visible'; }
      const run = h.animate(frames, { duration: reduce ? 1 : 750, easing: 'cubic-bezier(.2,.7,.2,1)', fill: 'forwards' });
      if (!forward) run.onfinish = () => { if (out !== name) { h.style.visibility = 'hidden'; o.style.opacity = 1; } };
    };
    /* Phones: the words sit above the painting, so a tool flying to the middle ends up under the words. There,
       nothing flies: the camera slides along the shelf to the tool being read and sets it below the words. */
    const tallMQ = window.matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)');
    const show = name => {
      if (tallMQ.matches) name = null;
      if (name === out) return;
      if (out) send(out, false);
      out = name;
      if (name) send(name, true);
      stageEl.classList.toggle('hero-out', !!name);
    };
    const st = Stage({
      plate: plate, aspect: data.aspect, tallFocus: 0.72, slack: 1.04,
      sections: secs.map(el => ({ el: el, u: over.u, v: over.v, z: 1 })),
      pose: (i, isTall) => {
        const b = data.objects[secs[i].dataset.obj];
        return isTall && b && !reduce ? { u: b.cx, v: b.cy, z: 1.15 } : { u: over.u, v: over.v, z: 1 };
      },
      onSection: a => show(secs[a].dataset.obj || null)
    });
    /* iPhone Safari fires resize whenever its toolbar hides or shows; only a real change of width starts over. */
    let lastW = window.innerWidth;
    window.addEventListener('resize', () => {
      if (window.innerWidth === lastW) return;
      lastW = window.innerWidth;
      out = null;
      Object.keys(hero).forEach(k => { hero[k].getAnimations().forEach(a => a.cancel()); hero[k].style.visibility = 'hidden'; shelfObj[k].style.opacity = 1; });
      stageEl.classList.remove('hero-out');
      const s = secs[st.active];
      show(s ? s.dataset.obj || null : null);
    });
  }

  /* About: the world passes the window. The frame stays; one long painting slides past it as you scroll,
     Geneva to the old city, and the light on the frame follows the place. */
  if (page === 'about') {
    const pano = plate.querySelector('.pano');
    const tint = plate.querySelector('.frame-tint');
    const tints = data.tints.map(c => c.match(/[\d.]+/g).map(Number));
    const last = data.places - 1;
    Stage({
      plate: plate, aspect: 1, tallFocus: 0.64, continuous: true,
      fit: (W, H, cx) => Math.min(2 * Math.min(cx, W - cx) * 0.97 / data.fit.w, H * 0.97 / data.fit.h),
      sections: secs.map(el => ({ el: el, u: over.u, v: over.v, z: 1 })),
      onFrame: s => {
        const p = Math.min(last, Math.max(0, s.prog));
        pano.style.transform = 'translate3d(' + (-p * 100 / data.places).toFixed(4) + '%,0,0)';
        const i = Math.min(last - 1, Math.floor(p)), f = p - i, a = tints[i], b = tints[i + 1];
        tint.style.backgroundColor = 'rgba(' + a.map((v, j) => (v + (b[j] - v) * f).toFixed(j === 3 ? 3 : 0)).join(',') + ')';
      }
    });
  }
})();
