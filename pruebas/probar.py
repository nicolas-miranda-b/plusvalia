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
PAGINAS = sorted(p.name for p in RAIZ.glob("*.html"))
ANCHOS = (320, 390, 820, 1440)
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
    lista = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=RAIZ, capture_output=True, text=True, check=True)
    for nombre in filter(None, lista.stdout.split("\0")):
        ruta = RAIZ / nombre
        if ruta.suffix == ".pdf":
            r = subprocess.run(["pdftotext", str(ruta), "-"], capture_output=True, text=True, check=True)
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
        if nombre.startswith("pruebas/"):
            continue
        for correo in re.findall(r"[\w.+-]+@[\w-]+\.[a-z.]+", t):
            comprobar(correo.rstrip(".") == CORREO or nombre.startswith("OFL"), f"{nombre}: correo que no es el de contacto")
        if not nombre.endswith(".svg"):
            for que, patron in PATRONES.items():
                comprobar(not re.search(patron, t), f"{nombre}: parece contener {que}")


# --- Cuentas, escritas aparte del JavaScript


def comparador(meses, gastos, rebaja):
    compra = 86000 * (1 - rebaja / 100)
    a, b = 510 * (12 - meses) - 12 * (70 + gastos), 620 * (12 - meses) - 12 * (110 + gastos)
    return a, b, 100 * a / 73000, 100 * b / (compra + 4000), b / (a / 73000) - 4000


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
    for caso in ((1, 0, 0), (0, 0, 20), (6, 160, 0), (2.5, 45, 7)):
        mover(pagina, vacio=caso[0], gastos=caso[1], ajuste=caso[2])
        a, b, ta, tb, igual = comparador(*caso)
        for i, x, m in (("netoA", a, 0.51), ("netoB", b, 0.51), ("tasaA", ta, 0.0051), ("tasaB", tb, 0.0051)):
            cerca(i, x, m, caso)
        visto = numero(re.search(r"USD ([\d.]+)", pagina.locator("#limite").inner_text())[1])
        comprobar(abs(visto - igual) <= 0.51, f"límite en {caso}: dice {visto}, la cuenta da {igual:.0f}")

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
    pagina.goto(base + "constructoras.html")
    filas = pagina.locator('table[aria-label="Comparación de dos mezclas ficticias"] tr')
    for j, k in enumerate("AB"):
        margen, pct, meses, _ = estudio(k)
        esperado = [sum(MEZCLAS[k][1].values()), round(margen / 1000), round(pct, 1), math.ceil(meses)]
        visto = [numero(filas.nth(i).locator("td").nth(j).inner_text()) for i in range(1, 5)]
        comprobar(visto == esperado, f"constructoras.html, mezcla {k}: {visto} y la cuenta da {esperado}")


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
            p.on("console", lambda m, d=(nombre, ancho): comprobar(m.type not in ("error", "warning"), f"{d}: consola: {m.text}"))
            p.on("pageerror", lambda e, d=(nombre, ancho): comprobar(False, f"{d}: {e}"))
            p.on("request", lambda r, d=(nombre, ancho): comprobar(r.url.startswith((base, "data:")), f"{d}: pedido externo a {r.url}"))
            p.on("response", lambda r, d=(nombre, ancho): comprobar(r.status < 400, f"{d}: {r.status} en {r.url}"))
            p.goto(base + nombre, wait_until="networkidle")
            comprobar(p.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{nombre} se desborda a {ancho} px")
            anchas = p.evaluate("[...document.querySelectorAll('table')].filter(t => t.getBoundingClientRect().width > t.parentElement.clientWidth + 1).length")
            comprobar(not anchas, f"{nombre} a {ancho} px: una tabla se sale de su columna")
            malos = p.evaluate(CONTRASTE)
            comprobar(not malos, f"{nombre} a {ancho} px, poco contraste: {malos[:3]}")
            if ancho == 1440:
                ids[nombre] = set(p.evaluate("[...document.querySelectorAll('[id]')].map(e=>e.id)"))
                enlaces += [(nombre, h) for h in p.evaluate("[...document.querySelectorAll('a')].map(e=>e.getAttribute('href'))")]
                estructura(p, nombre)
            contexto.close()
        # Sin JavaScript se leen los mismos números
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
            comprobar(False, f"{origen}: enlace externo {h}")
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
      sinEtiqueta: [...document.querySelectorAll("input")].filter(e => !e.labels.length).length, form: document.querySelectorAll("form[action]").length,
      ld: [...document.querySelectorAll('script[type="application/ld+json"]')].map(e => e.textContent)}; }""")
    comprobar(20 <= len(d["titulo"]) <= 75, f"{nombre}: título de {len(d['titulo'])} letras")
    comprobar(70 <= len(d["desc"]) <= 165, f"{nombre}: descripción de {len(d['desc'])} letras")
    comprobar(d["lang"] == "es-BO", f"{nombre}: falta el idioma")
    comprobar(d["canon"] == SITIO + ("" if nombre == "index.html" else nombre), f"{nombre}: dirección canónica {d['canon']}")
    comprobar((RAIZ / d["og"].removeprefix(SITIO)).is_file(), f"{nombre}: falta la imagen para compartir")
    comprobar(d["h"].count(1) == 1 and all(b - a <= 1 for a, b in zip(d["h"], d["h"][1:])), f"{nombre}: orden de encabezados {d['h']}")
    comprobar(not d["sinAlt"] and not d["sinEtiqueta"] and not d["form"], f"{nombre}: imagen sin alt, control sin etiqueta o formulario que envía")
    comprobar("ficticio" in p.inner_text("main").lower(), f"{nombre}: no avisa que los datos son ficticios")
    for x in d["ld"]:
        json.loads(x)
    p.keyboard.press("Tab")
    comprobar(p.evaluate("document.activeElement.className") == "saltar", f"{nombre}: el primer Tab no lleva a «Ir al contenido»")
    for _ in range(12):
        p.keyboard.press("Tab")
        comprobar(p.evaluate("getComputedStyle(document.activeElement).outlineStyle") != "none", f"{nombre}: foco sin marca visible")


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
    servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencioso, directory=str(RAIZ)))
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{servidor.server_port}/"
    with sync_playwright() as pw:
        navegador = pw.chromium.launch(executable_path=CHROME)
        paginas(navegador, base)
        movimiento(navegador, base)
        cuentas(navegador.new_page(), base)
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
