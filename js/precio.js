// Hasta cuánto pagar: valor de hoy de lo que el departamento deja en alquiler y en una venta futura.
// El precio que pide el vendedor no entra en la cuenta. Datos ficticios; todo se calcula en el navegador.
import { nf, $ } from './gl.js';
export const FIJO = { entrada: .04, venta: .04, sube: .02, n: 4000 };
export function precioMaximo({ alquiler, gastos, vacio, retorno, anios, renta }, sube = FIJO.sube, golpe = 0) {
  let v = -golpe, f = 1, neto = 0; const q = 1 + retorno / 100;
  for (let a = 1; a <= anios + 1; a++) { neto = (alquiler * (12 - vacio) - gastos * 12) * (1 + sube) ** (a - 1); if (a <= anios) { f /= q; v += neto * f; } }
  return Math.max(0, (v + Math.max(0, neto) / (renta / 100) * (1 - FIJO.venta) * f) / (1 + FIJO.entrada));
}
// Tasa anual que hace que los flujos valgan justo ese precio. null: los flujos no devuelven nada. Se busca hasta encerrar la respuesta.
export function retornoDe(e, precio) { let a = -99.99, b = 50; if (precioMaximo({ ...e, retorno: a }) <= precio) return null; while (precioMaximo({ ...e, retorno: b }) > precio) { b *= 2; if (b > 1e6) return Infinity; } for (let i = 0; i < 100; i++) { const m = (a + b) / 2; precioMaximo({ ...e, retorno: m }) > precio ? a = m : b = m; } return a; }
// Los mismos sorteos siempre: al mover un control cambia el supuesto, no la suerte.
let sem = 7; const u = () => { sem = (sem + 0x6D2B79F5) | 0; let t = Math.imul(sem ^ sem >>> 15, 1 | sem); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }, z = () => Math.sqrt(-2 * Math.log(1 - u())) * Math.cos(2 * Math.PI * u());
const S = Array.from({ length: FIJO.n }, () => [z(), u(), z(), z(), u()]);
export function escenarios(e) { return Float64Array.from(S, s => precioMaximo({ ...e, alquiler: e.alquiler * Math.exp(.1 * s[0]), vacio: Math.min(11, Math.max(0, e.vacio + (s[1] - .35) * 2.4)), renta: Math.max(2.5, e.renta + .55 * s[2]) }, FIJO.sube + .012 * s[3], s[4] > .8 ? 2500 : 0)).sort(); }

const f = $('#cuenta');
if (f) {
  const C = ['pide', 'alquiler', 'gastos', 'vacio', 'retorno', 'anios', 'renta'], uni = { pide: v => 'USD ' + nf(v), alquiler: v => 'USD ' + nf(v), gastos: v => 'USD ' + nf(v), vacio: v => nf(v, v % 1 ? 1 : 0) + (v === 1 ? ' mes' : ' meses'), retorno: v => nf(v, v % 1 ? 1 : 0) + ' %', anios: v => v + ' años', renta: v => nf(v, 1) + ' %' };
  const N = { alquiler: ['Alquiler', e => ({ ...e, alquiler: e.alquiler * .9 }), e => ({ ...e, alquiler: e.alquiler * 1.1 }), '±10 %'], vacio: ['Meses vacío', e => ({ ...e, vacio: e.vacio + 1 }), e => ({ ...e, vacio: Math.max(0, e.vacio - 1) }), '±1 mes'], renta: ['Reventa', e => ({ ...e, renta: e.renta + .5 }), e => ({ ...e, renta: e.renta - .5 }), '±0,5 puntos de renta'], retorno: ['Lo que exigís', e => ({ ...e, retorno: e.retorno + 1 }), e => ({ ...e, retorno: Math.max(.1, e.retorno - 1) }), '±1 punto'], gastos: ['Gastos', e => ({ ...e, gastos: e.gastos * 1.2 }), e => ({ ...e, gastos: e.gastos * .8 }), '±20 %'] };
  let antes = null, cuadro = 0;
  function calcular() {
    const e = Object.fromEntries(C.map(k => [k, +f.elements[k].value])); for (const k of C) { $(`#${k}-v`).textContent = uni[k](e[k]); const i = f.elements[k]; i.style.setProperty('--p', (i.value - i.min) / (i.max - i.min) * 100 + '%'); }
    const m = precioMaximo(e), esc = escenarios(e), pru = esc[Math.floor(FIJO.n * .25)], ok = esc.reduce((s, x) => s + (x >= e.pide), 0) / FIJO.n, tir = retornoDe(e, e.pide);
    $('#maximo').textContent = nf(Math.round(m / 100) * 100); $('#prudente').textContent = 'USD ' + nf(Math.round(pru / 100) * 100); $('#rinde').textContent = tir == null ? 'no se recupera nada' : tir === Infinity ? 'fuera del rango calculado' : nf(tir, 1).replace('-', '−') + ' % al año';
    const d = e.pide - m; $('#veredicto').textContent = d > 0 ? `Piden USD ${nf(Math.round(d / 100) * 100)} más de lo que aguanta.` : `Hay USD ${nf(Math.round(-d / 100) * 100)} de margen sobre lo que piden.`; $('#veredicto').dataset.mal = d > 0;
    $('#cuantos').textContent = `En ${nf(ok * 100)} de cada 100 escenarios, pagar lo que piden alcanza tu ${uni.retorno(e.retorno)}.`;
    const X0 = 0, X1 = 160000, K = 64, h = new Float64Array(K); for (const x of esc) h[Math.min(K - 1, Math.floor((x - X0) / (X1 - X0) * K))]++; const de = antes ? [...antes] : h.map(() => 0), t0 = performance.now(), dur = matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 260; cancelAnimationFrame(cuadro);
    const dib = t => { const q = Math.min(1, Math.max(0, (t - t0) / dur)), s = 1 - (1 - q) ** 3, v = h.map((x, i) => de[i] + (x - de[i]) * s), mx = 500, W = 800 / K; antes = v;
      $('#histo').innerHTML = Array.from(v, (n, i) => n < .5 ? '' : `<rect class="${(i + .5) / K * X1 >= e.pide ? 'si' : 'no'}" x="${(i * W + .7).toFixed(1)}" y="${(214 - Math.min(1, n / mx) * 170).toFixed(1)}" width="${(W - 1.4).toFixed(1)}" height="${(Math.min(1, n / mx) * 170).toFixed(1)}"/>`).join('') + `<path class="eje" d="M0 214.5H800"/>` + [0, 40, 80, 120, 160].map(k => `<text x="${k * 5}" y="234" text-anchor="${k ? k === 160 ? 'end' : 'middle' : 'start'}">${k ? 'USD ' + k + ' mil' : '0'}</text>`).join('') + `<path class="pide" d="M${e.pide / 200} 20V214"/><text class="fuerte" x="${e.pide / 200 + (e.pide > 11e4 ? -8 : 8)}" y="30" text-anchor="${e.pide > 11e4 ? 'end' : 'start'}">Piden ${nf(e.pide)}</text>`;
      if (q < 1) cuadro = requestAnimationFrame(dib); }; dib(t0 + (window.GRABAR ? 1e4 : 0)); if (!window.GRABAR) cuadro = requestAnimationFrame(dib);
    const r = Object.values(N).map(([n, a, b, q]) => [n, precioMaximo(a(e)) - m, precioMaximo(b(e)) - m, q]).sort((a, b) => b[2] - b[1] - a[2] + a[1]), R = Math.max(...r.map(x => Math.max(-x[1], x[2])));
    $('#pesa').innerHTML = r.map(([n, a, b, q]) => `<li><span>${n} <small>${q}</small></span><i><u style="--a:${-a / R * 50}%;--b:${b / R * 50}%"></u></i><b>−${nf(-a / 1000, 1)} / +${nf(b / 1000, 1)} mil</b></li>`).join('');
  }
  f.addEventListener('input', calcular); f.addEventListener('reset', () => setTimeout(calcular)); calcular();
}
