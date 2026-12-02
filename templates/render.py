"""Render film.html. Usage:
  python3 render.py stills 7.2 9.8 ...        -> stills/t_<t>.jpg (2560x1440)
  python3 render.py scenes                     -> out/scene_*.mp4, joined to out/cloud-sandbox_ui_K4-end.mp4
  python3 render.py overlay k1-light|k1-dark  -> out/K1-headline_<mode>.mov (ProRes 4444 alpha)
"""
import sys, os, subprocess, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).parent.resolve()
URL = (ROOT / "film.html").as_uri()
FPS = 60
SCENES = [("S2", 6.5, 11.5), ("S3", 11.5, 14.5), ("S4", 14.5, 21.5), ("S5", 21.5, 28.9)]
ENC = ["-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def page_for(p, query="", dsf=4 / 3):
    b = p.chromium.launch(args=["--disable-lcd-text", "--font-render-hinting=none"])
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=dsf)
    pg.goto(URL + query)
    pg.wait_for_function("window.READY===true")
    return b, pg


def stills(ts):
    os.makedirs(ROOT / "stills", exist_ok=True)
    with sync_playwright() as p:
        b, pg = page_for(p)
        for t in ts:
            pg.evaluate(f"seek({t})")
            pg.screenshot(path=str(ROOT / "stills" / f"t_{t}.jpg"), type="jpeg", quality=92)
        b.close()


def scenes(only=None):
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b, pg = page_for(p)
        for name, a, z in SCENES:
            if only and name not in only:
                continue
            n = round((z - a) * FPS)
            tmp, fin = out / f"_tmp_{name}.mp4", out / f"scene_{name}.mp4"
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS),
                                   "-c:v", "mjpeg", "-i", "-", *ENC, str(tmp)], stdin=subprocess.PIPE)
            for i in range(n):
                pg.evaluate(f"seek({a + i / FPS:.5f})")
                ff.stdin.write(pg.screenshot(type="jpeg", quality=92))
            ff.stdin.close()
            if ff.wait() == 0:
                tmp.rename(fin)
            print(name, n, "frames", flush=True)
        b.close()
    lst = out / "list.txt"
    lst.write_text("".join(f"file 'scene_{n}.mp4'\n" for n, _, _ in SCENES))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(out / "cloud-sandbox_ui_K4-end.mp4")], check=True)


def overlay(mode):
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    fr = ROOT / "_ov"; fr.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b, pg = page_for(p, f"?overlay={mode}")
        for i in range(round(2.5 * FPS)):
            pg.evaluate(f"seek({i / FPS:.5f})")
            pg.screenshot(path=str(fr / f"{i:04d}.png"), omit_background=True)
        b.close()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(fr / "%04d.png"),
                    "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
                    str(out / f"K1-headline_{mode}.mov")], check=True)
    for f in fr.iterdir():
        f.unlink()


def preview(name="preview", end=31.4, fps=30, start=0.0):
    out = ROOT / "out"; out.mkdir(exist_ok=True)
    tmp, fin = out / f"_tmp_{name}.mp4", out / f"{name}.mp4"
    with sync_playwright() as p:
        b, pg = page_for(p, "?preview=1", dsf=2 / 3)
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "mjpeg", "-i", "-",
                               "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)],
                              stdin=subprocess.PIPE)
        for i in range(round((end - start) * fps)):
            pg.evaluate(f"seek({start + i / fps:.5f})")
            ff.stdin.write(pg.screenshot(type="jpeg", quality=88))
        ff.stdin.close()
        if ff.wait() == 0:
            tmp.rename(fin)
        b.close()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "stills":
        stills([float(x) for x in sys.argv[2:]])
    elif cmd == "scenes":
        scenes(sys.argv[2:] or None)
    elif cmd == "preview":
        preview(*(sys.argv[2:3] or ["preview"]))
    elif cmd == "body":
        out = ROOT / "out"; tmp = out / f"_tmp_body_{sys.argv[2]}.mp4"
        with sync_playwright() as p:
            b, pg = page_for(p, "", dsf=1)
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", "60", "-c:v", "png", "-i", "-",
                                   "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(tmp)], stdin=subprocess.PIPE)
            a0, a1 = float(sys.argv[2]), float(sys.argv[3])
            for i in range(round((a1 - a0) * 60)):
                pg.evaluate(f"seek({6.5 + (a0 - 6.5) + i / 60:.5f})")
                ff.stdin.write(pg.screenshot(type="png"))
            ff.stdin.close(); ff.wait()
            b.close()
        tmp.rename(out / f"body_{sys.argv[2]}.mp4")
    elif cmd == "k1ov25":
        fr = ROOT / "_k1hd"; fr.mkdir(exist_ok=True)
        with sync_playwright() as p:
            b, pg = page_for(p, "?overlay=k1-light", dsf=1)
            for i in range(round(3.2 * 25)):
                pg.evaluate(f"seek({i / 25:.5f})")
                pg.screenshot(path=str(fr / f"{i:04d}.png"), omit_background=True)
            b.close()
    elif cmd == "uiprev":
        preview(sys.argv[2], 31.4, 30, 6.5)
    elif cmd == "k1ov":
        fr = ROOT / "_k1"; fr.mkdir(exist_ok=True)
        with sync_playwright() as p:
            b, pg = page_for(p, "?overlay=k1-light", dsf=2 / 3)
            for i in range(round(3.2 * 30)):
                pg.evaluate(f"seek({i / 30:.5f})")
                pg.screenshot(path=str(fr / f"{i:04d}.png"), omit_background=True)
            b.close()
    elif cmd == "overlay":
        overlay(sys.argv[2])
