"""Copia a una carpeta solo lo que se publica: python fuente/carpeta.py <destino>. Sirve para un alojamiento que no sea GitHub Pages."""
import shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; D = Path(sys.argv[1])
VA = [*(p.name for p in R.glob("*.html")), "estilo.css", "archivo.woff2", "OFL-Archivo.txt", "marca.svg", "compartir.png", "sitemap.xml", "js", "datos", "img", "muestras", "video"]
if D.exists() and any(D.iterdir()): raise SystemExit(f"{D} no está vacía")
D.mkdir(parents=True, exist_ok=True)
for n in VA: (shutil.copytree if (R / n).is_dir() else shutil.copy2)(R / n, D / n)
print(sum(p.is_file() for p in D.rglob("*")), "archivos en", D)
