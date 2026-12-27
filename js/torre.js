// Un edificio que se arma según el terreno y la mezcla, y se vende mes a mes. Costos, precios y ritmo de venta ficticios.
import { escena, motorDe, quieto, nf, rgb, $ } from './gl.js';
export const TIPO = [{ n: 'Monoambiente', m2: 32, precio: 1450, mes: 1.9, c: '#ffd23f' }, { n: '1 dormitorio', m2: 48, precio: 1350, mes: 2.4, c: '#d5eef0' }, { n: '2 dormitorios', m2: 74, precio: 1230, mes: 1.3, c: '#4f9fb8' }];
export const REGLA = { ocupa: .5, util: .82, obra: 720, blandos: .14, comercial: .05, margen: .15 };
export function proyecto({ terreno, pisos, mono, dos, tierra }) {
  const uno = Math.max(0, 100 - mono - dos), planta = terreno * REGLA.ocupa, vend = planta * REGLA.util, cuota = [mono, uno, dos].map(x => x / 100), n = cuota.map((q, i) => Math.round(vend * pisos * q / TIPO[i].m2)), tot = n[0] + n[1] + n[2];
  const venta = n.reduce((s, k, i) => s + k * TIPO[i].m2 * TIPO[i].precio, 0), obra = planta * pisos * REGLA.obra, blandos = obra * REGLA.blandos, com = venta * REGLA.comercial, costoTierra = terreno * tierra, margen = venta - obra - blandos - com - costoTierra;
  const meses = Math.max(...n.map((k, i) => k ? Math.ceil(k / TIPO[i].mes) : 0)), maxTierra = (venta * (1 - REGLA.margen) - obra - blandos - com) / terreno;
  return { uno, planta, n, tot, venta, obra, blandos, com, costoTierra, margen, pct: venta ? margen / venta : 0, meses, maxTierra, vendidas: m => n.map((k, i) => Math.min(k, Math.floor(TIPO[i].mes * m))) };
}
// Reparte las unidades por piso, a los dos lados de un pasillo.
export function acomodar(p, pisos) {
  const fondo = Math.min(9.5, Math.sqrt(p.planta) * .42), U = []; const pend = [...p.n]; let a = [0, 0, 0];
  const lista = []; for (let i = 0; i < p.tot; i++) { let k = 0, m = -1; for (let j = 0; j < 3; j++) { const q = p.n[j] ? (p.n[j] * (i + 1) / p.tot - a[j]) : -9; if (q > m) { m = q; k = j; } } a[k]++; lista.push(k); }
  for (let i = 0; i < p.tot; i++) { const f = Math.floor(i * pisos / p.tot), i0 = Math.ceil(f * p.tot / pisos), del = lista.slice(i0, Math.ceil((f + 1) * p.tot / pisos)), j = i - i0, lado = j % 2, w = del.map(k => TIPO[k].m2 / fondo), S = [0, 1].map(l => w.filter((_, q) => q % 2 === l).reduce((x, y) => x + y, 0)), e = S[0] && S[1] ? Math.max(S[0], S[1]) / S[lado] : 1; let x = -S[lado] / 2; for (let q = lado; q < j; q += 2) x += w[q]; U.push({ k: lista[i], x: (x + w[j] / 2) * e, y: f * 3.1 + 4, z: (lado ? 1 : -1) * (fondo / 2 + 1), w: w[j] * e, d: fondo, piso: f }); }
  return { U, fondo, largo: Math.max(...[0].concat(U.map(u => Math.abs(u.x) + u.w / 2))) * 2 };
}
export function montarTorre(lienzo) {
  const S = escena(lienzo, { fondo: '#0b2b45', suelo: '#123a5a', fov: .5, luz: .8 }); if (!S) return null; const MAX = 900, u = S.capa(MAX), extra = S.capa(90), lote = S.capa(1, true), h = new Float32Array(MAX); let N = 0, sitio = null, P = null, mes = 0, t = 0; const vend = new Uint8Array(MAX);
  Object.assign(S.cam, { dist: 190, giro: .7, alto: .36, y: 18, ox: innerWidth > 900 ? -.16 : 0, oy: innerWidth > 900 ? -.02 : .1 }); const meta = { dist: 120, y: 18 };
  return {
    S, armar(p, pisos, terreno) {
      P = p; sitio = acomodar(p, pisos); N = Math.min(MAX, sitio.U.length); const orden = [[], [], []]; sitio.U.forEach((x, i) => orden[x.k].push(i)); sitio.orden = orden;
      const l = Math.sqrt(terreno), H = pisos * 3.1 + 4; lote.pos.set([0, 0, 0]); lote.tam.set([Math.max(l * 1.05, sitio.largo + 6), .02, Math.max(l * .95, sitio.fondo * 2 + 8), 0]); lote.col.set([...rgb('#8c1b3b'), 255]); lote.subir('pos', 'tam', 'col');
      extra.tam.fill(0); extra.pos.fill(0); extra.tam.set([sitio.largo * .92, 4, sitio.fondo * 1.7, 0], 0); extra.tam.set([5, H + 4, 5, 0], 4); for (let i = 0; i < 2; i++) extra.col.set([...rgb('#9fc3cf'), 255], i * 4);
      for (let i = 0; i <= pisos; i++) { extra.pos.set([0, 3.62 + i * 3.1, 0], (2 + i) * 3); extra.tam.set([sitio.largo + 1.6, .32, sitio.fondo * 2 + 3.6, 0], (2 + i) * 4); extra.col.set([232, 244, 246, 255], (2 + i) * 4); }
      // Vecinos: volúmenes bajos, solo para dar escala.
      for (let i = 0, a = l * .85 + 16; i < 60; i++) { const lado = i % 4, q = Math.floor(i / 4) - 7, s = Math.sin(i * 91.7) * .5 + .5, r = a + (i % 3) * 15 + 6, u = q * 15.5, x = lado < 2 ? u : (lado === 2 ? r : -r), z = lado < 2 ? (lado ? r : -r) : u; if (Math.abs(x) < a && Math.abs(z) < a) continue; const j = 29 + i; extra.pos.set([x, 0, z], j * 3); extra.tam.set([12.5, 3.2 + s * 6, 12.5, 0], j * 4); extra.col.set([...rgb(s > .5 ? '#1f5074' : '#1a4667'), 255], j * 4); } extra.subir('pos', 'tam', 'col'); meta.y = H * .46; meta.dist = Math.max(H * 3.9, sitio.largo * 3.9, 115) * (innerWidth > 900 ? 1 : 1.22);
    },
    mes(m) { mes = m; const v = P.vendidas(m); vend.fill(0); sitio.orden.forEach((o, k) => { for (let i = 0; i < v[k]; i++) vend[o[(i * 7919) % o.length] ?? 0] = 1; let c = o.reduce((s, i) => s + vend[i], 0); for (const i of o) { if (c >= v[k]) break; if (!vend[i]) { vend[i] = 1; c++; } } }); },
    paso(dt, gira = true) {
      t += dt; let sigue = false; const k = quieto ? 1 : 1 - Math.exp(-dt * 6); for (const q of ['dist', 'y']) { const d = meta[q] - S.cam[q]; if (Math.abs(d) > .02) { S.cam[q] += d * k; sigue = true; } } if (gira && !quieto) { S.cam.giro += dt * .09; sigue = true; }
      for (let i = 0; i < MAX; i++) { const m = i < N ? 1 : 0, d = m - h[i]; if (Math.abs(d) > .002) { h[i] += d * k; sigue = true; } else h[i] = m; const x = sitio.U[i]; if (!x) { if (h[i] < .01) u.tam.set([0, 0, 0, 0], i * 4); else u.tam[i * 4 + 1] = 2.8 * h[i]; continue; } u.pos.set([x.x, x.y, x.z], i * 3); u.tam.set([x.w - .35, 2.75 * h[i], x.d, 0], i * 4); const c = rgb(TIPO[x.k].c), s = vend[i]; for (let j = 0; j < 3; j++) { const o = s ? c[j] : [44, 92, 124][j], a = u.col[i * 4 + j]; u.col[i * 4 + j] = a + (o - a) * (quieto ? 1 : .3); if (Math.abs(o - a) > 3) sigue = true; } u.col[i * 4 + 3] = 255; }
      u.subir('pos', 'tam', 'col'); S.est.niebla = [S.cam.dist * 1.2, S.cam.dist * 3.2]; S.dibujar(); return sigue;
    }
  };
}
const f = $('#proyecto');
if (f && !window.GRABAR) {
  const C = ['terreno', 'pisos', 'mono', 'dos', 'tierra'], uni = { terreno: v => nf(v) + ' m²', pisos: v => v, mono: v => v + ' %', dos: v => v + ' %', tierra: v => 'USD ' + nf(v) }, T = montarTorre($('#torre')); let P, m = 0, anda = false, rel = 0;
  const pedir = T ? motorDe($('#torre'), dt => { if (anda) { rel += dt * P.meses / 7; if (rel >= P.meses) { rel = P.meses; anda = false; $('#vender').textContent = 'Vender de nuevo'; } poner(Math.floor(rel)); } return T.paso(dt, !agarro) || anda; }) : () => {}; let agarro = null;
  const poner = x => { m = x; T?.mes(m); const v = P.vendidas(m), s = v.reduce((a, b) => a + b, 0), $$ = v.reduce((a, k, i) => a + k * TIPO[i].m2 * TIPO[i].precio, 0); $('#mes').max = P.meses; $('#mes').value = m; $('#mes-v').textContent = `Mes ${m}`; $('#mes').style.setProperty('--p', m / P.meses * 100 + '%'); $('#vend-txt').textContent = `${s} de ${P.tot} unidades vendidas, USD ${nf($$ / 1e6, 1)} millones`; };
  function calcular(ev) {
    const e = Object.fromEntries(C.map(k => [k, +f.elements[k].value])); if (e.mono + e.dos > 100) { if (ev?.target?.name === 'mono') e.dos = 100 - e.mono; else e.mono = 100 - e.dos; f.elements.mono.value = e.mono; f.elements.dos.value = e.dos; }
    for (const k of C) { $(`#${k}-v`).textContent = uni[k](e[k]); const i = f.elements[k]; i.style.setProperty('--p', (i.value - i.min) / (i.max - i.min) * 100 + '%'); }
    P = proyecto(e); $('#uno-v').textContent = P.uno + ' %'; T?.armar(P, e.pisos, e.terreno); anda = false; $('#vender').textContent = 'Vender mes a mes'; poner(ev ? Math.min(P.meses, Math.round(P.meses * .4)) : Math.round(P.meses * .4)); rel = m;
    const mi = x => nf(x / 1e6, 2); $('#pct').textContent = nf(P.pct * 100, 1) + ' %'; $('#pct').dataset.mal = P.pct < REGLA.margen; $('#margen').textContent = 'USD ' + mi(P.margen) + ' millones'; $('#meses').textContent = P.meses; $('#max-tierra').textContent = P.maxTierra > 0 ? 'USD ' + nf(P.maxTierra) + ' por m²' : 'no cierra ni con terreno gratis'; $('#unidades').textContent = P.tot;
    const q = [['Obra', P.obra, 'o'], ['Proyecto y permisos', P.blandos, 'b'], ['Venta', P.com, 'c'], ['Terreno', P.costoTierra, 't'], ['Margen', Math.max(0, P.margen), 'm']], s = Math.max(P.venta, q.reduce((a, x) => a + x[1], 0)); $('#reparto').innerHTML = q.map(([n, v, c]) => `<i class="${c}" style="flex-basis:${v / s * 100}%" title="${n}"></i>`).join(''); $('#reparto-l').innerHTML = q.map(([n, v, c]) => `<li><i class="${c}"></i>${n} <b>${mi(v)}</b></li>`).join('');
    $('#tipos').innerHTML = TIPO.map((x, i) => `<li><i style="background:${x.c}"></i>${x.n} <b>${P.n[i]}</b> <small>${P.n[i] ? Math.ceil(P.n[i] / x.mes) + ' meses' : ''}</small></li>`).join(''); pedir();
  }
  f.addEventListener('input', calcular); f.addEventListener('reset', () => setTimeout(calcular)); $('#mes').oninput = e => { anda = false; $('#vender').textContent = 'Vender mes a mes'; rel = +e.target.value; poner(rel); pedir(); };
  $('#vender').onclick = () => { if (anda) { anda = false; $('#vender').textContent = 'Seguir'; } else { if (rel >= P.meses) rel = 0; if (quieto) { poner(P.meses); rel = P.meses; pedir(); return; } if ($('#vender').textContent !== 'Seguir') rel = 0; anda = true; $('#vender').textContent = 'Pausar'; pedir(); } };
  const L = $('#torre'); L.addEventListener('pointerdown', e => { agarro = [e.clientX, T.S.cam.giro]; L.setPointerCapture(e.pointerId); }); L.addEventListener('pointermove', e => { if (agarro) { T.S.cam.giro = agarro[1] - (e.clientX - agarro[0]) * .008; pedir(); } }); for (const k of ['pointerup', 'pointercancel']) L.addEventListener(k, () => { agarro = null; pedir(); });
  calcular(); if (!T) document.documentElement.classList.add('sin-gl');
}
