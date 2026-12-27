"""En qué año se construyó cada píxel de 30 m, de 1985 a 2026: python construido.py <ciudad>

1. Aprende a reconocer ciudad en el compuesto de 2019 con el mapa de DLR de ese año (WSF 2019) como referencia.
2. Mide el acierto en bloques de 3 km que no vio.
3. Aplica lo aprendido a todos los años y busca, píxel por píxel, el año de corte que mejor explica la serie.
4. Contrasta con WSF Evolution (DLR, 1985 a 2015), que no se usó para aprender.
"""
import json, sys
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_opening, median_filter, uniform_filter
from sklearn.ensemble import HistGradientBoostingClassifier


def rasgos(u):
    r = (u.astype(np.float32) / 255) ** 2 * .6; b, g, re, n, s1, s2 = r; e = 1e-4
    ndvi = (n - re) / (n + re + e); ndbi = (s1 - n) / (s1 + n + e); agua = (g - s1) / (g + s1 + e); bri = (re + g + b) / 3; suelo = ((s2 + re) - (n + b)) / (s2 + re + n + b + e)
    base = [b, re, n, s1, s2, ndvi, ndbi, agua, suelo]; ex = []
    for x in (ndvi, ndbi, bri):
        for k in (5, 15): m = uniform_filter(x, k); ex += [m, np.sqrt(np.maximum(uniform_filter(x * x, k) - m * m, 0))]
    return np.stack(base + ex, -1)


def medidas(p, y):
    tp = int((p & y).sum()); fp = int((p & ~y).sum()); fn = int((~p & y).sum()); return {"precision": round(tp / max(tp + fp, 1), 3), "deteccion": round(tp / max(tp + fn, 1), 3), "iou": round(tp / max(tp + fp + fn, 1), 3)}


def main(c):
    Y = np.load(f"compuestos/{c}/pareja.npy", mmap_mode="r"); info = json.load(open(f"compuestos/{c}/info.json")); A = sorted(int(a) for a in info["anios"]); z = np.load(f"salida/{c}/dlr.npz"); evo, w19 = z["evo"].astype(int), z["w19"] > 0; T, _, H, W = Y.shape
    rng = np.random.default_rng(1); F = rasgos(np.median(np.stack([Y[A.index(a)] for a in (2018, 2019, 2020) if a in A]), 0)); blo = (np.arange(H)[:, None] // 100) * 1000 + (np.arange(W)[None] // 100); fold = np.random.default_rng(3).integers(0, 4, blo.max() + 1)[blo]
    cerca = uniform_filter(w19.astype(np.float32), 61) > .002  # aprende y se mide a menos de un kilómetro de algo construido, donde es difícil
    peso = np.where(w19, 1, np.where(cerca, 1, .35)); kw = dict(max_iter=220, learning_rate=.08, max_leaf_nodes=31, l2_regularization=1, random_state=0)
    def muestra(m, n=240_000): i = np.flatnonzero(m.ravel()); pos = i[w19.ravel()[i]]; neg = i[~w19.ravel()[i]]; k = min(n // 2, len(pos)); return np.r_[rng.choice(pos, k, False), rng.choice(neg, min(n // 2, len(neg)), False)]
    X = F.reshape(-1, F.shape[-1]); pc = np.zeros(H * W, np.float32)
    for f in range(4):
        i = muestra(fold != f); q = HistGradientBoostingClassifier(**kw).fit(X[i], w19.ravel()[i], sample_weight=peso.ravel()[i]); j = np.flatnonzero((fold == f).ravel()); pc[j] = q.predict_proba(X[j])[:, 1]
    pc = pc.reshape(H, W); ums = np.linspace(.3, .9, 25); um = float(ums[np.argmax([medidas((pc > t) & cerca, w19 & cerca)["iou"] for t in ums])]); res = {"umbral": um, "prueba_2019": medidas((pc > um) & cerca, w19 & cerca), "referencia_ha": round(w19.sum() * .09), "modelo_ha": round((pc > um).sum() * .09)}; print(res, flush=True)
    i = muestra(np.ones((H, W), bool), 400_000); q = HistGradientBoostingClassifier(**kw).fit(X[i], w19.ravel()[i], sample_weight=peso.ravel()[i]); P = np.empty((T, H, W), np.float32)
    for t in range(T): P[t] = q.predict_proba(rasgos(np.asarray(Y[t])).reshape(-1, F.shape[-1]))[:, 1].reshape(H, W)
    # Año de corte: antes «no construido», después «construido». Se elige el que menos contradice a la serie.
    L = np.clip(P, .02, .98); lo = np.log(L / (1 - L)) - np.log(um / (1 - um)); ac = np.concatenate([np.zeros((1, H, W), np.float32), np.cumsum(lo, 0, dtype=np.float32)]); ventaja = ac[-1][None] - ac; k = ventaja.argmax(0); hay = (ventaja.max(0) > 2.2) & (k <= T - 2)
    hay = binary_opening(median_filter(hay.astype(np.uint8), 3) > 0, np.ones((2, 2))); k = median_filter(np.where(hay, k, 0).astype(np.uint8), 3); anio = np.where(hay, np.array(A)[np.minimum(k, T - 1)] - 1900, 0).astype(np.uint8)
    res["contra_dlr"] = {}
    for a in (1990, 1995, 2000, 2005, 2010, 2015): m = (anio > 0) & (anio <= a - 1900); y = (evo > 0) & (evo <= a - 1900); res["contra_dlr"][a] = medidas(m, y) | {"modelo_ha": round(m.sum() * .09), "dlr_ha": round(y.sum() * .09)}
    res["ha"] = {a: round(((anio > 0) & (anio <= a - 1900)).sum() * .09) for a in A}; print(json.dumps(res), flush=True)
    np.savez_compressed(f"salida/{c}/construido.npz", anio=anio, prob26=(np.median(P[-3:], 0) * 255).astype(np.uint8)); json.dump(res, open(f"salida/{c}/construido.json", "w"), indent=1)


if __name__ == "__main__": main(sys.argv[1])
