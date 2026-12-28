"""Graba un video cuadro por cuadro: python fuente/video/grabar.py bolivia 1080 1920 salida.mp4"""
import functools, http.server, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parents[2]; n, w, h, sal = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; F = 30; solo = [float(x) for x in sys.argv[5:]]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(R))); threading.Thread(target=s.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]); g = b.new_page(viewport={"width": w, "height": h}); g.on("pageerror", lambda e: print("ERROR", e))
    g.goto(f"http://127.0.0.1:{s.server_port}/fuente/video/{n}.html"); g.wait_for_function("window.LISTO", timeout=60000); d = g.evaluate("DURA")
    if solo:
        for i in range(int(max(solo) * F) + 1):
            if n == "ciudad" or i / F in solo: g.evaluate(f"cuadro({i / F})")
            if i / F in solo: g.screenshot(path=f"{sal}_{i / F:g}.jpg", type="jpeg", quality=85)
        raise SystemExit
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", str(F), "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", sal], stdin=subprocess.PIPE)
    for i in range(int(d * F)): g.evaluate(f"cuadro({i / F})"); ff.stdin.write(g.screenshot(type="jpeg", quality=93))
    ff.stdin.close(); ff.wait(); print(sal, Path(sal).stat().st_size)
