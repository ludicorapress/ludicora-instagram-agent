#!/usr/bin/env python3
"""Prepara imagens e vídeos verticais (1080x1920, 9:16) para stories e reels.

Uso:
  # Imagem para story: encaixa qualquer imagem num fundo 9:16 com as cores da marca
  python3 scripts/video.py vertical media/2026-12-22-story.jpg media/2026-12-22-cartao.jpg

  # Vídeo para reel ou story: sequência de imagens com zoom lento e transição suave
  python3 scripts/video.py reel media/2026-12-22-reel.mp4 media/a.jpg media/b.jpg media/c.jpg --seg 3

Precisa do Pillow e do ffmpeg. Se o ffmpeg não existir no sistema:
  pip install imageio-ffmpeg      (traz um ffmpeg pronto a usar)
O vídeo sai em H.264 + áudio AAC mudo, 30 fps, como a Meta pede para reels.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageOps

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(RAIZ, "config.json"), encoding="utf-8"))["visual"]
W, H, FPS = 1080, 1920, 30


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        sys.exit("Falta o ffmpeg. Corre: pip install imageio-ffmpeg")


def vertical(origem):
    """Devolve uma imagem 1080x1920 com a origem centrada sobre o fundo da marca."""
    img = Image.open(origem).convert("RGB")
    img = ImageOps.contain(img, (W - 80, H - 240))
    tela = Image.new("RGB", (W, H), CFG["fundo"])
    tela.paste(img, ((W - img.width) // 2, (H - img.height) // 2))
    return tela


def reel(saida, imagens, seg):
    if not 1 <= len(imagens) <= 20:
        sys.exit("Usa entre 1 e 20 imagens.")
    total = seg * len(imagens)
    if total < 3:
        sys.exit("O vídeo tem de ter pelo menos 3 segundos.")
    frames = int(seg * FPS)
    tmp = tempfile.mkdtemp()
    entradas, filtros = [], []
    for i, f in enumerate(imagens):
        p = os.path.join(tmp, f"{i}.jpg")
        vertical(f).save(p, "JPEG", quality=95)
        entradas += ["-i", p]  # uma imagem; o zoompan gera os frames
        # zoom lento de 100% a ~106%, com fade de entrada/saída de 0,4 s
        filtros.append(
            f"[{i}:v]scale={W*2}:{H*2},zoompan=z='min(zoom+0.0006,1.06)':d={frames}"
            f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={FPS},"
            f"fade=t=in:st=0:d=0.4,fade=t=out:st={seg-0.4}:d=0.4,setsar=1[v{i}]")
    junta = "".join(f"[v{i}]" for i in range(len(imagens)))
    filtros.append(f"{junta}concat=n={len(imagens)}:v=1:a=0,format=yuv420p[v]")
    cmd = [ffmpeg(), "-y", "-loglevel", "error", *entradas,
           "-f", "lavfi", "-t", str(total), "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
           "-filter_complex", ";".join(filtros),
           "-map", "[v]", "-map", f"{len(imagens)}:a",
           "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "23",
           "-pix_fmt", "yuv420p", "-color_range", "tv", "-r", str(FPS), "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
           "-shortest", saida]
    subprocess.run(cmd, check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    mb = os.path.getsize(saida) / 1e6
    if mb > 40:
        print(f"Aviso: {mb:.1f} MB — reduz o número de imagens ou os segundos.", file=sys.stderr)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("vertical"); a.add_argument("saida"); a.add_argument("origem")
    a = s.add_parser("reel"); a.add_argument("saida"); a.add_argument("imagens", nargs="+")
    a.add_argument("--seg", type=float, default=3.0, help="segundos por imagem (defeito 3)")
    a = p.parse_args()
    os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
    if a.cmd == "vertical":
        vertical(a.origem).save(a.saida, "JPEG", quality=92)
    else:
        reel(a.saida, a.imagens, a.seg)
    print(a.saida)
