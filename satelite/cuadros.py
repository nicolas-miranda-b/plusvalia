"""Empareja el color entre años, completa huecos sin usar el futuro y exporta cuadros: python cuadros.py <ciudad>

Salida: <ciudad>/natural/<año>.webp y <ciudad>/infra/<año>.webp (SWIR2, infrarrojo cercano, rojo) y los mapas de asentamientos de DLR recortados.
"""
import json, sys
from pathlib import Path

import numpy as np, rasterio, requests
from PIL import Image
from rasterio.vrt import WarpedVRT
from rasterio.warp import transform_bounds
from rasterio.transform import Affine
from rasterio.enums import Resampling


def cargar(c):
    D = Path("compuestos") / c; A = sorted(int(p.stem) for p in D.glob("*.npy") if p.stem.isdigit())  # pareja.npy es una salida, no un año; return A, np.stack([np.load(D / f"{a}.npy") for a in A]), json.load(open(D / "info.json"))


def emparejar(X):
    """Lleva cada año a la mediana de la serie con una recta por banda, ajustada en píxeles que casi no cambiaron."""
    T, B, H, W = X.shape; s = X[:, :, ::4, ::4].astype(np.float32); s[s == 0] = np.nan; ref = np.nanmedian(s, 0); Y = np.empty_like(X)
    dif = np.nanmean(np.abs(s - np.nanmedian(s, (2, 3), keepdims=True) - ref + np.nanmedian(ref, (1, 2), keepdims=True)), (0, 1)); quietos = dif < np.nanpercentile(dif, 45)
    for t in range(T):
        for b in range(B):
            x, y = s[t, b][quietos], ref[b][quietos]; m = np.isfinite(x) & np.isfinite(y); x, y = x[m], y[m]
            if len(x) < 200: Y[t, b] = X[t, b]; continue
            q = np.linspace(4, 96, 24); g, o = np.polyfit(np.percentile(x, q), np.percentile(y, q), 1); g = float(np.clip(g, .6, 1.6)); o = float(np.median(y) - g * np.median(x)); z = X[t, b].astype(np.float32) * g + o; Y[t, b] = np.where(X[t, b] == 0, 0, np.clip(z, 1, 255))
    return Y


def completar(Y, futuro=False):
    """Rellena huecos con el último año **anterior** observado. Devuelve también qué píxeles son relleno.

    Con ``futuro=True`` usa además años posteriores: sirve solo para que el video no tenga agujeros, nunca para medir ni predecir.
    """
    R = Y == 0
    for b in range(Y.shape[1]):
        for paso in (range(1, len(Y)), range(len(Y) - 2, -1, -1))[: 2 if futuro else 1]:
            for t in paso:
                k = t - 1 if paso.step == 1 else t + 1; h = Y[t, b] == 0; Y[t, b][h] = Y[k, b][h]
    return Y, R.any(1)


def dlr(c, info):
    tr = Affine(*info["transform"]); w, h, e = info["ancho"], info["alto"], f"EPSG:{info['epsg']}"; o, s, r, n = transform_bounds(e, "EPSG:4326", tr.c, tr.f - h * 30, tr.c + w * 30, tr.f); R = {}
    for k, u in (("evo", "https://download.geoservice.dlr.de/WSF_EVO/files/WSFevolution_v1_{x}_{y}/WSFevolution_v1_{x}_{y}.tif"), ("2019", "https://download.geoservice.dlr.de/WSF2019/files/WSF2019_v1_{x}_{y}.tif")):
        t = np.zeros((h, w), np.uint16)
        for x in range(int(np.floor(o / 2)) * 2, int(np.floor(r / 2)) * 2 + 1, 2):
            for y in range(int(np.floor(s / 2)) * 2, int(np.floor(n / 2)) * 2 + 1, 2):
                q = Path(f"/tmp/{k}_{x}_{y}.tif")
                for v in (u, u.replace("WSFevolution_v1_{x}_{y}/", "")):
                    if q.exists(): break
                    z = requests.get(v.format(x=x, y=y), timeout=600)
                    if z.ok: q.write_bytes(z.content)
                if not q.exists(): print("falta", k, x, y); continue
                with rasterio.open(q) as d, WarpedVRT(d, crs=e, transform=tr, width=w, height=h, resampling=Resampling.nearest if k == "evo" else Resampling.mode) as v: t = np.maximum(t, v.read(1))
        R[k] = t; print(k, np.unique(t)[:4], (t > 0).mean())
    return R


def main(c):
    A, X, info = cargar(c); print(A[0], A[-1], X.shape, flush=True); Y, relleno = completar(emparejar(X)); np.save(f"compuestos/{c}/pareja.npy", Y); np.savez_compressed(f"compuestos/{c}/relleno.npz", anios=A, relleno=np.packbits(relleno, axis=-1)); S = Path("salida") / c; V, _ = completar(Y.copy(), futuro=True)
    for n in ("natural", "infra"): (S / n).mkdir(parents=True, exist_ok=True)
    # Un mismo contraste para todos los años: percentiles de la serie entera.
    for n, bs in (("natural", (2, 1, 0)), ("infra", (5, 3, 2))):
        m = V[:, :, ::8, ::8]; lim = [np.percentile(m[:, b], [.6, 99.4]) for b in bs]
        if n == "natural": lo = min(l[0] for l in lim); lim = [(l[0], l[1]) for l in lim]
        for t, a in enumerate(A): Image.fromarray(np.stack([np.clip((V[t, b].astype(np.float32) - l0) / (l1 - l0) * 255, 0, 255) for b, (l0, l1) in zip(bs, lim)], -1).astype(np.uint8)).save(S / n / f"{a}.webp", quality=82, method=5)
    R = dlr(c, info); np.savez_compressed(S / "dlr.npz", evo=np.where(R["evo"] > 0, R["evo"] - 1900, 0).astype(np.uint8), w19=(R["2019"] > 0).astype(np.uint8)); json.dump(info, open(S / "info.json", "w"), indent=1)


if __name__ == "__main__": main(sys.argv[1])
