#!/usr/bin/env python3
"""Gera cartões JPEG 1080x1350 (formato retrato do Instagram) com as cores da Ludicora Press.

Uso:
  python3 scripts/cartao.py citacao  media/2026-12-22-citacao.jpg "Texto da citação" --autor "Nome" --livro "Título"
  python3 scripts/cartao.py anuncio  media/2026-12-22-lancamento.jpg "Título grande" --sub "Linha de apoio"
  python3 scripts/cartao.py capa     media/2026-12-22-capa.jpg capas/livro.jpg --sub "Já nas livrarias"
"""
import argparse
import json
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont, ImageOps

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(RAIZ, "config.json"), encoding="utf-8"))["visual"]
W, H = 1080, 1350
F = lambda nome, t: ImageFont.truetype(os.path.join(RAIZ, "fontes", nome), t)


def base():
    img = Image.new("RGB", (W, H), CFG["fundo"])
    d = ImageDraw.Draw(img)
    d.rectangle([40, 40, W - 40, H - 40], outline=CFG["destaque"], width=3)
    d.text((W // 2, H - 95), CFG["assinatura"], font=F("LiberationSerif-Bold.ttf", 34),
           fill=CFG["destaque"], anchor="mm")
    return img, d


def bloco(d, texto, fonte, y_centro, largura_chars, cor, entrelinha=1.3):
    linhas = textwrap.wrap(texto, largura_chars)
    alt = fonte.size * entrelinha
    y = y_centro - alt * len(linhas) / 2
    for l in linhas:
        d.text((W // 2, y + alt / 2), l, font=fonte, fill=cor, anchor="mm")
        y += alt
    return y


def ajustar(texto, max_t=72, min_t=40):
    """Escolhe tamanho de letra para o texto caber em ~11 linhas."""
    for t in range(max_t, min_t - 1, -4):
        chars = int(1500 / t)
        if len(textwrap.wrap(texto, chars)) <= 11:
            return t, chars
    return min_t, int(1500 / min_t)


def citacao(a):
    img, d = base()
    t, chars = ajustar(a.texto)
    d.text((W // 2, 210), "\u201c", font=F("LiberationSerif-Bold.ttf", 180), fill=CFG["destaque"], anchor="mm")
    fim = bloco(d, a.texto, F("LiberationSerif-Italic.ttf", t), 640, chars, CFG["texto"])
    rodape = " \u2014 ".join(x for x in [a.autor, a.livro] if x)
    if rodape:
        d.text((W // 2, min(fim + 80, H - 200)), rodape, font=F("LiberationSerif-Regular.ttf", 36),
               fill=CFG["texto"], anchor="mm")
    return img


def anuncio(a):
    img, d = base()
    fim = bloco(d, a.texto.upper(), F("LiberationSerif-Bold.ttf", 92), 560, 16, CFG["texto"], 1.2)
    if a.sub:
        bloco(d, a.sub, F("LiberationSerif-Italic.ttf", 46), fim + 120, 34, CFG["destaque"])
    return img


def capa(a):
    img, d = base()
    c = Image.open(os.path.join(RAIZ, a.texto)).convert("RGB")
    c = ImageOps.contain(c, (700, 950))
    img.paste(c, ((W - c.width) // 2, 110))
    if a.sub:
        d.text((W // 2, 110 + c.height + 70), a.sub, font=F("LiberationSerif-Italic.ttf", 50),
               fill=CFG["texto"], anchor="mm")
    return img


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("tipo", choices=["citacao", "anuncio", "capa"])
    p.add_argument("saida")
    p.add_argument("texto", help="texto da citação/anúncio, ou caminho da capa")
    p.add_argument("--autor"); p.add_argument("--livro"); p.add_argument("--sub")
    a = p.parse_args()
    img = {"citacao": citacao, "anuncio": anuncio, "capa": capa}[a.tipo](a)
    os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
    img.save(a.saida, "JPEG", quality=92)
    print(a.saida)
