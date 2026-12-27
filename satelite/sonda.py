"""Comprueba qué fuentes abiertas responden y con qué forma. No guarda imágenes."""
import json, re, time, pathlib
import requests
S = requests.Session(); S.headers["User-Agent"] = "plusvalia-satelite/0.1 (+https://github.com/nicolas-miranda-b/plusvalia)"
r = {}
def ver(n, f):
    t = time.time()
    try: r[n] = f()
    except Exception as e: r[n] = f"ERROR {type(e).__name__}: {e}"[:300]
    print(n, round(time.time() - t, 1), "s", json.dumps(r[n])[:900], flush=True)
def lista(u, pat="", n=12):
    t = S.get(u, timeout=90); x = [i for i in re.findall(r'href="([^"?]+)"', t.text) if re.search(pat, i)]
    return [t.status_code, len(x), x[:n]]
ver("wsf_evo", lambda: lista("https://download.geoservice.dlr.de/WSF_EVO/files/", r"-6[2468]_-?(16|18|20)"))
ver("wsf_evo2", lambda: lista("https://download.geoservice.dlr.de/WSF_EVO/files/", r"tif"))
ver("wsf2019", lambda: lista("https://download.geoservice.dlr.de/WSF2019/files/", r"-6[248]_-?1[68]"))
PC = "https://planetarycomputer.microsoft.com/api/"
def landsat():
    n = {}
    for a in range(1984, 2027):
        j = S.post(PC + "stac/v1/search", json={"collections": ["landsat-c2-l2"], "bbox": [-63.2, -17.85, -63.1, -17.75], "datetime": f"{a}-04-15/{a}-10-31", "limit": 200, "query": {"eo:cloud_cover": {"lt": 40}}}, timeout=120).json()
        n[a] = "".join(sorted(f["properties"]["platform"][-1] for f in j.get("features", [])))
    return n
ver("landsat", landsat)
def leer():
    import rasterio
    from rasterio.windows import from_bounds
    from rasterio.warp import transform_bounds
    f = S.post(PC + "stac/v1/search", json={"collections": ["landsat-c2-l2"], "bbox": [-63.2, -17.8, -63.1, -17.7], "datetime": "1986-05-01/1988-09-30", "limit": 3}, timeout=60).json()["features"][0]
    tk = S.get(PC + "sas/v1/token/landsat-c2-l2", timeout=60).json()["token"]
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR"), rasterio.open(f["assets"]["red"]["href"] + "?" + tk) as d:
        a = d.read(1, window=from_bounds(*transform_bounds("EPSG:4326", d.crs, -63.35, -17.95, -63.0, -17.6), d.transform))
    return [f["id"], sorted(f["assets"]), list(a.shape), float(a.mean())]
ver("leer", leer)
ver("s2", lambda: [[c, len(S.post(PC + "stac/v1/search", json={"collections": [c], "bbox": [-63.2, -17.8, -63.1, -17.7], "datetime": "2026-05-01/2026-10-30", "limit": 100}, timeout=60).json()["features"])] for c in ("sentinel-2-l2a", "landsat-c2-l2")])
pathlib.Path("salida").mkdir(exist_ok=True); json.dump(r, open("salida/sonda.json", "w"), indent=1)
