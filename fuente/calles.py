"""Prepara la ciudad completa para el navegador: calles con sentido, hogares por manzano y comercios.

    python fuente/calles.py            # necesita el paquete privado «plusvalia» y su ingesta al día

Solo entra lo que tiene permiso de publicación en el catálogo de fuentes: Censo 2024 y OpenStreetMap. Las fichas del
mapa municipal quedan afuera, así que aquí se ven menos farmacias y clínicas que en la herramienta interna.
"""
import gzip, json, math
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

from plusvalia import ciudad as C, locales as L, territorio as T
from plusvalia.ingesta import Ingesta, catalogo
from plusvalia.ingesta.osm_bolivia import CLASES

R = Path(__file__).resolve().parents[1]
LAT0, LON0 = -17.7833, -63.1821
KX, KY = 111_320 * math.cos(math.radians(LAT0)), 110_650
RUBROS = ["farmacia", "supermercado", "restaurante", "banco", "clinica", "hospital", "colegio", "universidad", "mercado", "centro_comercial", "gimnasio", "oficinas", "almacen", "otros_comercios", "parque", "combustible", "transporte", "equipamiento"]
NINGUNO = 65535


def principal():
    cat = catalogo()
    for f in ("osm_bolivia", "censo_hexagonos", "censo_manzanos"): assert cat[f]["permisos"]["publicar"] is True, f
    with Ingesta() as g: z = np.load(g.carpeta("osm_bolivia") / "red.npz"); fecha = g.activa("osm_bolivia")["hasta"]
    c = C.Ciudad.cargar(); mz = c.manzanos; lu = c.lugares[c.lugares["listas"] != "municipio"].reset_index(drop=True)
    ok = ~z["vado"]; a, b, m = z["a"][ok], z["b"][ok], z["metros"][ok].astype(float)
    v = np.array([T.AUTO_KM_H[k] for k in CLASES], float)[z["clase"][ok]]; tope = z["kmh"][ok]
    v = np.where(np.isfinite(tope) & (tope >= 5), np.minimum(v, tope), v); t = np.where(v > 0, m / np.maximum(v, 1e-9) * 3.6, 0)
    au, pi, se, cl = z["auto"][ok], z["pie"][ok], z["sentido"][ok], z["clase"][ok]
    P = np.column_stack([(z["lon"] - LON0) * KX, (z["lat"] - LAT0) * KY]); n = len(P)
    M, U = [np.column_stack([(d["lon"] - LON0) * KX, (d["lat"] - LAT0) * KY]) for d in (mz, lu)]
    cerca = cKDTree(M).query(P)[0] < 900
    ok = cerca[a] & cerca[b]; a, b, m, t, au, pi, se, cl = (x[ok] for x in (a, b, m, t, au, pi, se, cl))
    ida, vue = au & (se >= 0), au & (se <= 0)
    # La parte de la red que se conecta entera, por modo.
    def mayor(A, B, fuerte):
        g = coo_matrix((np.ones(len(A)), (A, B)), (n, n)); _, k = connected_components(g, directed=fuerte, connection="strong"); us = np.zeros(n, bool); us[A] = us[B] = True
        return us & (k == np.bincount(k[us]).argmax())
    pa, pp = mayor(np.r_[a[ida], b[vue]], np.r_[b[ida], a[vue]], True), mayor(a[pi], b[pi], False)
    sirve = {"auto": np.flatnonzero(pa), "pie": np.flatnonzero(pp)}; enlace = {}
    for q, D in (("mz", M), ("lu", U)):
        for mo, s in sirve.items(): d, i = cKDTree(P[s]).query(D); enlace[q, mo] = (s[i], d)
    protegido = np.zeros(n, bool)
    for i, _ in enlace.values(): protegido[i] = True
    # Se funden los nudos por donde solo se sigue de largo.
    ady = [dict() for _ in range(n)]
    def poner(i, j, w):  # w = (metros, segundos, ida, vuelta, pie, clase)
        for x, y, q in ((i, j, w), (j, i, (w[0], w[1], w[3], w[2], w[4], w[5]))):
            r = ady[x].get(y)
            if r is None or q[0] < r[0]: ady[x][y] = q if r is None else (q[0], q[1], q[2] or r[2], q[3] or r[3], q[4] or r[4], min(q[5], r[5]))
    for i, j, *w in zip(a.tolist(), b.tolist(), m.tolist(), t.tolist(), ida.tolist(), vue.tolist(), pi.tolist(), cl.tolist()):
        if i != j: poner(i, j, tuple(w))
    for i in range(n):
        if protegido[i] or len(ady[i]) != 2: continue
        (x, p), (y, q) = ady[i].items()  # i→x, i→y
        if x == y or y in ady[x] or p[4] != q[4] or (p[2], p[3]) != (q[3], q[2]) or p[5] != q[5] or p[0] + q[0] > 1500: continue
        del ady[x][i], ady[y][i]; ady[i] = {}
        poner(x, y, (p[0] + q[0], p[1] + q[1], p[3], p[2], p[4], p[5]))
    vivos = np.array([bool(x) for x in ady]) & (pa | pp)
    # Orden en el espacio (Morton): los vecinos quedan cerca y el archivo comprime mejor.
    e = np.clip((P / 40 + 2048).astype(int), 0, 4095); mor = sum(((e[:, k] >> s) & 1) << (2 * s + k) for k in (0, 1) for s in range(12))
    orden = np.flatnonzero(vivos)[np.argsort(mor[vivos], kind="stable")]; nue = np.full(n, -1); nue[orden] = np.arange(len(orden))
    E = [(nue[i], nue[j], *w) for i in orden.tolist() for j, w in ady[i].items() if nue[j] > nue[i]]  # siempre del número menor al mayor
    E.sort(key=lambda x: (min(x[0], x[1]), max(x[0], x[1]))); E = np.array(E, float); N = P[orden]
    print("nudos", len(N), "tramos", len(E), "de", n, len(a))
    f = lambda k, x: (k, np.asarray(np.round(x)).astype(k))
    A = {"nx": f("<i2", N[:, 0] / 2), "ny": f("<i2", N[:, 1] / 2), "ea": f("<u4", E[:, 0]), "eb": f("<i4", E[:, 1] - E[:, 0]), "em": f("<u2", E[:, 2] * 4), "es": f("<u2", np.minimum(E[:, 3] * 10, 65535)),
         "ef": f("<u1", E[:, 4] + 2 * E[:, 5] + 4 * E[:, 6] + 8 * E[:, 7])}  # ida, vuelta, a pie y clase de calle
    # «ea» va como diferencia con el anterior: casi siempre 0 o 1.
    A["ea"] = f("<u2", np.diff(E[:, 0], prepend=0)); assert np.diff(E[:, 0], prepend=0).min() >= 0
    h = mz["hogares"].to_numpy(); per = mz["poblacion"].to_numpy(); dat = lambda x: np.where(np.isnan(x), NINGUNO, np.minimum(np.nan_to_num(x) * 10, NINGUNO - 1))
    A |= {"mx": f("<i2", M[:, 0] / 2), "my": f("<i2", M[:, 1] / 2), "ml": f("<u2", np.clip(np.sqrt(mz["area_m2"]), 15, 420)), "mh": f("<u2", dat(h)), "mp": f("<u2", dat(per)), "mq": f("<u1", np.nan_to_num(mz["pct_alquiler"].to_numpy(), nan=255)), "mn": f("<u1", np.nan_to_num(mz["nse_quintil"].to_numpy(), nan=0))}
    A |= {"ux": f("<i2", U[:, 0] / 2), "uy": f("<i2", U[:, 1] / 2), "uc": f("<u1", [RUBROS.index(x) for x in lu["categoria"]])}
    for (q, mo), (i, d) in enlace.items(): A[f"{q[0]}{mo[0]}i"] = f("<u4", nue[i]); A[f"{q[0]}{mo[0]}d"] = f("<u2", np.minimum(d * 4, 65534))
    assert (nue[np.concatenate([i for i, _ in enlace.values()])] >= 0).all()
    A["na"] = f("<u1", pa[orden] + 2 * pp[orden])
    cab, cuerpo = [], b""
    for k, (tp, x) in A.items(): cuerpo += b"\0" * (-len(cuerpo) % 4); cab.append([k, tp[1:], len(x), len(cuerpo)]); cuerpo += x.tobytes()
    (R / "datos/calles.bin.gz").write_bytes(gzip.compress(cuerpo, 9, mtime=0))
    cam = json.loads((Path(C.__file__).parents[2] / "casos/recorridos_control.json").read_text("utf-8"))["lugares"]
    from plusvalia.ingesta.osm_bolivia import _simple
    muni = []
    for x in c.limites["municipios"]:
        if x["nivel"] == 8 and any(k in x["nombre"] for k in ("Santa Cruz de la Sierra", "Porongo", "Warnes", "La Guardia", "Cotoca", "El Torno")):
            q = np.array(x["borde"]); muni.append([x["nombre"].removeprefix("Municipio ").split(" (")[0], [round(v, 4) for p in _simple(q[:, 1], q[:, 0], 150) for v in p]])
    meta = {"municipios": muni, "arreglos": cab, "fecha_osm": fecha, "censo": "marzo de 2024", "origen": [LAT0, LON0], "kx": KX, "ky": KY, "rubros": RUBROS, "km_calle": round(float(m.sum()) / 1000), "calle_libre": C.CALLE_LIBRE,
            "acceso": {"auto": c.auto.acceso_km_h, "pie": c.pie.acceso_km_h}, "pie_kmh": T.PIE_KM_H, "ajuste": {k: {"modo": r["modo"], "minutos": r["minutos"], "caida": r["caida"]} for k, r in L.RUBROS.items()}, "caidas": L.CAIDAS,
            "farmacias": c.completitud.get("farmacia") and {k: c.completitud["farmacia"][k] for k in ("lista_1", "lista_2", "distintos", "total_estimado", "rango_95")}, "sitios": {k: v for k, v in cam.items()}}
    (R / "datos/calles.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("crudo", len(cuerpo) / 1e6, "gz", (R / "datos/calles.bin.gz").stat().st_size / 1e6, {k: len(gzip.compress(x.tobytes(), 9)) // 1000 for k, (_, x) in A.items()})
    # Referencia para comprobar el cálculo del navegador contra el de Python, con la misma lista de comercios.
    import dataclasses
    p = dataclasses.replace(c, lugares=lu); ref = []
    for s in ("Sirari", "Plan 3000", "Urubó", "Norte", "Cotoca", "La Guardia"):
        la, lo = cam[s]; x = p.estudiar(la, lo); ref.append({"sitio": s, "lat": la, "lon": lo, "modos": {k: {str(q): {"hogares": w["hogares"], "comercios": sum(w["comercios"].values())} for q, w in y.items()} for k, y in x["modos"].items()}})
    for r in ("farmacia", "supermercado"):
        me = L.Mercado.armar(p, r)
        for x in ref: x[r] = me.evaluar(x["lat"], x["lon"])
    (R / "pruebas/lugares_referencia.json").write_text(json.dumps(ref, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__": principal()
