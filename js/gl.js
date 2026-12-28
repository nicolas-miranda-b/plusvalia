// Dibuja miles de prismas a la vez con WebGL2, sin librerías. Una unidad son 100 metros.
const VS = `#version 300 es
layout(location=0) in vec3 p; layout(location=1) in vec3 n;
layout(location=2) in vec3 o; layout(location=3) in vec4 s; layout(location=4) in vec4 c;
uniform mat4 m; uniform vec3 ojo; uniform float luz; out vec3 v; out vec3 d;
void main(){
  float a=s.w, k=cos(a), z=sin(a); vec3 q=vec3(p.x*s.x, p.y*s.y, p.z*s.z);
  vec3 w=vec3(q.x*k-q.z*z, q.y, q.x*z+q.z*k)+o; vec3 r=vec3(n.x*k-n.z*z, n.y, n.x*z+n.z*k);
  float l=n.y>.5?1.:(luz+.20*dot(r,normalize(vec3(-.6,0.,.8)))); l*=mix(luz+.2,1.,p.y);
  d=w-ojo; v=c.rgb*l; gl_Position=m*vec4(w,1.);
}`;
const FS = `#version 300 es
precision highp float; in vec3 v; in vec3 d; uniform vec2 niebla; uniform vec3 fondo; out vec4 f; void main(){ f=vec4(mix(v,fondo,smoothstep(niebla.x,niebla.y,length(d))),1.); }`;

const mult = (a, b) => { const r = new Float32Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) r[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return r; };
const resta = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cruz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], punto = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unidad = a => { const l = Math.hypot(...a); return a.map(x => x / l); };
export const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

export function escena(lienzo, { fondo, suelo, fov = .72, luz = .6 }) {
  const gl = lienzo.getContext('webgl2', { antialias: true, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!window.GRABAR });
  if (!gl) return null;
  const pr = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, VS], [gl.FRAGMENT_SHADER, FS]]) { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); gl.attachShader(pr, x); }
  gl.linkProgram(pr); if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return null;
  const U = Object.fromEntries(['m', 'ojo', 'niebla', 'fondo', 'luz'].map(k => [k, gl.getUniformLocation(pr, k)]));
  const cara = (n, q) => q.flatMap(p => [...p, ...n]), A = -.5, B = .5;
  const cubo = new Float32Array([
    ...cara([0, 1, 0], [[A, 1, A], [A, 1, B], [B, 1, B], [A, 1, A], [B, 1, B], [B, 1, A]]),
    ...cara([0, 0, 1], [[A, 0, B], [B, 0, B], [B, 1, B], [A, 0, B], [B, 1, B], [A, 1, B]]), ...cara([0, 0, -1], [[B, 0, A], [A, 0, A], [A, 1, A], [B, 0, A], [A, 1, A], [B, 1, A]]),
    ...cara([1, 0, 0], [[B, 0, B], [B, 0, A], [B, 1, A], [B, 0, B], [B, 1, A], [B, 1, B]]), ...cara([-1, 0, 0], [[A, 0, A], [A, 0, B], [A, 1, B], [A, 0, A], [A, 1, B], [A, 1, A]])]);
  const base = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, base); gl.bufferData(gl.ARRAY_BUFFER, cubo, gl.STATIC_DRAW);
  const F = rgb(fondo).map(x => x / 255), capas = [], cam = { x: 0, y: 0, z: 0, dist: 100, giro: .5, alto: .8 }, est = { niebla: [1e5, 2e5], m: null, inv: null, ojo: [0, 0, 0], W: 1, Hh: 1 };
  // Una capa: posición (x,y,z), tamaño (ancho, alto, fondo, giro) y color de cada prisma.
  function capa(n, plana = false) {
    const c = { n, plana, visible: true, pos: new Float32Array(n * 3), tam: new Float32Array(n * 4), col: new Uint8Array(n * 4).fill(255), vao: gl.createVertexArray(), b: [0, 1, 2].map(() => gl.createBuffer()) };
    gl.bindVertexArray(c.vao); gl.bindBuffer(gl.ARRAY_BUFFER, base);
    for (const i of [0, 1]) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 3, gl.FLOAT, false, 24, i * 12); }
    [['pos', 3, gl.FLOAT, false], ['tam', 4, gl.FLOAT, false], ['col', 4, gl.UNSIGNED_BYTE, true]].forEach(([k, t, f, norm], i) => {
      gl.bindBuffer(gl.ARRAY_BUFFER, c.b[i]); gl.bufferData(gl.ARRAY_BUFFER, c[k], gl.DYNAMIC_DRAW); gl.enableVertexAttribArray(i + 2); gl.vertexAttribPointer(i + 2, t, f, norm, 0, 0); gl.vertexAttribDivisor(i + 2, 1);
    });
    c.subir = (...k) => { for (const q of k) { gl.bindBuffer(gl.ARRAY_BUFFER, c.b[{ pos: 0, tam: 1, col: 2 }[q]]); gl.bufferSubData(gl.ARRAY_BUFFER, 0, c[q]); } };
    capas.push(c); return c;
  }
  const piso = capa(1, true); piso.tam.set([4000, .01, 4000, 0]); piso.pos.set([0, -.06, 0]); piso.col.set([...rgb(suelo), 255]); piso.subir('pos', 'tam', 'col');
  function medir() {
    const r = lienzo.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, r.width < 700 ? 2 : 1.75), w = Math.max(1, Math.round(r.width * d)), h = Math.max(1, Math.round(r.height * d));
    if (lienzo.width !== w || lienzo.height !== h) { lienzo.width = w; lienzo.height = h; } est.W = r.width; est.Hh = r.height;
  }
  function matriz() {
    const s = Math.cos(cam.alto) * cam.dist, ojo = [cam.x + Math.sin(cam.giro) * s, cam.y + Math.sin(cam.alto) * cam.dist, cam.z + Math.cos(cam.giro) * s], z = unidad(resta(ojo, [cam.x, cam.y, cam.z])), x = unidad(cruz([0, 1, 0], z)), y = cruz(z, x);
    const V = new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -punto(x, ojo), -punto(y, ojo), -punto(z, ojo), 1]);
    const f = 1 / Math.tan(fov / 2), n = Math.max(.3, cam.dist * .03), q = cam.dist * 14 + 400, as = est.W / est.Hh, ox = cam.ox || 0, oy = cam.oy || 0;
    est.m = mult(new Float32Array([f / as, 0, 0, 0, 0, f, 0, 0, ox, oy, (q + n) / (n - q), -1, 0, 0, 2 * q * n / (n - q), 0]), V); est.ojo = ojo; est.ejes = { x, y, z, f, as, ox, oy };
  }
  return {
    gl, cam, capa, est,
    dibujar() {
      medir(); matriz(); gl.viewport(0, 0, lienzo.width, lienzo.height); gl.clearColor(...F, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE);
      gl.useProgram(pr); gl.uniformMatrix4fv(U.m, false, est.m); gl.uniform3fv(U.ojo, est.ojo); gl.uniform2fv(U.niebla, est.niebla); gl.uniform3fv(U.fondo, F); gl.uniform1f(U.luz, luz);
      for (const c of capas) if (c.visible) { gl.bindVertexArray(c.vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, c.plana ? 6 : 30, c.n); }
    },
    // De un punto de la pantalla al suelo, y del mundo a la pantalla.
    alSuelo(px, py) {
      if (!est.ejes) return null; const { x, y, z, f, as, ox, oy } = est.ejes, a = (px / est.W * 2 - 1 + ox) * as / f, b = (1 - py / est.Hh * 2 + oy) / f, d = [0, 1, 2].map(i => x[i] * a + y[i] * b - z[i]);
      if (d[1] > -.02) return null; const t = -est.ojo[1] / d[1]; return [est.ojo[0] + d[0] * t, est.ojo[2] + d[2] * t];
    },
    aPantalla(x, y, z) { const m = est.m, w = m[3] * x + m[7] * y + m[11] * z + m[15]; return w <= 0 ? null : [((m[0] * x + m[4] * y + m[8] * z + m[12]) / w * .5 + .5) * est.W, (.5 - (m[1] * x + m[5] * y + m[9] * z + m[13]) / w * .5) * est.Hh, w]; }
  };
}

// Llama a `paso` solo mientras el lienzo se ve y algo cambia: no gasta batería quieto.
export function motorDe(lienzo, paso) {
  let visible = false, pedido = 0, antes = 0;
  const cuadro = t => { pedido = 0; const dt = Math.max(0, Math.min(.05, (t - antes) / 1000 || .016)); antes = t; if (paso(dt, t) && visible) pedir(); };
  const pedir = () => { if (!pedido && visible && !document.hidden) pedido = requestAnimationFrame(cuadro); };
  new IntersectionObserver(e => { visible = e[0].isIntersecting; antes = performance.now(); pedir(); }, { rootMargin: '80px' }).observe(lienzo);
  addEventListener('resize', pedir); document.addEventListener('visibilitychange', pedir);
  return pedir;
}
export const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
export const nf = (n, d = 0) => n.toLocaleString('es-BO', { maximumFractionDigits: d, minimumFractionDigits: d, useGrouping: 'always' });
export const $ = (s, r = document) => r.querySelector(s);
