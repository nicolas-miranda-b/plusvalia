"""Ensayo en seco de publicar en S3 y CloudFront: python fuente/ensayo_s3.py <carpeta limpia>

No se conecta a ningún lado ni necesita credenciales. Dice qué subiría, con qué cabeceras, y se niega si hay algo que no debe salir.
"""
import hashlib, json, re, sys
from pathlib import Path

TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json", ".bin": "application/octet-stream", ".gz": "application/gzip", ".webp": "image/webp", ".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".mp4": "video/mp4", ".xml": "application/xml", ".pdf": "application/pdf", ".txt": "text/plain; charset=utf-8"}
NO = re.compile(r"(^|/)(\.git|\.env|node_modules|fuente|pruebas|local|outputs)(/|$)|\.(py|cjs|mjs|db|sqlite|log|parquet|csv|pem|key)$", re.I)


def plan(raiz):
    r = Path(raiz); filas, mal = [], []
    for p in sorted(x for x in r.rglob("*") if x.is_file()):
        k = p.relative_to(r).as_posix()
        if NO.search(k): mal.append(f"{k}: no debería estar en la carpeta"); continue
        if p.suffix not in TIPOS: mal.append(f"{k}: tipo desconocido"); continue
        cache = "public, max-age=300" if p.suffix in (".html", ".xml", ".txt", ".js", ".css", ".json") else "public, max-age=604800"
        filas.append({"clave": k, "bytes": p.stat().st_size, "tipo": TIPOS[p.suffix], "cache": cache, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()[:16]})
    return filas, mal + [f"falta {x}" for x in ("index.html", "404.html") if not (r / x).is_file()]


if __name__ == "__main__":
    f, mal = plan(sys.argv[1])
    for x in f: print(f"SUBIRÍA {x['clave']:38} {x['bytes']:>9,}  {x['tipo']:32} {x['cache']}")
    print(json.dumps({"archivos": len(f), "MB": round(sum(x["bytes"] for x in f) / 1e6, 1), "problemas": mal, "se_subio": 0}, ensure_ascii=False)); sys.exit(bool(mal))
