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
  const at = (el, p) => (p && !reduce ? { el: el, u: p.cx, v: p.cy, z: data.zoom } : { el: el, u: over.u, v: over.v, z: 1 });

  /* What I've fixed: the old city at dusk. Window n lights when story n reaches the middle of the screen;
     the ones before it stay lit, and at the end every window is lit. Scrolling back turns them off again. */
  if (page === 'fixed') {
    const lits = Array.from(plate.querySelectorAll('.win-lit'));
    const glows = Array.from(plate.querySelectorAll('.win-glow'));
    const light = n => lits.forEach((l, i) => { const on = i < n; l.classList.toggle('on', on); glows[i].classList.toggle('on', on); });
    Stage({
      plate: plate, aspect: 1, tallFocus: 0.68,
      sections: secs.map(el => at(el, el.dataset.win !== undefined ? data.windows[+el.dataset.win] : null)),
      onSection: a => {
        const el = secs[a];
        if (reduce || el.dataset.sec === 'end') return light(lits.length);
        light(el.dataset.win !== undefined ? +el.dataset.win + 1 : 0);
      }
    });
  }

  /* Writing: the desk at night. You hold the lamp: its light follows the cursor or your finger,
     and rests on the notebook when nobody is moving it. */
  if (page === 'writing') {
    const lit = plate.querySelector('.lamp-lit');
    const L = { x: data.rest.cx, y: data.rest.cy, tx: data.rest.cx, ty: data.rest.cy };
    let raf = 0, idle = 0;
    const st = Stage({ plate: plate, aspect: 1, tallFocus: 0.7, sections: secs.map(el => at(el, null)) });
    const set = () => {
      lit.style.setProperty('--lx', (L.x * 100).toFixed(2) + '%');
      lit.style.setProperty('--ly', (L.y * 100).toFixed(2) + '%');
      lit.style.setProperty('--lr', (st.size.base * data.radius).toFixed(0) + 'px');
    };
    const tick = () => {
      raf = 0;
      const k = reduce ? 1 : 0.12;
      L.x += (L.tx - L.x) * k; L.y += (L.ty - L.y) * k; set();
      if (Math.abs(L.tx - L.x) + Math.abs(L.ty - L.y) > 0.0004) raf = requestAnimationFrame(tick);
    };
    const aim = (cx, cy) => {
      const r = plate.getBoundingClientRect();
      L.tx = Math.min(1, Math.max(0, (cx - r.left) / r.width));
      L.ty = Math.min(1, Math.max(0, (cy - r.top) / r.height));
      clearTimeout(idle);
      idle = setTimeout(() => { L.tx = data.rest.cx; L.ty = data.rest.cy; if (!raf) raf = requestAnimationFrame(tick); }, 4000);
      if (!raf) raf = requestAnimationFrame(tick);
    };
    window.addEventListener('pointermove', e => aim(e.clientX, e.clientY), { passive: true });
    window.addEventListener('touchmove', e => { const t = e.touches[0]; if (t) aim(t.clientX, t.clientY); }, { passive: true });
    window.addEventListener('resize', set);
    set();
  }

  /* Resources: the shelf. Each resource's object lifts into the light when its section is read,
     and on hover or focus; the camera moves along the shelf to it. */
  if (page === 'resources') {
    const objs = {};
    plate.querySelectorAll('.obj').forEach(o => { objs[o.dataset.obj] = o; });
    const lift = name => Object.keys(objs).forEach(k => objs[k].classList.toggle('up', k === name));
    Stage({
      plate: plate, aspect: data.aspect, tallFocus: 0.72, slack: 1.06,
      sections: secs.map(el => at(el, el.dataset.obj ? data.objects[el.dataset.obj] : null)),
      onSection: a => lift(secs[a].dataset.obj || null)
    });
    plate.querySelectorAll('.obj-hit').forEach(h => {
      h.addEventListener('pointerenter', () => lift(h.dataset.obj));
      h.addEventListener('focus', () => lift(h.dataset.obj));
    });
  }

  /* About: one window, four views. Each part of the story changes the view outside, and the light on
     the frame shifts to match it. */
  if (page === 'about') {
    const views = {};
    plate.querySelectorAll('.view').forEach(v => { views[v.dataset.view] = v; });
    const tint = plate.querySelector('.frame-tint');
    const show = name => {
      Object.keys(views).forEach(k => views[k].classList.toggle('on', k === name));
      tint.style.backgroundColor = data.tints[name] || 'transparent';
    };
    let last = data.last;
    Stage({
      plate: plate, aspect: 1, tallFocus: 0.66,
      sections: secs.map(el => at(el, null)),
      onSection: a => { last = secs[a].dataset.view || last; show(last); }
    });
  }
})();
