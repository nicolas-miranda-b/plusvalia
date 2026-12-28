// Santa Cruz en 3D: cada prisma es un manzano del INE. El tiempo en auto se recalcula en el navegador
// con el algoritmo de Dijkstra sobre la red de avenidas; nada sale de esta computadora.
import { escena, motorDe, quieto, nf, rgb, $ } from './gl.js';

const FONDO = '#4d0b20', SUELO = '#630f29', HIELO = rgb('#e4f7f8'), CERCA = rgb('#ffffff'), LEJOS = rgb('#93304c'), VIA = rgb('#8f2a45'), SOL = rgb('#ffd23f');
// En orden de prioridad: si dos nombres se pisan, se ve el primero.
const LUGARES = [['Plaza 24 de Septiembre', 0, 0], ['Urubó', -17.755, -63.232], ['Plan Tres Mil', -17.829, -63.12], ['Warnes', -17.5103, -63.1645], ['Cotoca', -17.7538, -62.9969], ['La Guardia', -17.8967, -63.3233], ['Viru Viru', -17.6448, -63.1354], ['Equipetrol', -17.7668, -63.1958]];
export const LIMITE = 2000; // metros hasta la avenida más cercana
const LAT0 = -17.7833, LON0 = -63.1821, KX = 111320 * Math.cos(LAT0 * Math.PI / 180), KY = 110650;
export const aXY = (la, lo) => la ? [(lo - LON0) * KX / 100, -(la - LAT0) * KY / 100] : [0, 0];

export async function cargar(raiz = '') {
  const [J, B] = await Promise.all([fetch(raiz + 'datos/ciudad.json').then(r => r.json()), fetch(raiz + 'datos/ciudad.bin').then(r => r.arrayBuffer())]);
  let p = 0; const lee = (T, n) => { const a = new T(B, p, n); p += a.byteLength; return a; }, { manzanos: M, nudos: N, tramos: E } = J;
  const D = { J, M, N, E, x: lee(Int16Array, M), y: lee(Int16Array, M), lado: lee(Uint16Array, M), hex: lee(Uint16Array, M), nudo: lee(Uint16Array, M), acc: lee(Uint16Array, M), nx: lee(Int16Array, N), ny: lee(Int16Array, N), a: lee(Uint16Array, E), b: lee(Uint16Array, E), seg: lee(Uint16Array, E), ang: lee(Uint8Array, M), clase: lee(Uint8Array, E) };
  // Red como lista de vecinos.
  const ini = new Uint32Array(N + 1); for (let i = 0; i < E; i++) { ini[D.a[i] + 1]++; ini[D.b[i] + 1]++; } for (let i = 0; i < N; i++) ini[i + 1] += ini[i];
  const pos = ini.slice(), vec = new Uint16Array(2 * E), cos = new Float32Array(2 * E);
  for (let i = 0; i < E; i++) { const a = D.a[i], b = D.b[i], s = D.seg[i] / 10; vec[pos[a]] = b; cos[pos[a]++] = s; vec[pos[b]] = a; cos[pos[b]++] = s; }
  // Gente por manzano: la del hexágono censal, repartida según la superficie.
  const sup = new Float64Array(J.hexagonos); for (let i = 0; i < M; i++) sup[D.hex[i]] += D.lado[i] ** 2;
  D.pob = new Float32Array(M); D.hog = new Float32Array(M); for (let i = 0; i < M; i++) { const h = D.hex[i], f = D.lado[i] ** 2 / sup[h]; D.pob[i] = (J.pob[h] || 0) * f; D.hog[i] = (J.hog[h] || 0) * f; }
  // Las avenidas llegan hasta el borde de la ciudad. Más allá de 2 km el tiempo sería inventado: no se calcula.
  D.lejos = new Uint8Array(M); for (let i = 0; i < M; i++) D.lejos[i] = Math.hypot(D.x[i] - D.nx[D.nudo[i]], D.y[i] - D.ny[D.nudo[i]]) * 2.5 > LIMITE ? 1 : 0;
  const dist = new Float32Array(N), monto = new Uint32Array(4 * E + 8), llave = new Float32Array(4 * E + 8);
  D.dist = dist;
  D.cercano = (x, z) => { let m = 1e18, k = 0; const X = x * 40, Y = -z * 40; for (let i = 0; i < N; i++) { const d = (D.nx[i] - X) ** 2 + (D.ny[i] - Y) ** 2; if (d < m) { m = d; k = i; } } return [k, Math.sqrt(m) * 2.5]; };
  D.tiempos = (nudo, inicio = 0) => {
    dist.fill(1e9); dist[nudo] = inicio; let n = 1; monto[0] = nudo; llave[0] = inicio;
    while (n) {
      const u = monto[0], k = llave[0]; n--; if (n) { const v = monto[n], w = llave[n]; let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && llave[c + 1] < llave[c]) c++; if (llave[c] >= w) break; monto[i] = monto[c]; llave[i] = llave[c]; i = c; } monto[i] = v; llave[i] = w; }
      if (k > dist[u]) continue;
      for (let e = ini[u]; e < ini[u + 1]; e++) { const v = vec[e], d = k + cos[e]; if (d < dist[v]) { dist[v] = d; let i = n++; while (i) { const q = (i - 1) >> 1; if (llave[q] <= d) break; monto[i] = monto[q]; llave[i] = llave[q]; i = q; } monto[i] = v; llave[i] = d; } }
    }
    return dist;
  };
  // Cuánta gente vive a cada minuto, de 0 a 45.
  D.alcance = () => {
    const pob = new Float64Array(46), hog = new Float64Array(46), alq = new Float64Array(46), con = new Float64Array(46);
    for (let i = 0; i < M; i++) { if (D.lejos[i]) continue; const t = Math.min(45, Math.floor((dist[D.nudo[i]] + D.acc[i]) / 60)); pob[t] += D.pob[i]; hog[t] += D.hog[i]; const a = J.alq[D.hex[i]]; if (a != null) { alq[t] += D.hog[i] * a / 100; con[t] += D.hog[i]; } }
    for (const v of [pob, hog, alq, con]) for (let t = 1; t < 46; t++) v[t] += v[t - 1];
    return { pob, hog, pctAlq: Array.from(alq, (x, t) => con[t] ? x / con[t] * 100 : null) };
  };
  return D;
}

export function montar(lienzo, D, { rotulos, alCambiar } = {}) {
  const S = escena(lienzo, { fondo: FONDO, suelo: SUELO }); if (!S) return null;
  const { J, M, E } = D, man = S.capa(M), via = S.capa(E, true), pin = S.capa(2), cam = S.cam, est = { modo: 'tiempo', min: 20, x: 0, z: 0 };
  const alto = new Float32Array(M), t = new Float32Array(M), tv = new Float32Array(E), ta = new Float32Array(M).fill(99), tva = new Float32Array(E).fill(99);
  for (let i = 0; i < M; i++) {
    const s = D.lado[i] / 100 * .84; alto[i] = .12 + (J.den[D.hex[i]] || 0) / 1000 * .62;
    man.pos.set([D.x[i] / 40, 0, -D.y[i] / 40], i * 3); man.tam.set([s, .1, s, -D.ang[i] / 255 * Math.PI / 2], i * 4);
  }
  for (let i = 0; i < E; i++) {
    const x = D.nx[D.a[i]] / 40, z = -D.ny[D.a[i]] / 40, X = D.nx[D.b[i]] / 40, Z = -D.ny[D.b[i]] / 40, l = Math.hypot(X - x, Z - z);
    via.pos.set([(x + X) / 2, -.05, (z + Z) / 2], i * 3); via.tam.set([l + .12, .06, [.22, .3, .5, .7][D.clase[i]], Math.atan2(Z - z, X - x)], i * 4);
  }
  man.subir('pos', 'tam'); via.subir('pos', 'tam');
  Object.assign(cam, { x: 6, z: -8, dist: 330, giro: .42, alto: .62 }); const meta = { ...cam };
  let subida = quieto ? 1 : 0, nuevo = true;
  const mezcla = (c, i, a, b, k) => { c[i] = a[0] + (b[0] - a[0]) * k; c[i + 1] = a[1] + (b[1] - a[1]) * k; c[i + 2] = a[2] + (b[2] - a[2]) * k; };
  function calcular() {
    const [n, d] = D.cercano(est.x, est.z); est.fuera = d > LIMITE; D.tiempos(n, d * 1.25 / 5);
    for (let i = 0; i < M; i++) t[i] = est.fuera || D.lejos[i] ? 99 : Math.min(99, (D.dist[D.nudo[i]] + D.acc[i]) / 60);
    for (let i = 0; i < E; i++) tv[i] = est.fuera ? 99 : Math.min(99, (D.dist[D.a[i]] + D.dist[D.b[i]]) / 120);
    nuevo = true; alCambiar?.(D.alcance(), est);
  }
  function pintar() {
    const c = man.col, v = via.col, L = est.min;
    if (est.modo === 'tiempo') {
      for (let i = 0; i < M; i++) { const k = ta[i] / L; k >= 1 ? mezcla(c, i * 4, LEJOS, LEJOS, 0) : mezcla(c, i * 4, CERCA, LEJOS, .86 * k * k); }
      for (let i = 0; i < E; i++) { const k = tva[i] / L; k >= 1 ? mezcla(v, i * 4, VIA, VIA, 0) : mezcla(v, i * 4, SOL, VIA, .18 + .82 * k); }
    } else {
      const q = J[est.modo], m = est.modo === 'den' ? 14000 : 60;
      for (let i = 0; i < M; i++) { const x = q[D.hex[i]]; x == null ? mezcla(c, i * 4, VIA, VIA, 0) : mezcla(c, i * 4, LEJOS, HIELO, Math.min(1, x / m)); }
      for (let i = 0; i < E; i++) mezcla(v, i * 4, VIA, VIA, 0);
    }
    man.subir('col'); via.subir('col');
  }
  const et = rotulos ? LUGARES.map(([n, la, lo]) => { const s = document.createElement('span'); s.textContent = n; rotulos.append(s); return [s, ...aXY(la, lo)]; }) : [];
  const api = {
    S, est, cam, meta,
    paso(dt) {
      let sigue = false; const k = quieto ? 1 : 1 - Math.exp(-dt * 7);
      for (const q of ['x', 'z', 'dist', 'giro', 'alto']) { const d = meta[q] - cam[q]; if (Math.abs(d) > 1e-3 * Math.max(1, Math.abs(meta[q]))) { cam[q] += d * k; sigue = true; } else cam[q] = meta[q]; }
      if (subida < 1 || api.sucio) { subida = Math.min(1, subida + dt / 1.6); api.sucio = false; for (let i = 0; i < M; i++) { const r = Math.hypot(man.pos[i * 3], man.pos[i * 3 + 2]) / 260, q = Math.max(0, Math.min(1, subida * 1.9 - r)); man.tam[i * 4 + 1] = .02 + alto[i] * (1 - (1 - q) ** 3); } man.subir('tam'); sigue = subida < 1 || sigue; }
      if (nuevo) { let mx = 0; const f = quieto ? 1 : 1 - Math.exp(-dt * 11); for (let i = 0; i < M; i++) { const d = t[i] - ta[i]; ta[i] += d * f; if (d > mx || -d > mx) mx = Math.abs(d); } for (let i = 0; i < E; i++) tva[i] += (tv[i] - tva[i]) * f; if (mx < .05) nuevo = false; else sigue = true; pintar(); }
      const e = cam.dist * .012; pin.pos.set([est.x, 0, est.z, est.x, e * 5, est.z]); pin.tam.set([e * .28, e * 5, e * .28, .6, e * 1.5, e * 1.5, e * 1.5, .6]); for (const i of [0, 1]) pin.col.set([...SOL, 255], i * 4); pin.subir('pos', 'tam', 'col');
      S.est.niebla = [cam.dist * 1.15, cam.dist * 2.6]; S.dibujar();
      const puestos = []; for (const [s, x, z] of et) { const p = S.aPantalla(x, 1.5, z); const ok = p && p[0] > 8 && p[0] < S.est.W - 8 && p[1] > 60 && p[1] < S.est.Hh && p[2] < cam.dist * 2 && !puestos.some(q => Math.abs(q[1] - p[1]) < 19 && p[0] < q[0] + q[2] + 10 && q[0] < p[0] + s.offsetWidth + 10); if (ok) puestos.push([p[0], p[1], s.offsetWidth]); s.style.transform = ok ? `translate(${p[0].toFixed(1)}px,${p[1].toFixed(1)}px)` : 'translate(-999px,0)'; }
      return sigue;
    },
    mover(x, z) { const r = Math.hypot(x, z), m = 420; if (r > m) { x *= m / r; z *= m / r; } est.x = x; est.z = z; calcular(); },
    modo(m) { est.modo = m; nuevo = true; }, minutos(m) { est.min = m; nuevo = true; }
  };
  return api;
}

const lienzo = $('#ciudad');
if (lienzo && !window.GRABAR) (async () => {
  const D = await cargar(), sal = { gente: $('#gente'), hog: $('#hogares'), alq: $('#alquilan'), curva: $('#curva'), min: $('#min-txt') }; let ult;
  const pinta = () => {
    const f = api.est.fuera; $('#fuera').hidden = !f; for (const e of [$('#pregunta'), sal.gente, sal.curva, document.querySelector('.panel dl')]) e.toggleAttribute('hidden', f); if (f) { for (const k of ['gente', 'hog', 'alq']) sal[k].textContent = 'sin dato'; return; }
    const m = api.est.min, { pob, hog, pctAlq } = ult; sal.gente.textContent = nf(Math.round(pob[m - 1] / 1000) * 1000); sal.hog.textContent = nf(Math.round(hog[m - 1] / 1000) * 1000); sal.alq.textContent = pctAlq[m - 1] == null ? 'sin dato' : nf(pctAlq[m - 1]) + ' %'; for (const e of document.querySelectorAll('[data-min]')) e.textContent = m; $('#minutos').style.setProperty('--p', (m - 5) / 40 * 100 + '%');
    const X = i => Math.max(0, i - 5) / 40 * 300, Y = v => 70 - v / 2.1e6 * 64; sal.curva.innerHTML = `<path class="area" d="M0 70${Array.from(pob, (v, i) => `L${X(Math.min(45, i + 1)).toFixed(1)} ${Y(v).toFixed(1)}`).join('')}V70Z"/><path class="corte" d="M${X(m)} 0V70"/><circle cx="${X(m)}" cy="${Y(pob[m - 1])}" r="4"/>`;
  };
  const api = montar(lienzo, D, { rotulos: $('#rotulos'), alCambiar: a => { ult = a; if (window.CIUDAD) pinta(); } });
  if (!api) { document.documentElement.classList.add('sin-gl'); return; }
  window.CIUDAD = api; const ancho = () => innerWidth > 900; api.meta.dist = api.cam.dist = ancho() ? 330 : 440; if (ancho()) api.cam.ox = -.24; else api.cam.oy = .42;
  const pedir = motorDe(lienzo, dt => api.paso(dt)); api.mover(-13, -14); $('#ciudad-panel').hidden = false; pedir();
  if (!quieto) { api.cam.dist *= 1.9; api.cam.giro -= .5; }
  const en = e => { const r = lienzo.getBoundingClientRect(); return api.S.alSuelo(e.clientX - r.left, e.clientY - r.top); };
  let ag = null, pos2 = 0; const dedos = new Map();
  lienzo.addEventListener('pointerdown', e => { dedos.set(e.pointerId, e); lienzo.setPointerCapture(e.pointerId); ag = { x: e.clientX, y: e.clientY, g: api.meta.giro, a: api.meta.alto, d: api.meta.dist, m: false }; pos2 = 0; });
  lienzo.addEventListener('pointermove', e => {
    if (dedos.has(e.pointerId)) dedos.set(e.pointerId, e);
    if (dedos.size === 2) { const [a, b] = [...dedos.values()], d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); if (pos2) api.meta.dist = Math.max(60, Math.min(800, api.meta.dist * pos2 / d)); pos2 = d; ag && (ag.m = true); }
    else if (ag && dedos.size) { const dx = e.clientX - ag.x, dy = e.clientY - ag.y; if (Math.hypot(dx, dy) > 6) ag.m = true; if (ag.m) { api.meta.giro = ag.g - dx * .006; if (e.pointerType === 'mouse') api.meta.alto = Math.max(.22, Math.min(1.45, ag.a + dy * .005)); } }
    else if (e.pointerType === 'mouse' && api.libre) { const p = en(e); if (p) api.mover(...p); }
    pedir();
  });
  const fin = e => { dedos.delete(e.pointerId); pos2 = 0; if (ag && !ag.m && e.type === 'pointerup') { const p = en(e); if (p) { api.mover(...p); api.libre = false; } } if (!dedos.size) ag = null; pedir(); };
  lienzo.addEventListener('pointerup', fin); lienzo.addEventListener('pointercancel', fin); api.libre = true;
  lienzo.addEventListener('keydown', e => { const p = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, -5], ArrowDown: [0, 5] }[e.key]; if (p) { e.preventDefault(); api.mover(api.est.x + p[0], api.est.z + p[1]); pedir(); } });
  for (const [id, f] of [['#acercar', .7], ['#alejar', 1.43]]) $(id).onclick = () => { api.meta.dist = Math.max(60, Math.min(800, api.meta.dist * f)); if (f < 1) { api.meta.x = api.est.x; api.meta.z = api.est.z; } else { api.meta.x += (6 - api.meta.x) * .4; api.meta.z += (-8 - api.meta.z) * .4; } pedir(); };
  $('#minutos').oninput = e => { api.minutos(+e.target.value); pinta(); pedir(); };
  for (const r of document.querySelectorAll('[name=capa]')) r.onchange = () => { api.modo(r.value); $('#ciudad-panel').dataset.capa = r.value; pedir(); };
})();
