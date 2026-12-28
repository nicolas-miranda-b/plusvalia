// Cuarenta años de ciudades: cada cuadrado son 100 hectáreas urbanas (MapBiomas Bolivia, colección 4).
import { motorDe, quieto, nf, $ } from './gl.js';
const C = { agua: '#0b2b45', tierra: '#74132f', tierra2: '#5c0e25', borde: '#a5405b', hielo: '#d5eef0', sol: '#ffd23f', punto: '#c9788d' }, KM = Math.cos(17 * Math.PI / 180), PASO = .088;
// Censos 2012 y 2024 (conteo de población), INE. Mismo orden que los departamentos del archivo.
const GENTE = [[2657762, 3115386], [2719344, 3022566], [1762761, 2005373], [422008, 477441], [494587, 570194], [483518, 534348], [828093, 856419], [581347, 600132], [110436, 130761]];
export async function cargarBolivia(raiz = '') {
  const J = await fetch(raiz + 'datos/bolivia.json').then(r => r.json()), T = J.mun[0][3].length, ocupado = new Map();
  const P = J.deps.map(d => d.lim), dentro = (p, x, y) => { let r = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > y) !== (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) r = !r; return r; };
  const giro = []; for (let i = -26; i <= 26; i++) for (let j = -26; j <= 26; j++) giro.push([i, j, i * i + j * j + Math.sin(i * 12.9 + j * 78.2) * .8]); giro.sort((a, b) => a[2] - b[2]);
  const celdas = []; const puesto = new Uint16Array(J.mun.length), pos = J.mun.map(m => m[2] && [Math.round(m[2][0] * KM / PASO), Math.round(m[2][1] / PASO)]), desde = new Uint16Array(J.mun.length);
  for (let t = 0; t < T; t++) J.mun.forEach((m, k) => {
    if (!pos[k]) return; const n = Math.round(m[3][t] / 100);
    while (puesto[k] < n) { let s = 0; for (let i = desde[k]; i < giro.length; i++) { const x = pos[k][0] + giro[i][0], y = pos[k][1] + giro[i][1], q = x * 4096 + y; if (ocupado.has(q) || !dentro(P[m[1]], x * PASO / KM, y * PASO)) continue; ocupado.set(q, k); celdas.push([x * PASO, y * PASO, t, m[1], k]); desde[k] = i; s = 1; break; } puesto[k]++; if (!s) break; }
  });
  return { J, T, celdas, tot: Array.from({ length: T }, (_, t) => J.deps.reduce((s, d) => s + d.ha[t], 0)) };
}
export function dibujante(lienzo, B, { margen = [24, 24, 24, 24], fondo = C.agua } = {}) {
  const g = lienzo.getContext('2d'), { J, celdas } = B, caja = l => l.reduce((b, [x, y]) => [Math.min(b[0], x * KM), Math.min(b[1], y), Math.max(b[2], x * KM), Math.max(b[3], y)], [1e9, 1e9, -1e9, -1e9]);
  const todo = caja(J.deps.flatMap(d => d.lim)), cajas = J.deps.map(d => caja(d.lim)), v = { b: [...todo], otros: 1 };
  return {
    v, meta: k => k < 0 ? todo : cajas[k],
    pintar(t, dep, w, h, dpr) {
      const W = w * dpr, H = h * dpr; if (lienzo.width !== Math.round(W) || lienzo.height !== Math.round(H)) { lienzo.width = Math.round(W); lienzo.height = Math.round(H); }
      const b = v.b, [a, e, i, o] = margen, s = Math.min((w - e - o) / (b[2] - b[0]), (h - a - i) / (b[3] - b[1])), ox = o + (w - e - o - s * (b[2] - b[0])) / 2, oy = a + (h - a - i - s * (b[3] - b[1])) / 2, X = x => ox + (x - b[0]) * s, Y = y => oy + (b[3] - y) * s;
      g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = fondo; g.fillRect(0, 0, w, h); g.lineJoin = 'round';
      J.deps.forEach((d, k) => { g.globalAlpha = dep < 0 || dep === k ? 1 : v.otros; if (!g.globalAlpha) return; g.beginPath(); d.lim.forEach(([x, y], q) => g[q ? 'lineTo' : 'moveTo'](X(x * KM), Y(y))); g.closePath(); g.fillStyle = dep < 0 || dep === k ? C.tierra : C.tierra2; g.fill(); g.strokeStyle = C.borde; g.lineWidth = dep === k ? 1.6 : .8; g.stroke(); });
      g.globalAlpha = 1; g.fillStyle = C.punto; for (const m of J.mun) if (m[2] && (dep < 0 || m[1] === dep)) g.fillRect(X(m[2][0] * KM) - .8, Y(m[2][1]) - .8, 1.6, 1.6);
      const c = PASO * s, q = Math.max(1, c * .84); for (const f of [0, 1]) { g.fillStyle = f ? C.sol : C.hielo; for (const [x, y, u, k] of celdas) { const d = t - u; if (d < 0 || (d < 1.6 && u > 0) !== !!f) continue; g.globalAlpha = dep < 0 || dep === k ? 1 : .3 * v.otros; if (!g.globalAlpha) continue; const z = u > 0 ? Math.min(1, d * 2.2 + .15) : 1; g.fillRect(X(x) - q * z / 2, Y(y) - q * z / 2, q * z, q * z); } } g.globalAlpha = 1;
      return { X: x => X(x * KM), Y, s };
    }
  };
}
export { C as COLORES, GENTE };

const lienzo = $('#bolivia');
if (lienzo && !window.GRABAR) (async () => {
  const B = await cargarBolivia(), { J, T, tot } = B, D = dibujante(lienzo, B, { margen: [18, 14, 18, 14] }), sel = $('#dep'), an = $('#anio'), est = { t: 0, dep: -1, anda: false, vio: false };
  J.deps.forEach((d, i) => sel.add(new Option(d.n, i)));
  const serie = () => est.dep < 0 ? tot : J.deps[est.dep].ha, nom = () => est.dep < 0 ? 'Bolivia' : J.deps[est.dep].n;
  function lados() {
    const s = serie(), mx = Math.max(...s) * 1.06, X = i => 44 + i / (T - 1) * 330, Y = v => 150 - v / mx * 136, paso = [2e4, 5e4, 1e3, 2e3, 5e3, 1e4].filter(p => mx / p >= 2 && mx / p < 6).sort((a, b) => b - a)[0] || mx / 4;
    let r = ''; for (let v = paso; v < mx; v += paso) r += `<path class="reja" d="M44 ${Y(v)}H374"/><text x="38" y="${Y(v) + 4}" text-anchor="end">${nf(v / 1000)} mil</text>`;
    for (const a of [1985, 1995, 2005, 2015, 2025]) r += `<text x="${X(a - 1985)}" y="168" text-anchor="${a === 1985 ? 'start' : a === 2025 ? 'end' : 'middle'}">${a}</text>`;
    r += `<path class="reja" d="M44 150H374"/><path class="linea" d="M${s.map((v, i) => `${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join('L')}"/><g id="cursor"></g>`; $('#serie').innerHTML = r; est.X = X; est.Y = Y;
    const f = s[T - 1] / s[0], parte = J.deps[est.dep]?.ha[T - 1] / tot[T - 1] * 100;
    $('#relato').textContent = `Entre 1985 y 2025, ${nom()} pasó de ${nf(s[0])} a ${nf(s[T - 1])} hectáreas urbanas: ${nf(f, 1)} veces.` + (est.dep < 0 ? '' : ` Hoy tiene el ${nf(parte)} % de la superficie urbana del país.`);
    const m = J.mun.filter(m => est.dep < 0 || m[1] === est.dep).map(m => [m[0], m[3][T - 1] - m[3][0], m[3][0], m[3][T - 1]]).sort((a, b) => b[1] - a[1]).slice(0, 6), M = m[0][1];
    $('#municipios').innerHTML = m.map(([n, g, a, b]) => `<li><span>${n}</span><i style="--w:${Math.max(1, g / M * 100)}%"></i><b>+${nf(g)}</b></li>`).join('');
    const p = est.dep < 0 ? GENTE.reduce((a, b) => [a[0] + b[0], a[1] + b[1]]) : GENTE[est.dep], dp = (p[1] / p[0] - 1) * 100, dh = (s[39] / s[27] - 1) * 100;
    $('#ritmo').innerHTML = [['Gente', dp], ['Superficie urbana', dh]].map(([n, v]) => `<li><span>${n}</span><i style="--w:${Math.max(1, v / Math.max(dp, dh) * 100)}%"></i><b>+${nf(v)} %</b></li>`).join('');
  }
  function numeros() { const i = Math.min(T - 1, Math.floor(est.t)), s = serie(); $('#anio-txt').textContent = 1985 + i; $('#ha-txt').textContent = nf(s[i]); an.value = i; an.style.setProperty('--p', i / (T - 1) * 100 + '%'); an.setAttribute('aria-valuetext', `${1985 + i}: ${nf(s[i])} hectáreas`); $('#cursor').innerHTML = `<path class="corte" d="M${est.X(i)} 14V150"/><circle cx="${est.X(i)}" cy="${est.Y(s[i])}" r="4.5"/>`; }
  const pedir = motorDe(lienzo, dt => {
    const r = lienzo.getBoundingClientRect(), m = D.meta(est.dep); let sigue = false; const k = quieto ? 1 : 1 - Math.exp(-dt * 6);
    for (let i = 0; i < 4; i++) { const d = m[i] - D.v.b[i]; if (Math.abs(d) > .002) { D.v.b[i] += d * k; sigue = true; } else D.v.b[i] = m[i]; }
    { const q = est.dep < 0 ? 1 : 0, d = q - D.v.otros; if (Math.abs(d) > .01) { D.v.otros += d * k; sigue = true; } else D.v.otros = q; }
    if (est.anda) { est.t = Math.min(T - 1 + 1.7, est.t + dt * 4.2); if (est.t >= T - 1 + 1.7) parar(); sigue = true; }
    D.pintar(est.t, est.dep, r.width, r.height, Math.min(2, devicePixelRatio || 1)); numeros(); return sigue || est.anda;
  });
  const bot = $('#andar'), parar = () => { est.anda = false; bot.textContent = est.t >= T - 1 ? 'Repetir' : 'Reproducir'; }, andar = () => { if (est.t >= T - 1) est.t = 0; est.anda = true; bot.textContent = 'Pausar'; pedir(); };
  bot.onclick = () => est.anda ? parar() : andar(); an.oninput = () => { parar(); est.t = +an.value + (+an.value === T - 1 ? 1.7 : .99); if (+an.value === T - 1) bot.textContent = 'Repetir'; pedir(); };
  sel.onchange = () => { est.dep = +sel.value; lados(); pedir(); };
  lienzo.onclick = e => { if (est.dep >= 0) { est.dep = -1; } else { const r = lienzo.getBoundingClientRect(), c = D.pintar(est.t, est.dep, r.width, r.height, Math.min(2, devicePixelRatio || 1)), x = e.clientX - r.left, y = e.clientY - r.top; est.dep = J.deps.findIndex(d => { let k = false; for (let i = 0, j = d.lim.length - 1; i < d.lim.length; j = i++) { const a = [c.X(d.lim[i][0]), c.Y(d.lim[i][1])], b = [c.X(d.lim[j][0]), c.Y(d.lim[j][1])]; if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) k = !k; } return k; }); } sel.value = est.dep; lados(); pedir(); };
  lados(); if (quieto) { est.t = T + 1; bot.textContent = 'Reproducir'; } pedir();
  $('#tabla-dep').innerHTML = J.deps.map((d, i) => { const p = GENTE[i]; return `<tr><th scope="row">${d.n}</th><td>${nf(d.ha[0])}</td><td>${nf(d.ha[20])}</td><td>${nf(d.ha[40])}</td><td>${nf(d.ha[40] / d.ha[0], 1)}</td><td>${nf(p[1])}</td><td>+${nf((p[1] / p[0] - 1) * 100)} %</td><td>+${nf((d.ha[39] / d.ha[27] - 1) * 100)} %</td></tr>`; }).join('');
  if (!quieto) new IntersectionObserver((e, o) => { if (e[0].isIntersecting && !est.vio) { est.vio = true; o.disconnect(); andar(); } }, { threshold: .45 }).observe(lienzo);
})();
