"""Arma los datos de la página desde fuentes públicas. No se publica: solo lo corre quien mantiene el sitio.

python fuente/preparar.py <censo-h3-bolivia> <vias.json> <mapbiomas municipios.xlsx> <localidades wikidata.json> <departamentos.topo.json> <mapbiomas departamentos.xlsx>
"""
import csv, json, math, re, struct, sys, unicodedata
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

SAL = Path(__file__).resolve().parents[1] / "datos"
LAT0, LON0 = -17.7833, -63.1821  # plaza 24 de Septiembre
KX, KY = 111_320 * math.cos(math.radians(LAT0)), 110_650
# Velocidades supuestas, sin tráfico ni sentidos (km/h). El último tramo, por calles locales, a 18.
VEL = {"trunk": 48, "primary": 36, "secondary": 30, "tertiary": 25}
CLASE = {"trunk": 3, "primary": 2, "secondary": 1, "tertiary": 0}


def ciudad(censo: Path, vias: Path):
    m = list(csv.DictReader(open(censo / "data/manzanos.csv", encoding="utf-8")))
    H = {h["h3"]: h for h in csv.DictReader(open(censo / "outputs/hexagonos.csv", encoding="utf-8"))}
    xy = np.array([[(float(r["lon"]) - LON0) * KX, (float(r["lat"]) - LAT0) * KY] for r in m])
    area = np.array([float(r["area_m2"]) for r in m])
    ids = sorted({r["h3_r8"] for r in m}); ix = {h: i for i, h in enumerate(ids)}
    hexa = np.array([ix[r["h3_r8"]] for r in m])
    # Red: cada punto de las vías es un nudo; los que están a menos de 12 m se funden.
    pts, tr = {}, []
    for v in json.load(open(vias)):
        q = [pts.setdefault((p[0], p[1]), len(pts)) for p in v["puntos"]]
        tr += [(a, b, v["clase"]) for a, b in zip(q, q[1:]) if a != b]
    P = np.array([[(x - LON0) * KX, (y - LAT0) * KY] for x, y in pts])
    par = cKDTree(P).query_pairs(12, output_type="ndarray")
    _, g = connected_components(coo_matrix((np.ones(len(par)), (par[:, 0], par[:, 1])), (len(P),) * 2), directed=False)
    N = np.array([np.bincount(g, P[:, k]) / np.bincount(g) for k in (0, 1)]).T
    E = {}
    for a, b, c in tr:
        a, b = sorted((g[a], g[b]))
        if a != b and (E.get((a, b)) is None or VEL[c] > VEL[E[a, b]]): E[a, b] = c
    ab = np.array(list(E)); cl = [E[k] for k in E]
    _, comp = connected_components(coo_matrix((np.ones(len(ab)), (ab[:, 0], ab[:, 1])), (len(N),) * 2), directed=False)
    may = np.bincount(comp).argmax(); print("nudos", len(N), "tramos", len(ab), "en la red principal", round((comp == may).mean(), 3))
    nue = np.full(len(N), -1); nue[comp == may] = np.arange((comp == may).sum()); N = N[comp == may]
    ok = nue[ab[:, 0]] >= 0; ab = nue[ab[ok]]; cl = [c for c, o in zip(cl, ok) if o]
    seg = np.hypot(*(N[ab[:, 0]] - N[ab[:, 1]]).T) / (np.array([VEL[c] for c in cl]) / 3.6)
    d, nudo = cKDTree(N).query(xy)
    # Giro de cada manzano: el de la vía más cercana, módulo 90 grados.
    mid = (N[ab[:, 0]] + N[ab[:, 1]]) / 2; v = N[ab[:, 1]] - N[ab[:, 0]]; largo = np.hypot(*v.T); s = largo > 25
    ang = (np.arctan2(v[s, 1], v[s, 0]) % (math.pi / 2))[cKDTree(mid[s]).query(xy)[1]]
    o = np.argsort(np.hypot(*xy.T))  # del centro hacia afuera
    f = lambda t, a: np.asarray(np.round(a), dtype=t).tobytes()
    b = b"".join([f("<i2", xy[o, 0] / 2.5), f("<i2", xy[o, 1] / 2.5), f("<u2", np.clip(np.sqrt(area[o]), 20, 420)), f("<u2", hexa[o]), f("<u2", nudo[o]), f("<u2", np.clip(d[o] * 1.25 / (18 / 3.6), 0, 6000)),
                  f("<i2", N[:, 0] / 2.5), f("<i2", N[:, 1] / 2.5), f("<u2", ab[:, 0]), f("<u2", ab[:, 1]), f("<u2", np.clip(seg * 10, 1, 65535)), f("u1", ang[o] / (math.pi / 2) * 255), f("u1", [CLASE[c] for c in cl])])
    assert len(N) < 65536 and np.abs(xy).max() / 2.5 < 32767
    (SAL / "ciudad.bin").write_bytes(b)
    num = lambda h, k, r=0: (lambda x: None if x in ("", None) else (round(float(x), r) if r else round(float(x))))(H.get(h, {}).get(k))
    j = {"manzanos": len(m), "nudos": len(N), "tramos": len(ab), "hexagonos": len(ids),
         "pob": [num(h, "poblacion") for h in ids], "hog": [num(h, "hogares") for h in ids], "den": [num(h, "densidad_hab_km2") for h in ids],
         "alq": [num(h, "pct_alquiler", 1) for h in ids], "alc": [num(h, "pct_alcantarillado", 1) for h in ids], "net": [num(h, "pct_internet", 1) for h in ids]}
    (SAL / "ciudad.json").write_text(json.dumps(j, separators=(",", ":"))); print(len(b), {k: v for k, v in j.items() if isinstance(v, int)}, sum(x or 0 for x in j["pob"]))


def limpio(s): return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode())).strip()


def bolivia(xlsx: Path, topo: Path, dep_xlsx: Path):
    import pandas as pd
    import municipios as base  # cruce de nombres con coordenadas
    m = base.municipios(); Y = base.Y
    t = json.load(open(topo)); esc, tra = t["transform"]["scale"], t["transform"]["translate"]; arcos = []
    for a in t["arcs"]:
        x = y = 0; r = []
        for dx, dy in a: x += dx; y += dy; r.append((x * esc[0] + tra[0], y * esc[1] + tra[1]))
        arcos.append(r)
    dep = {}
    from shapely.geometry import Polygon, Point, MultiPolygon
    from shapely.ops import unary_union
    for g in t["objects"]["bol"]["geometries"]:
        nom = g["properties"]["name"]
        if not nom: continue
        P = []
        for poli in (g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]):
            an = []
            for i in poli[0]: an += (arcos[i] if i >= 0 else arcos[~i][::-1])[1 if an else 0:]
            P.append(Polygon(an).buffer(0))
        dep[nom.replace("El Beni", "Beni")] = unary_union(P)
    print(sorted(dep)); D = ["Santa Cruz", "La Paz", "Cochabamba", "Beni", "Oruro", "Tarija", "Potosí", "Chuquisaca", "Pando"]
    lim = []
    for d in D:
        g = dep[d].simplify(.03); g = max(g.geoms, key=lambda q: q.area) if isinstance(g, MultiPolygon) else g
        lim.append([[round(x, 3), round(y, 3)] for x, y in g.exterior.coords])
    mun, fuera, sinpos = [], 0, 0
    for _, r in m.sort_values("y2025", ascending=False).iterrows():
        d = r.territory_level_2.replace("Potosi", "Potosí"); h = base.buscar(r.territory_level_2, r.territory_level_3); s = [round(r[y]) for y in Y]
        if h and dep[d].buffer(.15).contains(Point(h[3], h[2])): pos = [round(h[3], 3), round(h[2], 3)]
        else: fuera += bool(h); sinpos += s[-1]; pos = None; h and print("lejos:", d, r.territory_level_3, s[-1])
        n = re.sub(r"\s*\(.*?\)", "", r.territory_level_3).replace("Nuestra Señora de La Paz", "La Paz")
        mun.append([n, D.index(d), pos, s])
    x = pd.read_excel(dep_xlsx, sheet_name="pivot_ha"); x = x[x["class"] == 24].set_index("territory_level_2")
    j = {"anios": [1985, 2025], "deps": [{"n": d, "lim": l, "ha": [round(v) for v in x.loc[d, Y]]} for d, l in zip(D, lim)], "mun": mun}
    (SAL / "bolivia.json").write_text(json.dumps(j, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"); print(len(mun), "municipios; fuera de su departamento:", fuera, "ha sin posición:", sinpos, (SAL / "bolivia.json").stat().st_size)


if __name__ == "__main__":
    a = [Path(x) for x in sys.argv[1:]]; ciudad(a[0], a[1]); bolivia(a[2], a[4], a[5])
