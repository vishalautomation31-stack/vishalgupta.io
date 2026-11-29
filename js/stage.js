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
      if (tall.matches) {
        fx = 0.5; fy = opts.tallFocus || 0.66;
        stage.style.removeProperty('--colR');
      } else {
        const block = document.querySelector('.block');
        const colR = block ? block.getBoundingClientRect().right : W * 0.45;
        fx = Math.min(0.76, Math.max(0.5, (colR + (W - colR) / 2) / W)); fy = 0.5;
        stage.style.setProperty('--colR', Math.round(colR) + 'px');
      }
      /* The smallest plate width that covers the screen wherever the camera points. */
      base = Math.max(W, H / aspect) * (opts.slack || 1.12);
      plate.style.width = base + 'px';
      plate.style.height = base * aspect + 'px';
      pick(); kick();
    }

    /* The active section is the last one whose top has passed the middle of the screen. */
    function pick() {
      const mid = window.innerHeight * 0.5;
      let a = 0;
      for (let i = 0; i < sections.length; i++) {
        if (sections[i].el.getBoundingClientRect().top < mid) a = i;
      }
      if (a !== active) {
        active = a;
        const s = sections[a];
        goal.u = s.u; goal.v = s.v; goal.z = s.z || 1;
        if (opts.onSection) opts.onSection(a);
      }
    }

    function apply() {
      const S = base * cam.z, Sh = S * aspect;
      let left = fx * W - cam.u * S, top = fy * H - cam.v * Sh;
      left = Math.min(0, Math.max(W - S, left));
      top = Math.min(0, Math.max(H - Sh, top));
      plate.style.transform = 'translate3d(' + left.toFixed(1) + 'px,' + top.toFixed(1) + 'px,0) scale(' + cam.z.toFixed(4) + ')';
    }

    function frame() {
      raf = 0;
      const k = reduce.matches || first ? 1 : 0.075;
      first = false;
      cam.u += (goal.u - cam.u) * k; cam.v += (goal.v - cam.v) * k; cam.z += (goal.z - cam.z) * k;
      apply();
      if (opts.onFrame) opts.onFrame({ active: active, cam: cam });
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
