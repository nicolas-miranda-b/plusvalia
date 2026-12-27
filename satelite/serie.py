"""Un compuesto limpio por año (mediana de la época seca) con Landsat, colección 2 nivel 2: python serie.py <ciudad> [desde] [hasta]

Deja compuestos/<ciudad>/<año>.npy (6 bandas en uint8, reflectancia 0 a 0,6 en raíz) y un resumen de escenas usadas.
"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np, rasterio, requests
from rasterio.enums import Resampling
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform, transform_bounds

from ciudades import CIUDADES

PC = "https://planetarycomputer.microsoft.com/api/"; BANDAS = ["blue", "green", "red", "nir08", "swir16", "swir22"]; TOPE = 9
S = requests.Session(); S.headers["User-Agent"] = "plusvalia-satelite/0.1 (+https://github.com/nicolas-miranda-b/plusvalia)"
_t = [0, ""]


def token():
    if time.time() - _t[0] > 1500: _t[:] = [time.time(), S.get(PC + "sas/v1/token/landsat-c2-l2", timeout=60).json()["token"]]
    return _t[1]


def red(la, lo, epsg, w, h):
    (x,), (y,) = transform("EPSG:4326", f"EPSG:{epsg}", [lo], [la]); return from_origin(round(x / 30) * 30 - w * 15, round(y / 30) * 30 + h * 15, 30, 30)


def pedir(f, *a, **k):
    for i in range(5):
        try: return f(*a, **k)
        except Exception as e:
            if i == 4: raise
            time.sleep(4 * (i + 1))


def buscar(bbox, a):
    j = pedir(lambda: S.post(PC + "stac/v1/search", json={"collections": ["landsat-c2-l2"], "bbox": bbox, "datetime": f"{a}-04-20/{a}-10-31", "limit": 250, "query": {"eo:cloud_cover": {"lt": 55}, "landsat:collection_category": {"in": ["T1", "T2"]}}}, timeout=120).json())
    return j["features"]


def elegir(fs, a, bbox):
    """Pocas nubes, sin Landsat 7 roto (desde junio de 2003) si alcanza con otros, y repartido entre franjas."""
    g = {}
    for f in fs:
        p = f["properties"]; b = f["bbox"]; cubre = max(0, min(b[2], bbox[2]) - max(b[0], bbox[0])) * max(0, min(b[3], bbox[3]) - max(b[1], bbox[1])) / ((bbox[2] - bbox[0]) * (bbox[3] - bbox[1]))
        if cubre < .12: continue
        roto = p["platform"] == "landsat-7" and p["datetime"] > "2003-05-31"; g.setdefault((p["landsat:wrs_path"], p["landsat:wrs_row"]), []).append((p["eo:cloud_cover"] + 60 * roto - 15 * cubre, roto, f))
    r = []
    for l in g.values():
        l.sort(key=lambda x: x[0]); sanos = [x for x in l if not x[1]]; r += (sanos if len(sanos) >= 5 else l)[: TOPE if len(sanos) >= 5 else TOPE + 5]
    return [x[2] for x in r]


def leer(f, tr, epsg, w, h):
    def una(b, m):
        with rasterio.open(f["assets"][b]["href"] + "?" + token()) as d, WarpedVRT(d, crs=f"EPSG:{epsg}", transform=tr, width=w, height=h, resampling=m, nodata=0, src_nodata=0) as v: return v.read(1)
    q = pedir(una, "qa_pixel", Resampling.nearest); ok = (q != 0) & ((q & 0b11011) == 0)
    if ok.mean() < .04: return None
    r = np.empty((6, h, w), np.float32)
    for i, b in enumerate(BANDAS):
        x = pedir(una, b, Resampling.bilinear).astype(np.float32); m = ok & (x > 7000) & (x < 43000); r[i] = np.where(m, x * 2.75e-5 - .2, np.nan)
    return r


def main(c, desde=1984, hasta=2026):
    la, lo, epsg, w, h = CIUDADES[c]; tr = red(la, lo, epsg, w, h); bbox = list(transform_bounds(f"EPSG:{epsg}", "EPSG:4326", tr.c, tr.f - h * 30, tr.c + w * 30, tr.f)); D = Path("compuestos") / c; D.mkdir(parents=True, exist_ok=True); info = {}
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=4, GDAL_HTTP_RETRY_DELAY=2, CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".TIF,.tif", GDAL_CACHEMAX=512), ThreadPoolExecutor(6) as ex:
        for a in range(desde, hasta + 1):
            t = time.time(); fs = elegir(buscar(bbox, a), a, bbox); L = [x for x in ex.map(lambda f: leer(f, tr, epsg, w, h), fs) if x is not None]
            if not L: print(a, "sin escenas", flush=True); continue
            med = np.empty((6, h, w), np.float32); E = np.stack([x for x in L]); 
            for i in range(6):
                with np.errstate(all="ignore"): med[i] = np.nanmedian(E[:, i], 0)
            n = np.isfinite(E[:, 2]).sum(0); u = np.where(np.isfinite(med), np.clip(np.sqrt(np.clip(med, 0, .6) / .6) * 254 + 1, 1, 255), 0).astype(np.uint8); np.save(D / f"{a}.npy", u)
            info[a] = {"escenas": len(L), "satelites": "".join(sorted(f["properties"]["platform"][-1] for f in fs)), "vacio": round(float((n == 0).mean()), 4), "mediana_obs": float(np.median(n))}; print(a, info[a], round(time.time() - t), "s", flush=True)
    json.dump({"epsg": epsg, "transform": list(tr)[:6], "ancho": w, "alto": h, "anios": info}, open(D / "info.json", "w"), indent=1)


if __name__ == "__main__": main(sys.argv[1], *map(int, sys.argv[2:4]))
