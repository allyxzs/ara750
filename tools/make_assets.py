"""Gera assets/print.png e assets/demo.gif com PIL (clareira de caça)."""

import os
import sys

from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(RAIZ, "src"))
from flaky_hunter.core import relatorio_demo  # noqa: E402

FUNDO = (223, 227, 200)
PAPEL = (247, 242, 223)
TINTA = (61, 52, 35)
MUSGO = (74, 107, 58)
FERRUGEM = (179, 84, 30)
MADEIRA = (122, 90, 51)


def fonte(tamanho, negrito=False):
    nomes = ["DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf",
             "DejaVuSerif-Bold.ttf" if negrito else "DejaVuSerif.ttf"]
    for nome in nomes:
        for base in ("/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/"):
            caminho = base + nome
            if os.path.exists(caminho):
                return ImageFont.truetype(caminho, tamanho)
    return ImageFont.load_default()


def desenhar_rede(d, cx, cy, r, pct, cor):
    d.line([(cx - r - 34, cy + r + 40), (cx - 8, cy + 10)],
           fill=MADEIRA, width=9)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(244, 239, 219),
              outline=cor, width=6)
    passo = max(9, int(26 - pct * 16))
    for x in range(cx - r + 8, cx + r - 4, passo):
        d.line([(x, cy - r + 10), (x, cy + r - 10)], fill=cor, width=1)
    for y in range(cy - r + 8, cy + r - 4, passo):
        d.line([(cx - r + 10, y), (cx + r - 10, y)], fill=cor, width=1)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=cor, width=6)


def pegada(d, x, y, cor):
    d.ellipse([x, y + 8, x + 16, y + 24], fill=cor)
    for dx in (-2, 5, 12):
        d.ellipse([x + dx, y, x + dx + 7, y + 9], fill=cor)


def cena(rel, revelados=99, rede_fechada=1.0):
    img = Image.new("RGB", (1200, 760), FUNDO)
    d = ImageDraw.Draw(img)
    # capim nas bordas
    for x in range(0, 1200, 26):
        d.line([(x, 760), (x + 8, 716)], fill=MUSGO, width=3)
        d.line([(x + 12, 760), (x + 4, 724)], fill=(120, 145, 90), width=3)
    d.text((48, 36), "ARA 750 · Py Flaky Hunter", font=fonte(44, True), fill=TINTA)
    d.text((48, 94), "testes instáveis caçados e domados — rede de borboletas e pegadas",
           font=fonte(22), fill=(107, 93, 63))
    # trilha de pegadas
    for i in range(7):
        pegada(d, 70 + i * 52, 150 + (i % 2) * 26, (150, 135, 95))
    cores = {"instável": FERRUGEM, "quebrado": (140, 47, 47), "estável": MUSGO}
    for i, t in enumerate(rel["testes"][:revelados]):
        col, lin = i % 3, i // 3
        x, y = 48 + col * 382, 215 + lin * 258
        d.rectangle([x, y, x + 356, y + 228], fill=PAPEL,
                    outline=(203, 189, 143), width=2)
        d.rectangle([x, y, x + 356, y + 10], fill=cores[t["classificacao"]])
        d.ellipse([x + 168, y - 9, x + 188, y + 11], fill=FERRUGEM)  # percevejo
        desenhar_rede(d, x + 300, y + 62, 38, t["taxa_flakiness"] * rede_fechada,
                      cores[t["classificacao"]])
        d.text((x + 18, y + 24), t["teste"], font=fonte(21, True), fill=TINTA)
        for j, p in enumerate(t["pegadas"]):
            d.text((x + 18 + j * 24, y + 62 + (j % 2) * 10), p, font=fonte(24, True),
                   fill=MUSGO if p == "✓" else FERRUGEM)
        d.text((x + 18, y + 112),
               f"{t['classificacao']} · flaky {t['taxa_flakiness'] * 100:.0f}%",
               font=fonte(20), fill=TINTA)
        d.text((x + 18, y + 142), f"{t['viradas']} viradas · risco {t['risco']}",
               font=fonte(19), fill=(107, 93, 63))
        rotulo = ("QUARENTENA" if t["quarentena"] else
                  t["classificacao"].upper())
        largura_carimbo = d.textlength(rotulo, font=fonte(19, True)) + 18
        d.rectangle([x + 18, y + 180, x + 18 + largura_carimbo, y + 210],
                    outline=cores[t["classificacao"]], width=3)
        d.text((x + 26, y + 184), rotulo, font=fonte(19, True),
               fill=cores[t["classificacao"]])
    return img


def main():
    rel = relatorio_demo()
    os.makedirs(os.path.join(RAIZ, "assets"), exist_ok=True)
    cena(rel).save(os.path.join(RAIZ, "assets", "print.png"))
    quadros = [cena(rel, revelados=n, rede_fechada=n / 6) for n in range(1, 7)]
    quadros += [cena(rel)] * 3
    quadros[0].save(os.path.join(RAIZ, "assets", "demo.gif"), save_all=True,
                    append_images=quadros[1:], duration=420, loop=0)
    print("assets gerados: print.png, demo.gif")


if __name__ == "__main__":
    main()
