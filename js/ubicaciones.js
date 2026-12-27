// Compara dos ubicaciones: mapa con las calles reales y tabla, calculados en el navegador.
import { escena, motorDe, quieto, nf, $, rgb } from './gl.js';
import { cargar } from './lugar.js';

const FONDO = '#4d0b20', SUELO = '#5a1026', MANZANO = rgb('#8b2440'), CALLE = rgb('#6d1a33'), AVENIDA = rgb('#c0637a'), SOL = rgb('#ffd23f'), HIELO = rgb('#a9dbe2'), BLANCO = rgb('#ffffff');
const ANCHO = [.42, .36, .27, .2, .13, .11, .09, .07, .06, .05], NOMBRE = { farmacia: 'una farmacia', supermercado: 'un supermercado', banco: 'una agencia bancaria' }, VARIOS = { farmacia: 'farmacias', supermercado: 'supermercados', banco: 'bancos' };
const PARTIDA = { A: 'Sirari', B: 'Plan 3000' }, q = new URLSearchParams(location.search);
const lienzo = $('#mapa'), S = escena(lienzo, { fondo: FONDO, suelo: SUELO, fov: .6 });
const est = { modo: q.get('modo') === 'pie' ? 'pie' : 'auto', min: { pie: 10, auto: 10 }, rubro: 'supermercado', activo: 'A', P: {}, R: {} };
const L = await cargar().catch(e => { $('#estado').textContent = 'No se pudieron cargar las calles. ' + (typeof DecompressionStream === 'undefined' ? 'Este navegador es muy viejo para abrirlas.' : 'Revisá la conexión y volvé a entrar.'); throw e; });
const { meta, A, M, E } = L;

// --- mapa -------------------------------------------------------------------------------------------------------------
let man, via, pin, com, pedir = () => {}, sucio = true; const cam = S?.cam, ir = { x: 0, z: 0, dist: 210, giro: 0, alto: 1.12 };
if (S) {
  via = S.capa(E, true); man = S.capa(M); com = S.capa(2600); pin = S.capa(4);
  for (let i = 0; i < E; i++) {
    const x = A.nx[L.a[i]] / 50, z = -A.ny[L.a[i]] / 50, X = A.nx[L.z[i]] / 50, Z = -A.ny[L.z[i]] / 50, l = Math.hypot(X - x, Z - z);
    via.pos.set([(x + X) / 2, 0, (z + Z) / 2], i * 3); via.tam.set([l + .06, .05, ANCHO[A.ef[i] >> 3], Math.atan2(Z - z, X - x)], i * 4);
  }
  for (let i = 0; i < M; i++) { const s = A.ml[i] / 100 * .5; man.pos.set([A.mx[i] / 50, 0, -A.my[i] / 50], i * 3); man.tam.set([s, .06 + Math.min(1.6, L.hog(i) / Math.max(.4, s * s) / 75), s, 0], i * 4); }
  via.subir('pos', 'tam'); man.subir('pos', 'tam');
}
const a0 = [], mezcla = (c, i, a, b, k) => { for (let j = 0; j < 3; j++) c[i + j] = a[j] + (b[j] - a[j]) * k; };
function pintar() {
  if (!S) return; const { A: p, B: r } = est.R, c = man.col, v = via.col, T = est.min[est.modo];
  const tono = (o, i, x, y, base) => { const u = x <= T, w = y <= T; u && w ? mezcla(o, i, BLANCO, BLANCO, 0) : u ? mezcla(o, i, SOL, base, .62 * (x / T) ** 2) : w ? mezcla(o, i, HIELO, base, .62 * (y / T) ** 2) : mezcla(o, i, base, base, 0); };
  for (let i = 0; i < M; i++) tono(c, i * 4, p.tm[i], r.tm[i], MANZANO);
  for (let i = 0; i < E; i++) tono(v, i * 4, Math.max(p.nudos[L.a[i]], p.nudos[L.z[i]]), Math.max(r.nudos[L.a[i]], r.nudos[L.z[i]]), (A.ef[i] >> 3) < 3 ? AVENIDA : CALLE);
  const k = meta.rubros.indexOf(est.rubro); let n = 0; for (let i = 0; i < A.uc.length && n < 2600; i++) if (A.uc[i] === k) { com.pos.set([A.ux[i] / 50, 0, -A.uy[i] / 50], n * 3); com.tam.set([.34, 2.3, .34, .78], n * 4); com.col.set([11, 43, 69, 255], n * 4); n++; }
  com.tam.fill(0, n * 4); man.subir('col'); via.subir('col'); com.subir('pos', 'tam', 'col'); sucio = true; pedir();
}
const letras = Object.fromEntries(['A', 'B'].map(k => { const s = document.createElement('span'); s.className = 'letra ' + k; s.textContent = k; $('#letras')?.append(s); return [k, s]; }));
function paso(dt) {
  let sigue = false; const k = quieto ? 1 : 1 - Math.exp(-dt * 8);
  for (const e of ['x', 'z', 'dist', 'giro', 'alto']) { const d = ir[e] - cam[e]; if (Math.abs(d) > 2e-3 * Math.max(1, Math.abs(ir[e]))) { cam[e] += d * k; sigue = true; } else cam[e] = ir[e]; }
  const e = Math.max(.5, cam.dist * .011); ['A', 'B'].forEach((n, i) => { const p = est.P[n], x = p.x / 100, z = -p.y / 100; pin.pos.set([x, 0, z, x, e * 4, z], i * 6); pin.tam.set([e * .24, e * 4, e * .24, .6, e * 1.5, e * 1.5, e * 1.5, .6], i * 8); for (const j of [0, 1]) pin.col.set([...(n === 'A' ? SOL : HIELO), 255], (i * 2 + j) * 4); });
  pin.subir('pos', 'tam', 'col'); S.est.niebla = [cam.dist * 2.4, cam.dist * 5]; S.dibujar();
  for (const n of ['A', 'B']) { const p = est.P[n], s = S.aPantalla(p.x / 100, e * 6.6, -p.y / 100); letras[n].style.transform = s ? `translate(${s[0].toFixed(1)}px,${s[1].toFixed(1)}px)` : 'translate(-99px,0)'; }
  sucio = false; return sigue;
}

// --- cálculo y tabla --------------------------------------------------------------------------------------------------
const redondo = n => n >= 10000 ? nf(Math.round(n / 100) * 100) : n >= 1000 ? nf(Math.round(n / 10) * 10) : nf(Math.round(n)), osm = `OpenStreetMap, ${meta.fecha_osm.split('-').reverse().join('/')}. Lo que falta en el mapa puede existir en la calle.`, censo = `Censo 2024 (INE) por hexágono de 74 hectáreas, repartido entre sus manzanos según la superficie. El reparto es una estimación propia.`;
const municipio = p => { const [la, lo] = L.aGeo(p.x, p.y); for (const [n, b] of meta.municipios) { let d = false; for (let i = 0, j = b.length - 2; i < b.length; j = i, i += 2) if ((b[i + 1] > la) !== (b[j + 1] > la) && lo < (b[j] - b[i]) * (la - b[i + 1]) / (b[j + 1] - b[i + 1]) + b[i]) d = !d; if (d) return n; } return 'fuera del área'; };
function fila(t, a, b, fuente, f = redondo, tope) {
  const m = tope || Math.max(a ?? 0, b ?? 0, 1e-9), v = (x, k) => x == null ? '<td class="vacio">sin dato</td>' : `<td class="${k}" style="--v:${(x / m * 100).toFixed(1)}%"><b>${f(x)}</b></td>`;
  return `<tr>${v(a, 'a')}<th scope="row"><details><summary>${t}</summary><p>${fuente}</p></details></th>${v(b, 'b')}</tr>`;
}
let turno = 0;
async function calcular() {
  const yo = ++turno, T = est.min[est.modo]; for (const n of ['A', 'B']) est.R[n] = L.estudiar(est.P[n].x, est.P[n].y, est.modo, T); pintar();
  const { A: a, B: b } = est.R, s = L.solapar(a, b), pc = x => nf(x) + ' %', como = est.modo === 'pie' ? 'a pie, a 4,8 km/h por calles y sendas' : 'en auto, con velocidades supuestas y sentidos de circulación; nadie midió el tráfico';
  let h = fila('Hogares que llegan', a.hogares, b.hogares, `${censo} Tiempo ${como}.`);
  if (est.modo === 'auto') { const l = ['A', 'B'].map(n => L.estudiar(est.P[n].x, est.P[n].y, 'auto', T, true).hogares); h += fila('Con la calle libre', ...l, `Las mismas calles, ${nf(meta.calle_libre, 2)} veces más rápido: es lo que supone un motor de rutas común sin tráfico. La verdad está entre las dos filas.`); }
  h += fila('Solo de ese lado', s.soloA, s.soloB, `Hogares que alcanzan uno de los puntos y no el otro. ${s.ambos ? `Otros ${redondo(s.ambos)} alcanzan los dos y se cuentan una sola vez.` : 'Ningún hogar alcanza los dos.'}`);
  h += fila('Alquilan su vivienda', a.alquilan, b.alquilan, censo, pc, 60) + fila('Nivel de vivienda y servicios, de 1 a 5', a.nivel, b.nivel, 'Índice propio con cinco indicadores del Censo 2024. No es ingreso.', x => nf(x, 1), 5);
  for (const [t, ks] of [['Farmacias', ['farmacia']], ['Supermercados y mercados', ['supermercado', 'mercado']], ['Restaurantes y cafés', ['restaurante']], ['Bancos', ['banco']], ['Salud', ['clinica', 'hospital']], ['Colegios y universidades', ['colegio', 'universidad']], ['Otros comercios', ['almacen', 'otros_comercios', 'centro_comercial', 'gimnasio']]]) { const n = r => ks.reduce((x, k) => x + r.comercios[k], 0); h += fila(t, n(a), n(b), osm); }
  $('#tabla tbody').innerHTML = h; $('#mun-a').textContent = municipio(est.P.A); $('#mun-b').textContent = municipio(est.P.B);
  const av = []; if (municipio(est.P.A) !== municipio(est.P.B)) av.push(`Son dos municipios: la norma de construcción y los impuestos se miran por separado.`);
  for (const [n, r] of [['A', a], ['B', b]]) if (r.sinDato) av.push(`En ${n}, ${r.sinDato} de ${r.manzanos} manzanos no tienen dato porque el INE los reserva.`);
  const d = r => Object.values(r.comercios).reduce((x, y) => x + y, 0) / Math.max(1, r.hogares), x = d(a), y = d(b); if (Math.min(x, y) > 0 && Math.max(x, y) / Math.min(x, y) > 4 && Math.min(a.hogares, b.hogares) > 150) av.push(`Alrededor de ${x > y ? 'A' : 'B'} hay ${nf(Math.max(x, y) / Math.min(x, y))} veces más lugares mapeados por hogar. Parte puede ser que del otro lado haya menos gente cargando el mapa.`);
  $('#avisos').innerHTML = av.map(x => `<li>${x}</li>`).join(''); location.hash || history.replaceState(null, '', '?' + new URLSearchParams({ a: L.aGeo(est.P.A.x, est.P.A.y).map(v => v.toFixed(5)).join(','), b: L.aGeo(est.P.B.x, est.P.B.y).map(v => v.toFixed(5)).join(','), modo: est.modo }));
  const v = $('#veredicto'), me = await L.mercado(est.rubro, p => { if (yo === turno) v.textContent = `Midiendo cada competidor: ${nf(p * 100)} %`; }); if (yo !== turno) return;
  const c = L.comparar(me, est.P.A, est.P.B), g = c.gana, u = NOMBRE[est.rubro], aj = meta.ajuste[est.rubro], F = meta.farmacias, w = g === 'A' ? c.a : c.b, o = g === 'A' ? c.b : c.a;
  v.innerHTML = c.a.llegan + c.b.llegan === 0 ? 'No llega ningún hogar a estos puntos.' : c.seSostiene ? `Para ${u}, <b>${g} queda mejor</b> en ${c.veces} de ${c.n} combinaciones de supuestos.` : `Para ${u} no hay ganador claro: ${g} queda mejor solo en ${c.veces} de ${c.n} combinaciones de supuestos.`;
  $('#local tbody').innerHTML = fila('Hogares equivalentes', c.a.equivalentes, c.b.equivalentes, `Cada hogar se divide entre los ${VARIOS[est.rubro]} que tiene cerca, más para el más próximo (reparto de Huff). Radio: ${aj.minutos} minutos ${aj.modo === 'pie' ? 'a pie' : 'en auto'}. No es venta: falta ticket, frecuencia y surtido.`) + fila('Sería el más cercano', c.a.masCercano, c.b.masCercano, 'Hogares que hoy tienen más lejos cualquier otro del mismo rubro que figure en el mapa.') + fila('Hoy no tienen ninguno', c.a.sinNinguno, c.b.sinNinguno, `Hogares sin ${VARIOS[est.rubro]} mapeados dentro del radio.`) + fila('Competidores en el radio', c.a.competidores, c.b.competidores, osm);
  $('#local-nota').textContent = est.rubro === 'farmacia' && F ? `En la ciudad hay ${F.lista_1} farmacias en el mapa abierto. Cruzándolo con otra lista estimo entre ${nf(F.rango_95[0])} y ${nf(F.rango_95[1])}. Antes de alquilar un local, hay que caminar la zona.` : 'Antes de alquilar un local hay que contar peatones frente a la puerta y revisar estacionamiento, frente y visibilidad.';
}

// --- controles --------------------------------------------------------------------------------------------------------
const punto = t => { const v = (t || '').split(',').map(Number); return v.length === 2 && v.every(Number.isFinite) && Math.abs(v[0] + 17.78) < .6 && Math.abs(v[1] + 63.18) < .6 ? v : null; }, poner = (n, x, y) => { est.P[n] = { x, y }; };
for (const n of ['A', 'B']) {
  const s = $('#sitio-' + n.toLowerCase()); s.innerHTML = '<option value="">Punto elegido en el mapa</option>' + Object.keys(meta.sitios).sort((x, y) => x.localeCompare(y, 'es')).map(k => `<option>${k}</option>`).join('');
  const g = punto(q.get(n.toLowerCase())); if (g) poner(n, ...L.aM(...g)); else { s.value = PARTIDA[n]; poner(n, ...L.aM(...meta.sitios[PARTIDA[n]])); }
  s.addEventListener('change', () => { if (!s.value) return; poner(n, ...L.aM(...meta.sitios[s.value])); activar(n); encuadrar(); calcular(); });
  $('#mover-' + n.toLowerCase()).addEventListener('click', () => activar(n));
}
const activar = n => { est.activo = n; for (const k of ['A', 'B']) $('#mover-' + k.toLowerCase()).setAttribute('aria-pressed', k === n); };
function encuadrar() { const { A: a, B: b } = est.P, dx = Math.abs(a.x - b.x) / 100, dy = Math.abs(a.y - b.y) / 100; ir.x = (a.x + b.x) / 200; ir.z = -(a.y + b.y) / 200; ir.dist = Math.max(70, Math.min(620, Math.max(dy * 1.75, dx * 1.75 * (S ? S.est.Hh / S.est.W : 1)) + 62)); pedir(); }
const rango = $('#minutos'), minutos = () => { const [a, b] = est.modo === 'pie' ? [3, 20] : [3, 25]; rango.min = a; rango.max = b; rango.value = est.min[est.modo]; rango.style.setProperty('--p', (est.min[est.modo] - a) / (b - a) * 100 + '%'); $('#minutos-v').textContent = est.min[est.modo] + ' min'; };
let espera; const luego = () => { cancelAnimationFrame(espera); espera = requestAnimationFrame(calcular); };
rango.addEventListener('input', () => { est.min[est.modo] = +rango.value; minutos(); luego(); });
for (const r of document.querySelectorAll('[name=modo]')) { r.checked = r.value === est.modo; r.addEventListener('change', () => { est.modo = r.value; minutos(); calcular(); }); }
$('#rubro').addEventListener('change', e => { est.rubro = e.target.value; calcular(); });
if (S) {
  Object.assign(cam, ir); pedir = motorDe(lienzo, paso); const en = e => { const r = lienzo.getBoundingClientRect(); return S.alSuelo(e.clientX - r.left, e.clientY - r.top); }; let ag = null, sep = 0; const dedos = new Map();
  const zoom = f => { ir.dist = Math.max(14, Math.min(800, ir.dist * f)); pedir(); };
  lienzo.addEventListener('pointerdown', e => { dedos.set(e.pointerId, e); lienzo.setPointerCapture(e.pointerId); const p = en(e); if (!p) return; const cerca = ['A', 'B'].map(n => [n, Math.hypot(est.P[n].x / 100 - p[0], -est.P[n].y / 100 - p[1])]).sort((a, b) => a[1] - b[1])[0]; ag = { x: e.clientX, y: e.clientY, p, c: [ir.x, ir.z], m: false, pin: cerca[1] < cam.dist * .05 ? cerca[0] : null }; if (ag.pin) activar(ag.pin); sep = 0; });
  lienzo.addEventListener('pointermove', e => {
    if (!dedos.has(e.pointerId)) return; dedos.set(e.pointerId, e);
    if (dedos.size === 2) { const [a, b] = [...dedos.values()], d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); if (sep) zoom(sep / d); sep = d; if (ag) { ag.m = true; ag.pin = null; } return; }
    if (!ag) return; if (Math.hypot(e.clientX - ag.x, e.clientY - ag.y) > 6) ag.m = true; if (!ag.m) return; const p = en(e); if (!p) return;
    if (ag.pin) { poner(ag.pin, p[0] * 100, -p[1] * 100); $('#sitio-' + ag.pin.toLowerCase()).value = ''; luego(); } else { ir.x = cam.x += ag.p[0] - p[0]; ir.z = cam.z += ag.p[1] - p[1]; S.dibujar(); pedir(); }
  });
  const fin = e => { dedos.delete(e.pointerId); sep = 0; if (ag && !ag.m && e.type === 'pointerup') { const p = en(e); if (p) { poner(est.activo, p[0] * 100, -p[1] * 100); $('#sitio-' + est.activo.toLowerCase()).value = ''; calcular(); } } if (!dedos.size) ag = null; };
  lienzo.addEventListener('pointerup', fin); lienzo.addEventListener('pointercancel', fin);
  lienzo.addEventListener('wheel', e => { if (!e.ctrlKey && !lienzo.matches(':focus')) return; e.preventDefault(); zoom(1 + Math.sign(e.deltaY) * .14); }, { passive: false });
  lienzo.addEventListener('keydown', e => { const d = { ArrowLeft: [-100, 0], ArrowRight: [100, 0], ArrowUp: [0, 100], ArrowDown: [0, -100] }[e.key]; if (d) { e.preventDefault(); const p = est.P[est.activo]; poner(est.activo, p.x + d[0], p.y + d[1]); $('#sitio-' + est.activo.toLowerCase()).value = ''; luego(); } else if (e.key === '+' || e.key === '-') zoom(e.key === '+' ? .8 : 1.25); });
  $('#acercar').addEventListener('click', () => zoom(.7)); $('#alejar').addEventListener('click', () => zoom(1.4)); $('#dos').addEventListener('click', encuadrar);
} else document.documentElement.classList.add('sin-gl');
activar('A'); minutos(); $('#estado').hidden = true; $('#comparador').hidden = false; if (S) { S.dibujar(); encuadrar(); if (!quieto) cam.dist = ir.dist * 1.6; } calcular(); window.UBICACIONES = { est, L, calcular, poner, ir, cam, encuadrar };
