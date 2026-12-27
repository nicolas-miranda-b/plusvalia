"""Video de Santa Cruz con imágenes reales: python fuente/video_landsat.py <carpeta de cuadros> <fuente.ttf> <salida.mp4>

La carpeta es la rama «satelite-datos», santa-cruz/: un cuadro por año de Landsat 5, 7, 8 y 9 (dominio público, USGS y NASA).
Iguala el color entre años con los píxeles que casi no cambian. No inventa ni rellena: 1985 y 1987 faltan por nubes.
"""
import json, subprocess, sys

import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

VACIO = .05; CY, CX, W, H = 1240, 1040, 1600, 900  # recorte de 48 × 27 km


def igualar(x):
    s = x[:, ::4, ::4].astype(np.float32); ref = np.median(s, 0); d = np.abs(s - np.median(s, (1, 2), keepdims=True) - ref + np.median(ref, (0, 1))).mean((0, 3)); q = d < np.percentile(d, 40); y = np.empty_like(x); p = np.linspace(5, 95, 19)
    for i in range(len(x)):
        for k in range(x.shape[-1]):
            g = float(np.clip(np.polyfit(np.percentile(s[i, ..., k][q], p), np.percentile(ref[..., k][q], p), 1)[0], .5, 2)); y[i, ..., k] = np.clip(np.rint(x[i, ..., k] * g + np.median(ref[..., k][q]) - g * np.median(s[i, ..., k][q])), 0, 255)
    return y


def rotulo(a, fuente):
    f = lambda s: ImageFont.truetype(fuente, s); im = Image.new("RGBA", (1280, 720)); d = ImageDraw.Draw(im); d.rectangle((0, 560, 1280, 720), fill=(6, 20, 26, 200)); gris = (205, 218, 222, 255)
    d.text((48, 574), str(a), font=f(84), fill="white"); d.text((290, 584), "Santa Cruz de la Sierra desde el espacio", font=f(30), fill="white")
    d.text((290, 626), "Magenta: techos, calles y suelo desnudo. Verde: plantas. Es infrarrojo, no color natural.", font=f(20), fill=gris); d.text((290, 654), "Landsat, USGS y NASA. Faltan 1985 y 1987 por nubes. Las rayas de 2012 son una falla del Landsat 7.", font=f(20), fill=gris)
    d.rectangle((1040, 598, 1040 + 133, 601), fill="white"); d.text((1184, 586), "5 km", font=f(20), fill="white"); r = np.asarray(im).astype(np.float32); return r[..., :3], r[..., 3:] / 255


def main(c, fuente, salida):
    anios = [int(a) for a, x in sorted(json.load(open(f"{c}/info.json"))["anios"].items()) if x["vacio"] <= VACIO]
    x = igualar(np.stack([np.asarray(Image.open(f"{c}/infra/{a}.webp").convert("RGB"))[CY - H // 2:CY + H // 2, CX - W // 2:CX + W // 2] for a in anios])); S = [cv2.resize(i, (1280, 720), interpolation=cv2.INTER_AREA) for i in x]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "26", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", salida], stdin=subprocess.PIPE)
    for i, a in enumerate(anios):
        r, al = rotulo(a, fuente)
        for k in range(30 if i in (0, len(anios) - 1) else 10):
            t = min(1, (k + 1) / 6) if i else 1; m = (S[i] if t == 1 else cv2.addWeighted(S[i], t, S[i - 1], 1 - t, 0)).copy(); m[556:] = (m[556:] * (1 - al[556:]) + r[556:] * al[556:]).astype(np.uint8); p.stdin.write(m.tobytes())
    p.stdin.close(); assert p.wait() == 0


if __name__ == "__main__": main(*sys.argv[1:4])
