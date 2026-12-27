"""Pruebas de la página: python pruebas/probar.py

Levanta un servidor local, abre cada página en Chrome y no sale a internet.
PLUSVALIA_CHROME indica otro Chrome. PLUSVALIA_PALABRAS indica un archivo privado, fuera del
repositorio, con una palabra prohibida por línea. No se listan aquí porque este repositorio es público.
"""

import functools
import http.server
import json
import math
import os
import re
import subprocess
import sys
import threading
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
SITIO = "https://nicolas-miranda-b.github.io/plusvalia/"
CORREO = "nicolasmbast@gmail.com"
PAGINAS = sorted(p.name for p in RAIZ.glob("*.html") if p.name != "404.html")  # la 404 se revisa aparte
ANCHOS = (320, 390, 820, 1440)
FUENTES = {"creativecommons.org", "bolivia.mapbiomas.org", "opendatacommons.org", "www.geonames.org"}
CHROME = os.environ.get("PLUSVALIA_CHROME", "/usr/bin/google-chrome")
fallas, omitidas = [], []


def comprobar(condicion, texto):
    if not condicion:
        fallas.append(texto)


# --- Privacidad: revisa todo lo que Git subiría, incluido el texto del PDF


def simple(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))


PATRONES = {
    "teléfono": r"(?<![\w.])(?:\+?591[\s-]?)?[67]\d{3}[\s-]?\d{4}(?![\w.])",
    "coordenada": r"-1[78]\.\d{3,}|-6[23]\.\d{3,}",
    "enlace a un chat o red social": r"wa\.me|chat\.whatsapp|facebook\.com",
    "honorario en bolivianos": r"\b(?:honorarios|precio|tarifa|cuesta|desde)\b[^.<\n]{0,40}\bbs\.?\s?\d",
}


def textos():
    lista = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", check=True)
    for nombre in filter(None, lista.stdout.split("\0")):
        ruta = RAIZ / nombre
        if ruta.suffix == ".pdf":
            r = subprocess.run(["pdftotext", "-enc", "UTF-8", str(ruta), "-"], capture_output=True, text=True, encoding="utf-8", check=True)
            paginas = r.stdout.split("\f")[:-1]
            comprobar(paginas and all("ficticio" in simple(p) for p in paginas), f"{nombre}: una página no dice que es ficticia")
            yield nombre, r.stdout
        elif ruta.suffix in {".html", ".js", ".css", ".md", ".xml", ".txt", ".py", ".svg"} and ruta.exists():
            yield nombre, ruta.read_text(encoding="utf-8")


def privacidad():
    archivo = os.environ.get("PLUSVALIA_PALABRAS")
    palabras = [simple(x.strip()) for x in Path(archivo).read_text(encoding="utf-8").splitlines() if x.strip()] if archivo else []
    if not palabras:
        omitidas.append("lista privada de palabras (falta PLUSVALIA_PALABRAS)")
    for nombre, texto in textos():
        t = simple(texto)
        for i, palabra in enumerate(palabras, 1):
            comprobar(not re.search(rf"(?<!\w){re.escape(palabra)}(?!\w)", t), f"{nombre}: contiene la palabra privada n.º {i}")
        if nombre.startswith(("pruebas/", "fuente/")) or nombre == "js/ciudad.js":  # coordenadas de lugares públicos
            continue
        for correo in re.findall(r"[\w.+-]+@[\w-]+\.[a-z.]+", t):
            comprobar(correo.rstrip(".") == CORREO or nombre.startswith("OFL"), f"{nombre}: correo que no es el de contacto")
        if not nombre.endswith(".svg"):
            for que, patron in PATRONES.items():
                comprobar(not re.search(patron, t), f"{nombre}: parece contener {que}")


# --- Cuentas, escritas aparte del JavaScript


def precio(pide, alquiler, gastos, vacio, retorno, anios, renta):
    """Valor de hoy mes por año, sin la fórmula compacta de la página."""
    r, total = 1 + retorno / 100, 0
    for a in range(1, anios + 1):
        total += (alquiler * (12 - vacio) - 12 * gastos) * 1.02 ** (a - 1) / r**a
    reventa = max(0, (alquiler * (12 - vacio) - 12 * gastos) * 1.02**anios) / (renta / 100)
    return max(0, (total + 0.96 * reventa / r**anios) / 1.04)


def edificio(terreno, pisos, tierra, u):
    """Dinero del edificio a partir de las unidades que muestra la página. Que esas unidades entren se comprueba en ``torre``."""
    ventas = sum(n * m * p for n, m, p in zip(u, (32, 48, 74), (1450, 1350, 1230)))
    fijo = ventas * 0.95 - terreno / 2 * pisos * 720 * 1.14
    meses = max(math.ceil(n / v - 1e-9) if n else 0 for n, v in zip(u, (1.9, 2.4, 1.3)))
    return fijo - terreno * tierra, (fijo - terreno * tierra) / ventas * 100, meses, (fijo - 0.15 * ventas) / terreno


def torre(pagina, base):
    """Las 281.589 combinaciones de la auditoría: ninguna vende metros que no existen, ni en el total ni en un piso."""
    pagina.goto(base + "constructoras.html")
    r = pagina.evaluate("""async () => {
      const { proyecto, TIPO, REGLA, acomodar } = await import(new URL('js/torre.js', location.href)); let n = 0, total = 0, planta = 0, vacias = 0, max = 0, distinto = 0;
      for (let t = 400; t <= 3000; t += 50) for (let f = 3; f <= 25; f++) for (let m = 0; m <= 100; m += 5) for (let d = 0; d <= 100 - m; d += 5) {
        const p = proyecto({ terreno: t, pisos: f, mono: m, dos: d, tierra: 500 }), tope = t * REGLA.ocupa * REGLA.util; n++; let s = 0;
        for (const q of p.porPiso) { const x = q.reduce((a, k, i) => a + k * TIPO[i].m2, 0); s += x; if (x > tope + 1e-6) planta++; }
        if (s > tope * f + 1e-6) total++; if (!p.tot) vacias++; if (p.tot > max) max = p.tot; if (p.n.reduce((a, k) => a + k, 0) !== p.tot) distinto++;
      }
      const c = proyecto({ terreno: 400, pisos: 4, mono: 100, dos: 0, tierra: 225 }), D = acomodar(proyecto({ terreno: 3000, pisos: 25, mono: 100, dos: 0, tierra: 500 })).U.length;
      return { n, total, planta, vacias, max, distinto, c: [c.tot, c.venta, c.pct, c.maxTierra], D }; }""")
    comprobar(r["n"] == 281589, f"se barrieron {r['n']} edificios")
    comprobar(r["total"] == r["planta"] == r["distinto"] == 0, f"edificios que venden de más: {r}")
    comprobar(r["max"] <= 1000 and r["D"] == r["max"], f"el dibujo muestra {r['D']} de {r['max']} unidades")
    comprobar(r["c"][:2] == [20, 928000] and abs(r["c"][2] - 0.1454) < 5e-5 and abs(r["c"][3] - 214.40) < 0.005, f"caso de 400 m² y 4 pisos: {r['c']}")


def extremos(pagina, base):
    """Dos años y una venta: la tasa sale de una ecuación de segundo grado, sin iterar. Y el valor a esa tasa devuelve el precio."""
    pagina.goto(base + "comprar.html")
    for precio_, alquiler, gastos, vacio, renta in ((20000, 1200, 0, 0, 3), (150000, 150, 145, 0, 9), (40000, 600, 50, 1, 4), (90000, 500, 60, 1, 6)):
        a, b = precio_ * 1.04, alquiler * (12 - vacio) - gastos * 12
        c = b * 1.02 + b * 1.02**2 * 0.96 / (renta / 100)
        real = 100 * ((b + math.sqrt(b * b + 4 * a * c)) / (2 * a) - 1)
        e = {"alquiler": alquiler, "gastos": gastos, "vacio": vacio, "renta": renta, "anios": 2, "retorno": 8}
        tasa, vuelta = pagina.evaluate("""async ([e, p]) => { const { retornoDe, precioMaximo } = await import(new URL('js/precio.js', location.href)); const r = retornoDe(e, p); return [r, precioMaximo({ ...e, retorno: r })]; }""", [e, precio_])
        comprobar(abs(tasa - real) < 0.01, f"rendimiento extremo: dice {tasa:.2f} % y la ecuación da {real:.2f} %")
        comprobar(abs(vuelta / precio_ - 1) < 1e-4, f"a la tasa {tasa:.2f} % el valor es {vuelta:.0f} y no {precio_}")


def ubicaciones(pagina, base):
    """El cálculo del navegador contra el de Python, que usa la red sin simplificar, y las cuentas de la tabla entre sí."""
    ref = json.loads((RAIZ / "pruebas/lugares_referencia.json").read_text(encoding="utf-8"))
    pagina.goto(base + "ubicaciones.html")
    pagina.wait_for_function("window.UBICACIONES && document.querySelector('#local tbody').children.length", timeout=90000)
    v = pagina.evaluate("""async ref => { const { L } = window.UBICACIONES, me = { farmacia: await L.mercado('farmacia'), supermercado: await L.mercado('supermercado') };
      return ref.map(s => { const [x, y] = L.aM(s.lat, s.lon), o = {}; for (const m in s.modos) for (const c in s.modos[m]) { const e = L.estudiar(x, y, m, +c); o[m + c] = [e.hogares, Object.values(e.comercios).reduce((a, b) => a + b)]; } for (const r in me) o[r] = L.evaluar(me[r], x, y); return o; }); }""", ref)
    for s, o in zip(ref, v):
        for m, cs in s["modos"].items():
            for c, w in cs.items():
                dif = abs(o[m + c][0] - w["hogares"])
                comprobar(dif <= max(70, 0.05 * w["hogares"]), f"{s['sitio']}, {m} {c} min: el navegador da {o[m + c][0]:.0f} hogares y Python {w['hogares']}")
        for r in ("farmacia", "supermercado"):
            comprobar(abs(o[r]["equivalentes"] - s[r]["hogares_equivalentes"]) <= max(12, 0.05 * s[r]["hogares_equivalentes"]), f"{s['sitio']}, {r}: {o[r]['equivalentes']:.0f} contra {s[r]['hogares_equivalentes']}")
    r = pagina.evaluate("""() => { const { L } = window.UBICACIONES, a = L.estudiar(-1500, 900, 'auto', 10), b = L.estudiar(-900, 700, 'auto', 10), s = L.solapar(a, b), l = L.estudiar(-1500, 900, 'auto', 10, true); return [a.hogares, b.hogares, s.soloA + s.ambos, s.soloB + s.ambos, s.union, l.hogares]; }""")
    comprobar(abs(r[0] - r[2]) < 1 and abs(r[1] - r[3]) < 1 and r[4] <= r[0] + r[1] and r[5] >= r[0], f"el solapamiento no cierra: {r}")
    # Mover un punto y cambiar de rubro actualiza la tabla
    antes = pagina.inner_text("#tabla tbody")
    pagina.select_option("#sitio-a", "Cotoca")
    pagina.wait_for_function("t => document.querySelector('#tabla tbody').innerText !== t", arg=antes)
    pagina.wait_for_function("document.querySelector('#mun-a').textContent === 'Cotoca'")
    comprobar("dos municipios" in pagina.inner_text("#avisos"), "no avisa que son dos municipios")
    pagina.check("[name=modo][value=pie]", force=True)
    pagina.wait_for_function("!document.querySelector('#tabla tbody').innerText.includes('calle libre')")


TIPOS = {"mono": (32, 1650, 210, 9), "1": (46, 1500, 120, 8), "2": (72, 1350, 60, 4), "3": (105, 1250, 40, 1.5)}
MEZCLAS = {"A": (640, {"mono": 50, "1": 30, "2": 7}), "B": (610, {"1": 44, "2": 22}), "C": (590, {"1": 12, "2": 28, "3": 11})}


def estudio(k, precio=0, costo=0, ritmo=0):
    obra, u = MEZCLAS[k]
    ventas = sum(n * TIPOS[t][0] * TIPOS[t][1] for t, n in u.items()) * 0.94 * (1 + precio / 100)
    margen = ventas * 0.96 - 5000 * obra * (1 + costo / 100) * 1.08 - 600000
    meses = max((n + TIPOS[t][2]) / (TIPOS[t][3] * (1 + ritmo / 100)) for t, n in u.items())
    return margen, 100 * margen / ventas, meses, margen + 600000 - 0.15 * ventas


def numero(t):
    return float(re.sub(r"[^\d,−-]", "", t).replace("−", "-").replace(",", "."))


def mover(pagina, **valores):
    for k, v in valores.items():
        pagina.locator("#" + k).evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", v)


def cuentas(pagina, base):
    def leer(i):
        return numero(pagina.locator("#" + i).inner_text())

    def cerca(i, esperado, margen, caso):
        comprobar(abs(leer(i) - esperado) <= margen, f"{i} en {caso}: dice {leer(i)}, la cuenta da {esperado:.2f}")

    pagina.goto(base + "comprar.html")
    nombres = ("pide", "alquiler", "gastos", "vacio", "retorno", "anios", "renta")
    for caso in ((74000, 480, 70, 1, 8, 10, 5.5), (74000, 900, 0, 0, 4, 20, 4), (60000, 300, 200, 4, 12, 5, 8), (150000, 1200, 300, 2.5, 6, 2, 3)):
        mover(pagina, **dict(zip(nombres, caso)))
        m = precio(*caso)
        cerca("maximo", m, 50.1, caso)
        rinde = pagina.locator("#rinde").inner_text()
        if "%" in rinde and numero(rinde.split("%")[0]) < 70:
            comprobar(abs(precio(*caso[:4], numero(rinde.split("%")[0]), *caso[5:]) / caso[0] - 1) < 0.02, f"rendimiento en {caso}: {rinde}")
        comprobar(numero(pagina.locator("#prudente").inner_text()) <= leer("maximo"), f"el precio prudente supera al máximo en {caso}")

    pagina.goto(base + "constructoras.html")
    for caso in ((1200, 11, 35, 20, 500), (600, 5, 0, 100, 900), (3000, 25, 100, 0, 100), (800, 8, 40, 40, 1500), (400, 4, 100, 0, 225)):
        mover(pagina, **dict(zip(("mono", "dos"), (0, 0))))
        mover(pagina, **dict(zip(("terreno", "pisos", "mono", "dos", "tierra"), caso)))
        u = pagina.evaluate("""async ([terreno, pisos, mono, dos, tierra]) => (await import(new URL('js/torre.js', location.href))).proyecto({ terreno, pisos, mono, dos, tierra }).n""", list(caso))
        margen, pct, meses, tierra = edificio(caso[0], caso[1], caso[4], u)
        cerca("unidades", sum(u), 0, caso)
        cerca("pct", pct, 0.051, caso)
        cerca("margen", margen / 1e6, 0.0051, caso)
        cerca("meses", meses, 0, caso)
        if tierra > 0:
            comprobar(abs(numero(pagina.locator("#max-tierra").inner_text().split(" por ")[0]) - tierra) <= 0.51, f"terreno máximo en {caso}")

    pagina.goto(base + "estudio-ejemplo.html")
    for caso in ((0, 0, 0), (-10, 0, 0), (0, 15, 0), (-10, 15, -30), (-20, 30, -50), (10, -5, 30)):
        mover(pagina, precio=caso[0], costo=caso[1], ritmo=caso[2])
        for k in MEZCLAS:
            margen, pct, meses, terreno = estudio(k, *caso)
            cerca("margen" + k, margen / 1000, 0.51, caso)
            cerca("pct" + k, pct, 0.051, caso)
            comprobar(meses - 1e-6 <= leer("meses" + k) < meses + 1, f"meses{k} en {caso}")
            if terreno > 0:
                cerca("terreno" + k, terreno / 1000, 0.51, caso)
            else:
                comprobar(pagina.locator("#terreno" + k).inner_text() == "ninguno", f"terreno{k} en {caso}")
    fijo = pagina.locator('table[aria-label="Margen en situaciones adversas"] tbody tr')
    for i, caso in enumerate(((0, 0), (-10, 0), (0, 15), (-10, 15))):
        for j, k in enumerate(MEZCLAS):
            visto = numero(fijo.nth(i).locator("td").nth(j).inner_text())
            comprobar(abs(visto - estudio(k, *caso)[0] / 1000) <= 0.51, f"tabla de situaciones, fila {i + 1}, mezcla {k}: {visto}")
    oferta = [[numero(t.replace("–", "0")) for t in f.locator("td").all_inner_texts()[2:]] for f in pagina.locator('table[aria-label="Unidades en venta por proyecto"] tbody tr').all()]
    comprobar([sum(c) for c in zip(*oferta[:-1])] == oferta[-1], "la oferta no suma lo que dice el total")
    comprobar(oferta[-1][:4] == [t[2] for t in TIPOS.values()], "la oferta de la tabla no es la que usa la cuenta")

    # Cifras escritas en el texto
    precio_cero = next(x / 10 for x in range(1, 400) if estudio("B", precio=-x / 10)[0] <= 0)
    texto = pagina.locator("main").inner_text()
    comprobar(f"{precio_cero - 0.1:.1f} %".replace(".", ",") in texto, "la baja de precio que deja el margen en cero no es la del texto")
    corte = next(x for x in range(210, 0, -1) if (50 + x) / 9 < estudio("B")[2]) + 1
    comprobar(f"menos de {corte}" in texto, f"el corte de monoambientes es {corte} y el texto dice otra cosa")


def datos():
    """Los archivos de datos contra sí mismos y contra lo que dice el texto."""
    b = json.loads((RAIZ / "datos/bolivia.json").read_text(encoding="utf-8"))
    total = [sum(d["ha"][t] for d in b["deps"]) for t in range(41)]
    comprobar(2.7 < total[40] / total[0] < 3, "la superficie urbana no casi se triplicó")
    comprobar(len(b["deps"]) == 9 and len(b["mun"]) == 336, "faltan departamentos o municipios")
    for i, d in enumerate(b["deps"]):
        suma = sum(m[3][40] for m in b["mun"] if m[1] == i)
        comprobar(abs(suma - d["ha"][40]) < 60, f"{d['n']}: los municipios suman {suma} y el departamento {d['ha'][40]}")
    sin = sum(m[3][40] for m in b["mun"] if not m[2]) / total[40]
    comprobar(0.014 < sin < 0.016, f"sin coordenada: {sin:.3f} y el texto dice 1,5 %")
    c = json.loads((RAIZ / "datos/ciudad.json").read_text(encoding="utf-8"))
    comprobar((c["manzanos"], c["tramos"]) == (35279, 15927), "la cantidad de manzanos o tramos no es la del texto")
    comprobar(sum(x or 0 for x in c["pob"]) == 2060170, "la población no coincide con la del censo por hexágono")


def ciudad(pagina, base):
    """Gente alcanzada desde un punto, con otro algoritmo (Bellman-Ford) sobre los mismos datos."""
    r = pagina.goto(base + "datos.html") and pagina.evaluate("""async () => {
      const { cargar } = await import(new URL('js/ciudad.js', location.href)); const D = await cargar(), r = [];
      for (const [x, z] of [[0, 0], [-13, -14], [120, 60]]) {
        const [n, d] = D.cercano(x, z), a = Array.from(D.tiempos(n, d / 4)), pob = D.alcance().pob, t = new Float64Array(D.N).fill(1e9); t[n] = d / 4;
        for (let s = 1; s;) { s = 0; for (let e = 0; e < D.E; e++) { const w = D.seg[e] / 10, i = D.a[e], j = D.b[e]; if (t[i] + w < t[j] - 1e-9) { t[j] = t[i] + w; s = 1; } if (t[j] + w < t[i] - 1e-9) { t[i] = t[j] + w; s = 1; } } }
        let peor = 0, g = 0; for (let i = 0; i < D.N; i++) peor = Math.max(peor, Math.abs(t[i] - a[i])); for (let i = 0; i < D.M; i++) if ((t[D.nudo[i]] + D.acc[i]) / 60 < 20) g += D.pob[i]; r.push([peor, g, pob[19], pob[45]]);
      } return r; }""")
    for peor, g, pob, todo in r:
        comprobar(peor < 0.5, f"tiempos de viaje: difieren hasta {peor} s")
        comprobar(abs(g - pob) < 200, f"gente a 20 minutos: {pob} y la otra cuenta da {g}")
        comprobar(abs(todo - 2060170) < 50, f"la gente total es {todo}")


# --- Páginas

CONTRASTE = """() => {
  const rgb = s => { const m = s.match(/[\\d.]+/g).map(Number); return m.length < 4 ? [...m, 1] : m; };
  const lum = c => { const [r,g,b] = c.map(v => (v/=255) <= .03928 ? v/12.92 : ((v+.055)/1.055)**2.4); return .2126*r+.7152*g+.0722*b; };
  const malos = [];
  for (const e of document.querySelectorAll("body *")) {
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) || !e.getClientRects().length) continue;
    const s = getComputedStyle(e), svg = e instanceof SVGElement;
    let f = e, fondo;
    while (f && !(fondo = rgb(getComputedStyle(f).backgroundColor))[3]) f = f.parentElement;
    if (e.closest('.encima') && !e.closest('.btn')) fondo = rgb(getComputedStyle(document.querySelector('.ciudad')).backgroundColor), f = e;  // el encabezado va sobre la ciudad
    const [a,b] = [lum(rgb(svg ? s.fill : s.color).slice(0,3)), lum((f ? fondo : [255,255,255]).slice(0,3))].sort((x,y) => y-x);
    const px = parseFloat(s.fontSize), grande = px >= 24 || (px >= 18.66 && s.fontWeight >= 700);
    if ((a+.05)/(b+.05) < (grande ? 3 : 4.5)) malos.push(e.textContent.trim().slice(0,40)+" "+((a+.05)/(b+.05)).toFixed(2));
  }
  return malos; }"""


def paginas(navegador, base):
    ids, enlaces = {}, []
    for nombre in PAGINAS:
        for ancho in ANCHOS:
            contexto = navegador.new_context(viewport={"width": ancho, "height": 900})
            p = contexto.new_page()
            p.on("console", lambda m, d=(nombre, ancho): comprobar(m.type not in ("error", "warning") or "GPU stall" in m.text or "software WebGL" in m.text, f"{d}: consola: {m.text}"))
            p.on("pageerror", lambda e, d=(nombre, ancho): comprobar(False, f"{d}: {e}"))
            p.on("request", lambda r, d=(nombre, ancho): comprobar(r.url.startswith((base, "data:")), f"{d}: pedido externo a {r.url}"))
            p.on("response", lambda r, d=(nombre, ancho): comprobar(r.status < 400, f"{d}: {r.status} en {r.url}"))
            p.goto(base + nombre, wait_until="networkidle")
            comprobar(p.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{nombre} se desborda a {ancho} px")
            anchas = p.evaluate("[...document.querySelectorAll('table')].filter(t => getComputedStyle(t.parentElement).overflowX !== 'auto' && t.getBoundingClientRect().width > t.parentElement.clientWidth + 1).length")
            comprobar(not anchas, f"{nombre} a {ancho} px: una tabla se sale de su columna")
            malos = p.evaluate(CONTRASTE)
            comprobar(not malos, f"{nombre} a {ancho} px, poco contraste: {malos[:3]}")
            if ancho == 1440:
                ids[nombre] = set(p.evaluate("[...document.querySelectorAll('[id]')].map(e=>e.id)"))
                enlaces += [(nombre, h) for h in p.evaluate("[...document.querySelectorAll('a')].map(e=>e.getAttribute('href'))")]
                estructura(p, nombre)
            contexto.close()
        if nombre != "estudio-ejemplo.html":
            continue
        # Sin JavaScript el estudio dice los mismos números
        c1, c2 = navegador.new_context(java_script_enabled=False), navegador.new_context()
        a, b = c1.new_page(), c2.new_page()
        a.goto(base + nombre)
        b.goto(base + nombre)
        for i in ("tbody", "tfoot", "output", "#resultado", "#lectura", "#limite"):
            comprobar(a.locator(i).all_inner_texts() == b.locator(i).all_inner_texts(), f"{nombre}: {i} cambia sin JavaScript")
        c1.close()
        c2.close()
    for origen, h in enlaces:
        u = urlparse(h)
        if u.scheme == "mailto":
            comprobar(u.path == CORREO, f"{origen}: correo distinto en {h}")
        elif u.scheme:
            comprobar(u.hostname in FUENTES and origen == "datos.html", f"{origen}: enlace externo {h}")
        else:
            destino = unquote(u.path) or origen
            comprobar((RAIZ / destino).is_file(), f"{origen}: no existe {h}")
            if u.fragment and destino in ids:
                comprobar(u.fragment in ids[destino], f"{origen}: no existe el ancla {h}")
    mapa = {x.removeprefix(SITIO) or "index.html" for x in re.findall(r"<loc>(.*?)</loc>", (RAIZ / "sitemap.xml").read_text())}
    comprobar(mapa == set(PAGINAS), f"sitemap.xml no coincide con las páginas: {mapa ^ set(PAGINAS)}")


def estructura(p, nombre):
    d = p.evaluate("""() => { const m = s => document.querySelector(s)?.content || document.querySelector(s)?.href || "";
      return {titulo: document.title, lang: document.documentElement.lang, desc: m("meta[name=description]"), canon: m("link[rel=canonical]"), og: m('meta[property="og:image"]'),
      h: [...document.querySelectorAll("h1,h2,h3")].map(e => +e.tagName[1]), sinAlt: document.querySelectorAll("img:not([alt])").length,
      sinEtiqueta: [...document.querySelectorAll("input,select")].filter(e => !e.labels.length).length, form: document.querySelectorAll("form[action]").length,
      ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map(e => e.textContent)}; }""")
    comprobar(20 <= len(d["titulo"]) <= 75, f"{nombre}: título de {len(d['titulo'])} letras")
    comprobar(70 <= len(d["desc"]) <= 165, f"{nombre}: descripción de {len(d['desc'])} letras")
    comprobar(d["lang"] == "es-BO", f"{nombre}: falta el idioma")
    comprobar(d["canon"] == SITIO + ("" if nombre == "index.html" else nombre), f"{nombre}: dirección canónica {d['canon']}")
    comprobar((RAIZ / d["og"].removeprefix(SITIO)).is_file(), f"{nombre}: falta la imagen para compartir")
    comprobar(d["h"].count(1) == 1 and all(b - a <= 1 for a, b in zip(d["h"], d["h"][1:])), f"{nombre}: orden de encabezados {d['h']}")
    comprobar(not d["sinAlt"] and not d["sinEtiqueta"] and not d["form"], f"{nombre}: imagen sin alt, control sin etiqueta o formulario que envía")
    comprobar(nombre in ("index.html", "datos.html", "ubicaciones.html") or "ficticio" in p.inner_text("main").lower(), f"{nombre}: no avisa que los datos son ficticios")
    for x in d["ld"]:
        json.loads(x)
    p.keyboard.press("Tab")
    comprobar(p.evaluate("document.activeElement.className") == "saltar", f"{nombre}: el primer Tab no lleva a «Ir al contenido»")
    for _ in range(12):
        p.keyboard.press("Tab")
        comprobar(p.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none", f"{nombre}: foco sin marca visible")


def perdida():
    t = (RAIZ / "404.html").read_text(encoding="utf-8")
    comprobar(f'<base href="{SITIO}">' in t and "index.html" in t and "404" not in (RAIZ / "sitemap.xml").read_text(), "404.html: falta la dirección base, un camino de vuelta o está en el mapa del sitio")


def movimiento(navegador, base):
    c = navegador.new_context(reduced_motion="reduce")
    p = c.new_page()
    p.goto(base + "index.html")
    comprobar(p.evaluate("getComputedStyle(document.documentElement).scrollBehavior") == "auto", "no respeta la reducción de movimiento")
    c.close()


class Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    privacidad()
    datos()
    perdida()
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencioso, directory=str(RAIZ)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{servidor.server_port}/"
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=CHROME, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        paginas(navegador, base)
        movimiento(navegador, base)
        cuentas(navegador.new_page(), base)
        ciudad(navegador.new_page(), base)
        torre(navegador.new_page(), base)
        extremos(navegador.new_page(), base)
        ubicaciones(navegador.new_page(), base)
        navegador.close()
    servidor.shutdown()
    for x in omitidas:
        print("OMITIDA:", x)
    for x in dict.fromkeys(fallas):
        print("FALLA:", x)
    print(f"{len(PAGINAS)} páginas en {len(ANCHOS)} anchos: {'con fallas' if fallas else 'todo en orden'}")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
