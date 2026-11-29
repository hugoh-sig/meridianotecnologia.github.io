"""Vertical "Uma volta inteira": giro de 360° em três trechos, a foto dando lugar ao que o modelo vê.
  python3 video2_volta.py K   (K = 0, 1 ou 2; 3 = cartão final). Quadros em ~/work/v2_volta."""
import json, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-11-28")); P = RAIZ + "/_transecto/pacote/transecto/2"
S = {s["s"]: s for s in json.load(open(P + "/dados/transecto2.json"))["segs"]}
fonte = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf" % n, s)
FUNDO, CLARO, SUAVE, VERDE, LARANJA, AZUL = (20, 33, 28), (232, 239, 235), (175, 192, 184), (122, 201, 110), (242, 154, 74), (120, 170, 215)
PAL = np.array([[107,142,35],[70,130,180],[110,110,110],[128,64,128],[244,35,232],[0,0,142],[220,20,60],[250,170,30],[152,251,152],[190,190,190]], np.uint8)
CENAS = [(19, "O trecho mais quente", "Quase sem árvore, céu todo aberto."), (128, "O corredor mais verde", "A 1.056 m de altitude, na subida da serra."), (208, "O túnel de copas", "As árvores fecham o céu sobre a pista.")]
W, H, N, out = 1080, 1920, 240, os.path.expanduser("~/work/v2_volta"); os.makedirs(out, exist_ok=True)
pc = lambda v: "%d%%" % int(v * 100 + .5)
def cena(k):
    seg, tit, sub = CENAS[k]; s = S[seg]
    im = cv2.imread(P + "/img/" + s["f"] + ".jpg")[:, :, ::-1]; LW = int(round(im.shape[1] * 1080 / im.shape[0]))
    im = cv2.resize(im, (LW, 1080), interpolation=cv2.INTER_CUBIC)
    m = cv2.resize(cv2.imread(P + "/masc/" + s["f"] + ".png", 0), (LW, 1080), interpolation=cv2.INTER_NEAREST)
    cor = PAL[np.minimum(m, 9)]; mod = np.where((m < 10)[:, :, None], (im * .3 + cor * .7).astype(np.uint8), im)
    im3, mod3 = np.concatenate([im] * 3, 1), np.concatenate([mod] * 3, 1)
    base = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(base)
    d.text((60, 150), "TRANSECTO BH · EDIÇÃO 2", font=fonte("Black", 32), fill=CLARO); d.text((W - 60, 154), "meridianotecnologia.com.br", font=fonte("Semibold", 28), fill=SUAVE, anchor="ra")
    d.text((60, 214), tit, font=fonte("Black", 74), fill=CLARO); d.text((60, 310), sub, font=fonte("Semibold", 36), fill=SUAVE)
    for j, (val, rot, c) in enumerate(((pc(s["verde"]), "verde na vista", VERDE), (pc(s["ceu"]), "céu aberto", AZUL), (("%.1f °C" % s["lst"]).replace(".", ","), "superfície", LARANJA))):
        d.text((60 + j * 330, 1546), val, font=fonte("Black", 64), fill=c); d.text((60 + j * 330, 1624), rot, font=fonte("Semibold", 28), fill=SUAVE)
    for i in range(N):
        t = i / N; e = t * t * (3 - 2 * t)                     # giro com partida e chegada suaves
        x0 = int(LW + LW / 2 - 540 + e * LW)                  # começa olhando para a frente
        a, b = im3[:, x0:x0 + W], mod3[:, x0:x0 + W]
        f = min(1, max(0, (t - .38) / .2)); c = int(W * (1 - f))  # o modelo entra da direita para a esquerda
        q = a.copy(); q[:, c:] = b[:, c:]
        if 0 < f < 1: q[:, max(0, c - 2):c + 2] = 255
        fr = base.copy(); fr.paste(Image.fromarray(q), (0, 420)); dd = ImageDraw.Draw(fr)
        dd.rounded_rectangle([40, 1430, 40 + (300 if f < .5 else 390), 1478], 8, fill=(12, 21, 18)); dd.text((58, 1438), "o que a câmera vê" if f < .5 else "o que o modelo mede", font=fonte("Bold", 28), fill=CLARO)
        fr.save(out + "/%d%04d.jpg" % (k, i), quality=91)
    print("cena", k, seg)
def final():
    fim = Image.new("RGB", (W, H), FUNDO); dd = ImageDraw.Draw(fim); y = 660
    for ln in ("Uma volta inteira", "a cada 50 metros,", "medida ponto a ponto"): dd.text((W / 2, y), ln, font=fonte("Black", 72), fill=CLARO, anchor="ma"); y += 96
    dd.text((W / 2, y + 60), "91,6% de acerto em 1.184 pontos conferidos à mão", font=fonte("Semibold", 34), fill=SUAVE, anchor="ma")
    dd.text((W / 2, y + 160), "meridianotecnologia.com.br", font=fonte("Bold", 50), fill=VERDE, anchor="ma")
    for i in range(90): fim.save(out + "/3%04d.jpg" % i, quality=91)
if __name__ == "__main__":
    k = int(sys.argv[1]); final() if k == 3 else cena(k)
