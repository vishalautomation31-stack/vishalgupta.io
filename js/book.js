/* Book a free call: our own booking screen. The visitor picks a day and a time (India time, every day, 10 am to
   8 pm, two weeks ahead), leaves a name and a WhatsApp number or email, and the request lands as a row in
   Vishal's Google Sheet (tools/booking-apps-script.gs). He checks it daily and confirms. Nothing is synced to
   a calendar: he said he is usually free and will fit his day around the calls booked (30 Nov 2026). */
(function () {
  'use strict';
  const form = document.getElementById('bookform');
  if (!form) return;
  const endpoint = form.dataset.endpoint;
  const daysEl = document.getElementById('days'), timesEl = document.getElementById('times');
  const tzEl = document.getElementById('tz'), msg = document.getElementById('msg');
  const done = document.getElementById('done');
  const IST = 'Asia/Kolkata', IST_OFFSET = 330;           /* minutes ahead of UTC */
  const FIRST = 10, LAST = 19.5, STEP = 0.5, AHEAD = 14, LEAD_HOURS = 2;

  const parts = d => {
    const p = {};
    new Intl.DateTimeFormat('en-GB', { timeZone: IST, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
      .formatToParts(d).forEach(x => { p[x.type] = x.value; });
    return p;
  };
  const now = new Date(), np = parts(now);
  const nowMinutes = (+np.hour) * 60 + (+np.minute);
  /* A day in India time, as a Date at noon IST, so formatting never slips across midnight. */
  const dayAt = i => new Date(Date.UTC(+np.year, +np.month - 1, +np.day + i, 6, 30));
  const iso = d => d.toISOString().slice(0, 10);
  const label = (d, o) => new Intl.DateTimeFormat('en-IN', Object.assign({ timeZone: IST }, o)).format(d);
  const hhmm = t => String(Math.floor(t)).padStart(2, '0') + ':' + (t % 1 ? '30' : '00');
  const pretty = t => { const h = Math.floor(t), m = t % 1 ? '30' : '00'; return ((h + 11) % 12 + 1) + ':' + m + (h < 12 ? ' am' : ' pm'); };
  const slotsFor = i => {
    const out = [];
    for (let t = FIRST; t <= LAST; t += STEP) if (i > 0 || t * 60 >= nowMinutes + LEAD_HOURS * 60) out.push(t);
    return out;
  };
  /* the moment a slot starts, as a real Date (UTC inside) */
  const startOf = (dayIso, t) => {
    const [y, m, d] = dayIso.split('-').map(Number);
    return new Date(Date.UTC(y, m - 1, d, Math.floor(t), t % 1 ? 30 : 0) - IST_OFFSET * 60000);
  };

  let pickedDay = null, pickedTime = null;
  const days = [];
  for (let i = 0; i <= AHEAD; i++) if (slotsFor(i).length) days.push({ i: i, d: dayAt(i) });

  function renderDays() {
    daysEl.innerHTML = '';
    days.forEach(({ i, d }) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'day'; b.dataset.day = iso(d); b.dataset.i = i;
      b.setAttribute('aria-pressed', String(pickedDay === iso(d)));
      b.innerHTML = '<span>' + (i === 0 ? 'Today' : i === 1 ? 'Tomorrow' : label(d, { weekday: 'short' })) + '</span><b>' + label(d, { day: 'numeric' }) + '</b><span>' + label(d, { month: 'short' }) + '</span>';
      b.addEventListener('click', () => { pickedDay = iso(d); pickedTime = null; renderDays(); renderTimes(i); note(); });
      daysEl.appendChild(b);
    });
  }
  function renderTimes(i) {
    timesEl.innerHTML = '';
    slotsFor(i).forEach(t => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'time'; b.textContent = pretty(t);
      b.setAttribute('aria-pressed', String(pickedTime === hhmm(t)));
      b.addEventListener('click', () => { pickedTime = hhmm(t); renderTimes(i); note(); });
      timesEl.appendChild(b);
    });
  }
  /* For visitors outside India: what the chosen time is where they are. */
  function note() {
    if (!pickedDay || !pickedTime) { tzEl.textContent = ''; return; }
    const t = (+pickedTime.slice(0, 2)) + (pickedTime.slice(3) === '30' ? 0.5 : 0);
    if (new Date().getTimezoneOffset() === -IST_OFFSET) { tzEl.textContent = ''; return; }
    const local = new Intl.DateTimeFormat(undefined, { weekday: 'short', hour: 'numeric', minute: '2-digit' }).format(startOf(pickedDay, t));
    tzEl.textContent = 'That is ' + local + ' where you are.';
  }

  if (!endpoint) {
    form.querySelector('[type=submit]').disabled = true;
    msg.innerHTML = 'Online booking opens in a day or two. Until then, <a href="' + form.dataset.fallback + '" target="_blank" rel="noopener">message me on LinkedIn</a> with a time that suits you.';
  }
  pickedDay = days.length ? iso(days[0].d) : null;
  renderDays();
  if (days.length) renderTimes(days[0].i);

  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (!endpoint) return;
    const f = new FormData(form);
    const name = (f.get('name') || '').trim(), contact = (f.get('contact') || '').trim();
    if (!pickedDay || !pickedTime) { msg.textContent = 'Pick a day and a time first.'; return; }
    if (!name || !contact) { msg.textContent = 'Add your name and a WhatsApp number or email, so I can confirm.'; return; }
    const payload = { name: name, contact: contact, business: (f.get('business') || '').trim(), topic: (f.get('topic') || '').trim(),
                      day: pickedDay, time: pickedTime, website: f.get('website') || '', page: location.pathname };
    const button = form.querySelector('[type=submit]');
    button.disabled = true; msg.textContent = 'Sending…';
    let ok = false, unsure = false;
    try {
      const r = await fetch(endpoint, { method: 'POST', body: JSON.stringify(payload) });
      ok = !!(await r.json()).ok;
    } catch (err) {
      /* Some browsers refuse to show the sheet's reply; the request still goes through without it. */
      try { await fetch(endpoint, { method: 'POST', mode: 'no-cors', body: JSON.stringify(payload) }); ok = true; unsure = true; } catch (e2) { ok = false; }
    }
    if (!ok) {
      button.disabled = false;
      msg.innerHTML = 'That did not go through. Please try again, or <a href="' + form.dataset.fallback + '" target="_blank" rel="noopener">message me on LinkedIn</a>.';
      return;
    }
    const t = (+pickedTime.slice(0, 2)) + (pickedTime.slice(3) === '30' ? 0.5 : 0), start = startOf(pickedDay, t);
    const stamp = d => d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '');
    const cal = 'https://calendar.google.com/calendar/render?action=TEMPLATE&text=' + encodeURIComponent('Free call with Vishal Gupta') +
                '&dates=' + stamp(start) + '/' + stamp(new Date(start.getTime() + 30 * 60000)) +
                '&details=' + encodeURIComponent('Booked on vishalgupta.io. Vishal confirms on WhatsApp or email.');
    done.querySelector('[data-when]').textContent = label(startOf(pickedDay, t), { weekday: 'long', day: 'numeric', month: 'long' }) + ', ' + pretty(t) + ' India time';
    done.querySelector('[data-who]').textContent = contact;
    done.querySelector('[data-cal]').href = cal;
    if (unsure) done.querySelector('[data-unsure]').hidden = false;
    form.hidden = true; done.hidden = false;
    done.focus();
  });
})();
