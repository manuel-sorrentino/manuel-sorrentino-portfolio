(() => {
  const header = document.querySelector('header');
  const onScroll = () => header.classList.toggle('scrolled', window.scrollY > 8);
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  const fig = document.getElementById('atlas');
  if (!fig) return;
  const svg = fig.querySelector('svg');
  const g = fig.querySelector('.zones');
  const tip = fig.querySelector('.tip');
  const ramp = fig.querySelector('.ramp i');
  const lo = fig.querySelector('[data-lo]');
  const hi = fig.querySelector('[data-hi]');
  const NS = 'http://www.w3.org/2000/svg';
  const stops = ['#e2ebe6', '#a9cbbf', '#5b9c90', '#1d5c57', '#0d3437'];
  ramp.style.background = `linear-gradient(90deg, ${stops.join(',')})`;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const rgb = stops.map(hex);
  const colour = t => {
    t = Math.min(1, Math.max(0, t)) * (rgb.length - 1);
    const i = Math.min(rgb.length - 2, Math.floor(t)), f = t - i;
    const c = rgb[i].map((v, k) => Math.round(v + (rgb[i + 1][k] - v) * f));
    return `rgb(${c})`;
  };
  const nf = (v, d) => {
    const [i, f] = v.toFixed(d).split('.');
    return i.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (f ? ',' + f : '');
  };
  const fmt = {
    y: v => nf(v * 100, 1) + '%',
    p: v => nf(v, 0) + ' €',
    r: v => nf(v, 2) + ' €'
  };
  const clean = n => n.replace(/:/g, ': ').replace(/\s*\(/, ' (').replace(/,(?=\S)/g, ', ');

  let zones = [], key = 'y', pinned = null;

  const paint = () => {
    const vals = zones.filter(z => z.v[key] != null).map(z => z.v[key]).sort((a, b) => a - b);
    const n = vals.length - 1;
    const rank = v => { let i = 0; while (i < n && vals[i + 1] <= v) i++; return i / n; };
    lo.textContent = fmt[key](vals[0]);
    hi.textContent = fmt[key](vals[n]);
    zones.forEach(z => {
      if (z.v[key] == null) return;
      z.el.style.fill = colour(rank(z.v[key]));
    });
  };

  const show = (z, x, y) => {
    if (!z || z.v.y == null) { tip.classList.remove('show'); return; }
    tip.innerHTML = `<b>${clean(z.n)}</b><dl><dt>Rendimento lordo</dt><dd>${fmt.y(z.v.y)}</dd><dt>Prezzo</dt><dd>${fmt.p(z.v.p)}/m²</dd><dt>Affitto mensile</dt><dd>${fmt.r(z.v.r)}/m²</dd></dl>`;
    const box = fig.getBoundingClientRect();
    const w = tip.offsetWidth, h = tip.offsetHeight;
    let left = x - box.left + 16, top = y - box.top - h - 12;
    if (left + w > box.width) left = x - box.left - w - 16;
    if (top < 0) top = y - box.top + 18;
    tip.style.left = Math.max(0, left) + 'px';
    tip.style.top = top + 'px';
    tip.classList.add('show');
  };

  const highlight = z => {
    g.classList.toggle('dim', !!z);
    zones.forEach(o => o.el.classList.toggle('on', o === z));
    if (z) g.appendChild(z.el);
  };

  fetch('./dati/mappa-zone-roma.json').then(r => r.json()).then(D => {
    const centre = D.z.filter(z => z.f === 'B');
    const cx = centre.reduce((s, z) => s + z.x, 0) / centre.length;
    const cy = centre.reduce((s, z) => s + z.yy, 0) / centre.length;
    const far = Math.max(...D.z.map(z => Math.hypot(z.x - cx, z.yy - cy)));
    const frag = document.createDocumentFragment();
    zones = D.z.map(z => {
      const el = document.createElementNS(NS, 'path');
      el.setAttribute('d', z.d);
      const v = { y: z.y, p: z.p, r: z.r };
      if (z.y == null) el.classList.add('nodata');
      el.style.setProperty('--d', (Math.hypot(z.x - cx, z.yy - cy) / far * 1.4).toFixed(3) + 's');
      frag.appendChild(el);
      return { el, n: z.n, v };
    });
    if (!reduce) fig.classList.add('drawing');
    g.appendChild(frag);
    paint();
    if (!reduce) setTimeout(() => fig.classList.remove('drawing'), 2200);

    const find = el => zones.find(z => z.el === el);
    g.addEventListener('pointermove', e => {
      if (pinned || e.pointerType === 'touch') return;
      const z = find(e.target);
      highlight(z && z.v.y != null ? z : null);
      show(z, e.clientX, e.clientY);
    });
    g.addEventListener('pointerleave', () => { if (!pinned) { highlight(null); tip.classList.remove('show'); } });
    g.addEventListener('click', e => {
      const z = find(e.target);
      if (!z || z.v.y == null) return;
      pinned = pinned === z ? null : z;
      highlight(pinned);
      if (pinned) show(z, e.clientX, e.clientY); else tip.classList.remove('show');
      e.stopPropagation();
    });
    document.addEventListener('click', () => { if (pinned) { pinned = null; highlight(null); tip.classList.remove('show'); } });
  }).catch(() => { fig.hidden = true; });

  fig.querySelectorAll('.seg button').forEach(b => b.addEventListener('click', () => {
    key = b.dataset.k;
    fig.querySelectorAll('.seg button').forEach(o => o.setAttribute('aria-pressed', String(o === b)));
    paint();
  }));
})();
