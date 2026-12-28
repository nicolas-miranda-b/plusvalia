// Cálculo de una ubicación con las calles reales. Mismas reglas que plusvalia/ciudad.py y locales.py; no dibuja nada.
const T = { i2: Int16Array, u2: Uint16Array, u4: Uint32Array, i4: Int32Array, u1: Uint8Array }, NADA = 65535, ACCESO_MAX = { auto: 800, pie: 500 };

export async function cargar(raiz = '', leer) {
  leer ||= async f => { const r = await fetch(raiz + f); if (!r.ok) throw Error(f + ' ' + r.status); return r; };
  const [meta, gz] = await Promise.all([leer('datos/calles.json').then(r => r.json()), leer('datos/calles.bin.gz')]);
  const b = await new Response(gz.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return armar(meta, b);
}

export function armar(meta, b) {
  const A = {}; for (const [k, t, n, ini] of meta.arreglos) A[k] = new T[t](b, ini, n);
  const N = A.nx.length, E = A.ea.length, M = A.mx.length, a = new Uint32Array(E), z = new Uint32Array(E);
  for (let i = 0, s = 0; i < E; i++) { s += A.ea[i]; a[i] = s; z[i] = s + A.eb[i]; }
  // Para cada modo, las calles por las que se LLEGA a un nudo: en auto se recorren al revés.
  const red = modo => {
    const auto = modo === 'auto', g = new Uint32Array(N + 1), usa = i => auto ? [A.ef[i] & 2, A.ef[i] & 1] : [A.ef[i] & 4, A.ef[i] & 4];
    for (let i = 0; i < E; i++) { const [p, q] = usa(i); if (p) g[a[i] + 1]++; if (q) g[z[i] + 1]++; }
    for (let i = 0; i < N; i++) g[i + 1] += g[i];
    const v = new Uint32Array(g[N]), w = new Float32Array(g[N]), c = g.slice();
    for (let i = 0; i < E; i++) { const [p, q] = usa(i), t = auto ? A.es[i] / 600 : A.em[i] / 4000 / meta.pie_kmh * 60; if (p) { v[c[a[i]]] = z[i]; w[c[a[i]]++] = t; } if (q) { v[c[z[i]]] = a[i]; w[c[z[i]]++] = t; } }
    return { g, v, w };
  };
  const R = { auto: red('auto'), pie: red('pie') }, dist = new Float32Array(N).fill(Infinity), ph = new Float32Array(1 << 19), pn = new Uint32Array(1 << 19);
  // Cuadrícula para encontrar el nudo más cercano.
  const lado = 100, caja = new Map(); for (let i = 0; i < N; i++) { const k = Math.floor(A.nx[i] / lado) * 4096 + Math.floor(A.ny[i] / lado); (caja.get(k) || caja.set(k, []).get(k)).push(i); }
  const nudo = (x, y, modo) => {
    const bit = modo === 'auto' ? 1 : 2, X = x / 2, Y = y / 2, cx = Math.floor(X / lado), cy = Math.floor(Y / lado); let m = Infinity, j = -1;
    for (let r = 0; r < 14; r++) { for (let u = -r; u <= r; u++) for (let v = -r; v <= r; v++) if (Math.max(Math.abs(u), Math.abs(v)) === r) for (const i of caja.get((cx + u) * 4096 + cy + v) || []) if (A.na[i] & bit) { const d = (A.nx[i] - X) ** 2 + (A.ny[i] - Y) ** 2; if (d < m) { m = d; j = i; } } if (j >= 0 && Math.sqrt(m) <= r * lado) break; }
    return [j, Math.sqrt(m) * 2];
  };
  const entrada = (d, modo) => d > ACCESO_MAX[modo] ? Infinity : d / 1000 / meta.acceso[modo] * 60;
  let tocados = [];
  // Dijkstra desde un punto. Devuelve los nudos alcanzados; los minutos quedan en `dist` hasta la próxima llamada.
  function viajar(x, y, modo, tope) {
    for (const i of tocados) dist[i] = Infinity; tocados = [];
    const [o, d0] = nudo(x, y, modo), t0 = entrada(d0, modo); if (o < 0 || t0 > tope) return tocados;
    const { g, v, w } = R[modo]; let n = 1; ph[0] = t0; pn[0] = o; dist[o] = t0; tocados.push(o);
    while (n) {
      const t = ph[0], i = pn[0]; n--; const ut = ph[n], un = pn[n]; let k = 0;
      for (;;) { let h = 2 * k + 1; if (h >= n) break; if (h + 1 < n && ph[h + 1] < ph[h]) h++; if (ph[h] >= ut) break; ph[k] = ph[h]; pn[k] = pn[h]; k = h; } ph[k] = ut; pn[k] = un;
      if (t > dist[i]) continue;
      for (let e = g[i]; e < g[i + 1]; e++) { const j = v[e], s = t + w[e]; if (s <= tope && s < dist[j]) { if (dist[j] === Infinity) tocados.push(j); dist[j] = s; let q = n++; while (q) { const p = (q - 1) >> 1; if (ph[p] <= s) break; ph[q] = ph[p]; pn[q] = pn[p]; q = p; } ph[q] = s; pn[q] = j; } }
    }
    return tocados;
  }
  // Minutos desde el punto hasta cada manzano ('m') o comercio ('l').
  function minutos(x, y, modo, tope, q = 'm', ya) {
    if (!ya) viajar(x, y, modo, tope);
    const k = modo === 'auto' ? 'a' : 'p', I = A[q + k + 'i'], D = A[q + k + 'd'], px = q === 'm' ? A.mx : A.ux, py = q === 'm' ? A.my : A.uy, r = new Float32Array(I.length).fill(Infinity), ac = meta.acceso[modo];
    for (let i = 0; i < I.length; i++) {
      let t = dist[I[i]] + (D[i] / 4 > ACCESO_MAX[modo] ? Infinity : D[i] / 4000 / ac * 60); const dx = px[i] * 2 - x, dy = py[i] * 2 - y, d = dx * dx + dy * dy;
      if (d < 22500) t = Math.min(t, Math.sqrt(d) / 1000 / ac * 60 + .2); if (t <= tope) r[i] = t;
    }
    return r;
  }
  const hog = i => A.mh[i] === NADA ? 0 : A.mh[i] / 10, per = i => A.mp[i] === NADA ? 0 : A.mp[i] / 10;
  // Lo que hay alrededor de un punto.
  function estudiar(x, y, modo, corte, libre = false) {
    const f = libre && modo === 'auto' ? meta.calle_libre : 1, tope = corte * f; viajar(x, y, modo, tope);
    const nudos = Float32Array.from(dist, d => d / f), tm = minutos(x, y, modo, tope, 'm', true), tl = minutos(x, y, modo, tope, 'l', true), c = new Array(meta.rubros.length).fill(0);
    let hogares = 0, personas = 0, sin = 0, qa = 0, qh = 0, ns = 0, nh = 0, manz = 0;
    for (let i = 0; i < M; i++) if (tm[i] < Infinity) { const h = hog(i); manz++; hogares += h; personas += per(i); if (A.mh[i] === NADA) sin++; if (A.mq[i] !== 255) { qa += A.mq[i] * h; qh += h; } if (A.mn[i]) { ns += A.mn[i] * h; nh += h; } tm[i] /= f; }
    for (let i = 0; i < tl.length; i++) if (tl[i] < Infinity) { c[A.uc[i]]++; tl[i] /= f; }
    return { x, y, modo, corte, nudos, tm, tl, hogares, personas, manzanos: manz, sinDato: sin, alquilan: qh ? qa / qh : null, nivel: nh ? ns / nh : null, comercios: Object.fromEntries(meta.rubros.map((r, i) => [r, c[i]])) };
  }
  const solapar = (p, q) => { let a = 0, b = 0, ab = 0; for (let i = 0; i < M; i++) { const h = hog(i), u = p.tm[i] < Infinity, v = q.tm[i] < Infinity; if (u && v) ab += h; else if (u) a += h; else if (v) b += h; } return { soloA: a, soloB: b, ambos: ab, union: a + b + ab }; };
  // Todos los locales de un rubro y los manzanos de cada uno, en tandas para no trabar la página.
  const mercados = {};
  async function mercado(rubro, avisar) {
    if (mercados[rubro]) return mercados[rubro];
    const { modo, minutos: tope } = meta.ajuste[rubro], c = meta.rubros.indexOf(rubro), idx = []; A.uc.forEach((k, i) => { if (k === c) idx.push(i); });
    const quien = [], donde = [], cuanto = []; let reloj = performance.now();
    for (let j = 0; j < idx.length; j++) {
      const t = minutos(A.ux[idx[j]] * 2, A.uy[idx[j]] * 2, modo, tope); for (let i = 0; i < M; i++) if (t[i] < Infinity) { quien.push(j); donde.push(i); cuanto.push(t[i]); }
      if (performance.now() - reloj > 24) { avisar?.(j / idx.length); await new Promise(r => setTimeout(r)); reloj = performance.now(); }
    }
    // Se ordenan por manzano.
    const g = new Uint32Array(M + 1); for (const i of donde) g[i + 1]++; for (let i = 0; i < M; i++) g[i + 1] += g[i];
    const ts = new Float32Array(donde.length), p = g.slice(); donde.forEach((i, k) => { ts[p[i]++] = cuanto[k]; });
    return mercados[rubro] = { rubro, modo, tope, idx, g, ts };
  }
  // Reparto de Huff para un local nuevo.
  function evaluar(me, x, y, caida = meta.ajuste[me.rubro].caida, corte = me.tope, ya) {
    const { t, l } = ya || { t: minutos(x, y, me.modo, me.tope), l: minutos(x, y, me.modo, me.tope, 'l', true) }; let llegan = 0, eq = 0, cerca = 0, sin = 0;
    for (let i = 0; i < M; i++) if (t[i] <= corte) {
      const h = hog(i); let s = 0, m = Infinity; for (let k = me.g[i]; k < me.g[i + 1]; k++) if (me.ts[k] <= corte) { s += Math.max(me.ts[k], 1) ** -caida; if (me.ts[k] < m) m = me.ts[k]; }
      const w = Math.max(t[i], 1) ** -caida; llegan += h; eq += h * w / (w + s); if (t[i] < m) cerca += h; if (m === Infinity) sin += h;
    }
    let comp = 0; for (const i of me.idx) if (l[i] <= corte) comp++;
    return { llegan, equivalentes: eq, masCercano: cerca, sinNinguno: sin, competidores: comp };
  }
  function comparar(me, p, q) {
    const prep = s => ({ t: minutos(s.x, s.y, me.modo, me.tope), l: minutos(s.x, s.y, me.modo, me.tope, 'l', true) }), P = prep(p), Q = prep(q), filas = [];
    for (const k of meta.caidas) for (const f of [.5, .75, 1]) { const c = Math.round(me.tope * f); filas.push([k, c, evaluar(me, p.x, p.y, k, c, P).equivalentes, evaluar(me, q.x, q.y, k, c, Q).equivalentes]); }
    const g = filas.filter(r => r[2] > r[3]).length, n = filas.length, firme = Math.max(g, n - g) / n;
    return { a: evaluar(me, p.x, p.y, undefined, undefined, P), b: evaluar(me, q.x, q.y, undefined, undefined, Q), gana: g * 2 >= n ? 'A' : 'B', veces: Math.max(g, n - g), n, seSostiene: firme >= .9, filas };
  }
  const aM = (la, lo) => [(lo - meta.origen[1]) * meta.kx, (la - meta.origen[0]) * meta.ky], aGeo = (x, y) => [meta.origen[0] + y / meta.ky, meta.origen[1] + x / meta.kx];
  return { meta, A, a, z, N, E, M, estudiar, solapar, mercado, evaluar, comparar, aM, aGeo, hog, nudo };
}
