"""Vídeo vertical 1 (1080x1920): "Como a máquina vê a rua".
Câmera em cima, máscara do modelo embaixo, percentuais do trecho ao lado do título.
Usa só as imagens já borradas (web2/) e as máscaras; não toca nos originais.
Uso: python3 vertical1.py INICIO FIM   (quadros a 15 por segundo; depois, ffmpeg)."""
import csv, json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
O = os.path.expanduser("~/mnt/2026-11-26/_transecto/")
FR = os.path.expanduser("~/work/v1"); os.makedirs(FR, exist_ok=True)
W, H = 1080, 1920
F = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf" % n, s)
T = json.load(open(O + "pacote_site/transecto/dados/transecto.json"))
fotos = T["fotos"]
segs = json.load(open(O + "pacote_site/transecto/dados/fichas.json"))["segs"]
N = len(segs)
FUNDO, CLARO, SUAVE, VERDE = (20, 33, 28), (232, 239, 235), (159, 179, 170), (122, 201, 110)
CL = [("Vegetação", (107, 142, 35)), ("Céu", (70, 130, 180)), ("Edificação", (90, 90, 90)), ("Via", (128, 64, 128)),
      ("Calçada", (244, 35, 232)), ("Veículos", (0, 0, 142)), ("Pessoas", (220, 20, 60)), ("Mobiliário", (250, 170, 30))]
GRUPO = {0: 3, 1: 4, 2: 2, 3: 2, 4: 2, 5: 7, 6: 7, 7: 7, 8: 0, 9: 0, 10: 1, 11: 6, 12: 6, **{k: 5 for k in range(13, 19)}}
LUT = []
for k in range(256):
    LUT += list(CL[GRUPO[k]][1]) if k in GRUPO else [0, 0, 0]
IW, IH, CORTE = 1080, 540, 30          # painel 2:1; corta 30 px do alto e o resto embaixo
Y_FOTO, Y_MASC = 470, 1052

def comp(d):
    x = d / 50 - 0.5; i = max(0, min(N - 2, int(math.floor(x)))); t = max(0, min(1, x - i))
    return [segs[i]["comp"][k] * (1 - t) + segs[i + 1]["comp"][k] * t for k in range(8)]

def painel(im, filtro):
    im = im.resize((IW, round(IW * im.height / im.width)), filtro)
    return im.crop((0, CORTE, IW, CORTE + IH))

base = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(base)
d.text((60, 150), "TRANSECTO BH", font=F("Black", 32), fill=CLARO)
d.text((W - 60, 154), "meridianotecnologia.com.br", font=F("Semibold", 28), fill=SUAVE, anchor="ra")
d.text((60, 218), "Como a máquina vê a rua", font=F("Black", 74), fill=CLARO)
d.text((60, Y_FOTO - 38), "O QUE A CÂMERA REGISTRA", font=F("Bold", 24), fill=SUAVE)
d.text((60, Y_MASC - 38), "COMO O MODELO CLASSIFICA CADA PIXEL", font=F("Bold", 24), fill=SUAVE)
x = 60
for nome, cor in CL[:4] + [CL[5]]:
    d.rounded_rectangle([x, Y_MASC + IH + 64, x + 24, Y_MASC + IH + 88], radius=4, fill=cor)
    d.text((x + 34, Y_MASC + IH + 60), nome, font=F("Semibold", 26), fill=CLARO)
    x += 34 + d.textlength(nome, font=F("Semibold", 26)) + 34

def quadro(n):
    f = fotos[n]; im = base.copy(); dd = ImageDraw.Draw(im)
    im.paste(painel(Image.open(O + "web2/" + f["f"] + ".jpg").convert("RGB"), Image.LANCZOS), (0, Y_FOTO))
    m = Image.open(O + "pacote_site/transecto/masc/" + f["f"] + ".png").convert("P"); m.putpalette(LUT)
    im.paste(painel(m.convert("RGB"), Image.NEAREST), (0, Y_MASC))
    c = comp(f["d"])
    pct = "%d%%" % math.floor(c[0] * 100 + 0.5)
    dd.text((60, 318), pct, font=F("Black", 96), fill=VERDE)
    dd.text((60 + dd.textlength(pct, font=F("Black", 96)) + 24, 366), "de verde no campo de visão", font=F("Semibold", 34), fill=CLARO)
    dd.text((W - 60, 366), "km " + ("%.1f" % (f["d"] / 1000)).replace(".", ","), font=F("Bold", 34), fill=SUAVE, anchor="ra")
    x0, y0, bw = 60, Y_MASC + IH + 18, W - 120; x = x0
    for k, (nome, cor) in enumerate(CL):
        w = c[k] * bw; dd.rectangle([x, y0, x + w, y0 + 28], fill=cor); x += w
    return im

def final():
    im = Image.new("RGB", (W, H), FUNDO); dd = ImageDraw.Draw(im)
    dd.text((W / 2, 700), "A rua e o satélite", font=F("Black", 84), fill=CLARO, anchor="ma")
    dd.text((W / 2, 800), "na mesma medida", font=F("Black", 84), fill=CLARO, anchor="ma")
    dd.text((W / 2, 960), "4,5 km de Belo Horizonte, trecho a trecho", font=F("Semibold", 40), fill=SUAVE, anchor="ma")
    dd.text((W / 2, 1100), "meridianotecnologia.com.br", font=F("Bold", 50), fill=VERDE, anchor="ma")
    return im

if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2]); total = len(fotos)
    for n in range(a, min(b, total)):
        quadro(n).save(FR + "/%04d.jpg" % n, quality=93)
    if b >= total:
        fim = final()
        for k in range(40):
            fim.save(FR + "/%04d.jpg" % (total + k), quality=93)
    print("ok", a, min(b, total))
