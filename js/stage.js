/* The painted stage behind every inner page.
   A plate (one painting, or a stack of matched layers) is fixed behind the words. A camera moves over it:
   each section of the page names a point in the painting and a zoom, and the camera eases there.
   The painting always covers the screen. Reduced motion: the camera jumps, never glides.
   Usage: const st = Stage({ plate: el, aspect: 1, sections: [...{el, u, v, z}], onFrame(state) {} }); */
(function () {
  'use strict';
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  const tall = window.matchMedia('(max-width: 760px), (max-aspect-ratio: 4/5)');

  window.Stage = function (opts) {
    const stage = opts.plate.parentElement;
    const plate = opts.plate;
    const aspect = opts.aspect || 1;              /* plate height / width */
    const sections = opts.sections;               /* [{el, u, v, z}] in page order */
    let W = 0, H = 0, fx = 0.5, fy = 0.5, base = 0;
    const cam = { u: 0.5, v: 0.5, z: 1 }, goal = { u: 0.5, v: 0.5, z: 1 };
    let active = -1, raf = 0, first = true;

    function layout() {
      W = stage.clientWidth; H = stage.clientHeight;
      /* The smallest plate width that covers the screen wherever the camera points. */
      base = Math.max(W, H / aspect) * (opts.slack || 1.12);
      if (tall.matches) {
        fx = 0.5;
        stage.style.removeProperty('--colR');
        /* Optional: on phones a page may show its whole painting instead of covering the screen (What I've fixed). */
        if (opts.fitTall) base = opts.fitTall(W, H);
        fy = typeof opts.tallFocus === 'function' ? opts.tallFocus(W, H, base) : (opts.tallFocus || 0.66);
      } else {
        const block = document.querySelector('.block');
        const colR = block ? block.getBoundingClientRect().right : W * 0.45;
        fx = Math.min(0.76, Math.max(0.5, (colR + (W - colR) / 2) / W)); fy = 0.5;
        stage.style.setProperty('--colR', Math.round(colR) + 'px');
        /* Optional: on wide screens a page may shrink its painting to fit beside the words (About, What I've fixed). */
        if (opts.fit) base = Math.min(base, opts.fit(W, H, fx * W));
      }
      plate.style.width = base + 'px';
      plate.style.height = base * aspect + 'px';
      pick(); kick();
    }

    /* Continuous mode, as on Home: the middle of each section is one camera pose, the camera travels
       between poses as you scroll, and holds while a section is being read. */
    let prog = 0;
    const hold = f => { const x = Math.min(1, Math.max(0, (f - 0.14) / 0.72)); return x * x * (3 - 2 * x); };
    function progress() {
      const y = window.scrollY, H2 = window.innerHeight / 2, docH = document.documentElement.scrollHeight;
      const m = sections.map(s => { const r = s.el.getBoundingClientRect(); return r.top + y + r.height / 2; });
      m[0] = Math.max(m[0], H2);
      m[m.length - 1] = Math.min(m[m.length - 1], docH - H2);
      for (let k = 1; k < m.length; k++) if (m[k] <= m[k - 1]) m[k] = m[k - 1] + 1;
      const c = y + H2;
      if (c <= m[0]) return 0;
      for (let k = 0; k < m.length - 1; k++) if (c < m[k + 1]) return k + hold((c - m[k]) / (m[k + 1] - m[k]));
      return m.length - 1;
    }

    /* The active section is the last one whose top has passed the middle of the screen. */
    function pick() {
      const mid = window.innerHeight * 0.5;
      let a = 0;
      for (let i = 0; i < sections.length; i++) {
        if (sections[i].el.getBoundingClientRect().top < mid) a = i;
      }
      if (opts.continuous) {
        prog = reduce.matches ? Math.round(progress()) : progress();
        const i0 = Math.floor(prog), i1 = Math.min(sections.length - 1, i0 + 1), f = prog - i0;
        const s0 = sections[i0], s1 = sections[i1];
        goal.u = s0.u + (s1.u - s0.u) * f; goal.v = s0.v + (s1.v - s0.v) * f;
        goal.z = (s0.z || 1) + ((s1.z || 1) - (s0.z || 1)) * f;
      }
      if (a !== active || opts.pose) {
        const changed = a !== active;
        active = a;
        /* opts.pose(i, tall) may give a different camera pose per screen shape; otherwise the section's own. */
        if (!opts.continuous) { const s = opts.pose ? opts.pose(a, tall.matches) : sections[a]; goal.u = s.u; goal.v = s.v; goal.z = s.z || 1; }
        if (!changed) return;
        if (opts.onSection) opts.onSection(a);
      }
    }

    function apply() {
      const S = base * cam.z, Sh = S * aspect;
      let left = fx * W - cam.u * S, top = fy * H - cam.v * Sh;
      if (S > W) left = Math.min(0, Math.max(W - S, left));
      if (Sh > H) top = Math.min(0, Math.max(H - Sh, top));
      plate.style.transform = 'translate3d(' + left.toFixed(1) + 'px,' + top.toFixed(1) + 'px,0) scale(' + cam.z.toFixed(4) + ')';
    }

    function frame() {
      raf = 0;
      const k = reduce.matches || first ? 1 : (opts.continuous ? 0.2 : 0.075);
      first = false;
      cam.u += (goal.u - cam.u) * k; cam.v += (goal.v - cam.v) * k; cam.z += (goal.z - cam.z) * k;
      apply();
      if (opts.onFrame) opts.onFrame({ active: active, cam: cam, prog: prog, plateRect: () => plate.getBoundingClientRect() });
      if (Math.abs(goal.u - cam.u) + Math.abs(goal.v - cam.v) + Math.abs(goal.z - cam.z) > 0.0004) kick();
    }
    function kick() { if (!raf) raf = requestAnimationFrame(frame); }

    plate.style.transformOrigin = '0 0';
    window.addEventListener('scroll', () => { pick(); kick(); }, { passive: true });
    window.addEventListener('resize', layout);
    tall.addEventListener ? tall.addEventListener('change', layout) : 0;
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(layout);
    layout();
    return { kick: kick, get active() { return active; }, get size() { return { W: W, H: H, base: base, z: cam.z }; } };
  };
})();
