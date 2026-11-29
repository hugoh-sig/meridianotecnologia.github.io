"""Vídeo vertical 4 (1080x1920, tela cheia): "A rua em camadas".
Cada cena passa por três estados: a foto, a classificação do modelo (varredura de cima para
baixo) e só a vegetação em cor. Usa as imagens já borradas (web2/) e as máscaras.
  python3 vertical3.py            -> todos os quadros em ~/work/v_camadas
  python3 vertical3.py teste      -> seis quadros de conferência"""
import csv, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
O = os.path.expanduser("~/mnt/2026-11-26/_transecto/")
FR = os.path.expanduser("~/work/v_camadas"); os.makedirs(FR, exist_ok=True)
W, H, FPS, LARG, PAN = 1080, 1920, 30, 1200, 120
F = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf" % n, s)
CLARO, SUAVE, VERDE = (232, 239, 235), (190, 205, 198), (122, 201, 110)
CENAS = ["GSAB5234", "GSAB5445", "GSAB5576", "GSAB5297", "GSAB5551"]
CENTRO = 0.52                       # posição horizontal do recorte (0 a 1); a frente do veículo
PAL = np.array([(107, 142, 35), (70, 130, 180), (120, 120, 120), (128, 64, 128), (244, 35, 232), (0, 0, 142), (220, 20, 60), (250, 170, 30)], np.float32)
GRUPO = {0: 3, 1: 4, 2: 2, 3: 2, 4: 2, 5: 7, 6: 7, 7: 7, 8: 0, 9: 0, 10: 1, 11: 6, 12: 6, **{k: 5 for k in range(13, 19)}}
LUT = np.full(256, 2, np.uint8)
for k, g in GRUPO.items(): LUT[k] = g
verde_foto = {r["arquivo"][:8]: float(r["verde"]) for r in csv.DictReader(open(O + "pacote_site/transecto/dados/indicadores_fotos.csv"))}

def cena(nome):
    im = Image.open(O + "web2/" + nome + ".jpg").convert("RGB"); esc = H / im.height
    cw = LARG / esc; x0 = max(0, min(im.width - cw, im.width * CENTRO - cw / 2))
    A = np.asarray(im.crop((round(x0), 0, round(x0 + cw), im.height)).resize((LARG, H), Image.LANCZOS), np.float32)
    m = Image.open(O + "pacote_site/transecto/masc/" + nome + ".png"); g = LUT[np.asarray(m)]
    fx = m.width / im.width; caixa = (x0 * fx, 0, (x0 + cw) * fx, m.height)
    # bordas suaves: cada classe é ampliada como probabilidade e a maior vence
    prob = np.stack([np.asarray(Image.fromarray(((g == k) * 255).astype(np.uint8)).resize((LARG, H), Image.BICUBIC, box=caixa), np.float32) for k in range(8)])
    G = prob.argmax(0)
    lum = (A @ np.array([0.299, 0.587, 0.114], np.float32)) / 255.0
    B = np.clip(PAL[G] * (0.42 + 0.78 * lum[..., None]), 0, 255)
    borda = np.zeros(G.shape, bool)
    borda[:, 2:] |= G[:, 2:] != G[:, :-2]; borda[2:, :] |= G[2:, :] != G[:-2, :]
    B[borda] = B[borda] * 0.35 + 255 * 0.65
    cinza = np.repeat((lum * 70 + 12)[..., None], 3, 2) * np.array([0.85, 1.0, 0.93], np.float32)
    veg = (G == 0)[..., None]
    C = np.where(veg, np.clip(A * 1.06, 0, 255), cinza)
    return A.astype(np.uint8), B.astype(np.uint8), C.astype(np.uint8), verde_foto[nome]

veu = np.zeros((H, 1, 1), np.float32)
for y in range(H):
    veu[y] = max(0.80 * max(0, 1 - y / 520) ** 1.5, 0.78 * max(0, (y - 1180) / 740) ** 1.3)
def texto(im, estado, pct, a_pct):
    d = ImageDraw.Draw(im)
    d.text((60, 150), "TRANSECTO BH", font=F("Black", 32), fill=CLARO)
    d.text((W - 60, 154), "meridianotecnologia.com.br", font=F("Semibold", 28), fill=SUAVE, anchor="ra")
    d.text((60, 214), "A rua em camadas", font=F("Black", 68), fill=CLARO)
    rot = ["O QUE A CÂMERA REGISTRA", "COMO O MODELO CLASSIFICA CADA PIXEL", "SÓ A VEGETAÇÃO"][estado]
    n = "%d%%" % math.floor(pct * 100 + 0.5); leg = "desta vista é verde"
    larg = d.textlength(rot, font=F("Bold", 30)); alt = 66
    if a_pct > 0:
        larg = max(larg, d.textlength(n, font=F("Black", 110)) + 24 + d.textlength(leg, font=F("Semibold", 38))); alt = 66 + int(138 * a_pct)
    placa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(placa).rounded_rectangle([36, 1372, 60 + larg + 28, 1372 + alt], radius=14, fill=(12, 21, 18, 190))
    im.paste(Image.alpha_composite(im.convert("RGBA"), placa).convert("RGB")); d = ImageDraw.Draw(im)
    d.text((60, 1388), rot, font=F("Bold", 30), fill=CLARO)
    if a_pct > 0:
        mis = lambda c: tuple(int(v * a_pct + 20 * (1 - a_pct)) for v in c)
        d.text((60, 1426), n, font=F("Black", 110), fill=mis(VERDE))
        d.text((60 + d.textlength(n, font=F("Black", 110)) + 24, 1486), leg, font=F("Semibold", 38), fill=mis(CLARO))

DUR = 4.0
def quadro(dados, tau):
    A, B, C, pct = dados; x = int(PAN * tau / DUR)
    a, b, c = A[:, x:x + W], B[:, x:x + W], C[:, x:x + W]
    estado, a_pct = 0, 0.0
    if tau < 0.7: f = a.copy()
    elif tau < 1.9:
        ys = int((tau - 0.7) / 1.2 * H); f = a.copy(); f[:ys] = b[:ys]; estado = 1 if ys > H * 0.45 else 0
        y0, y1 = max(0, ys - 40), min(H, ys + 6)
        if y1 > y0:
            g = np.linspace(0, 1, y1 - y0, dtype=np.float32)[:, None, None] ** 3
            f[y0:y1] = (f[y0:y1] * (1 - 0.85 * g) + np.array([200, 255, 215], np.float32) * 0.85 * g).astype(np.uint8)
    elif tau < 2.8: f = b.copy(); estado = 1
    elif tau < 3.3:
        k = (tau - 2.8) / 0.5; f = (b * (1 - k) + c * k).astype(np.uint8); estado = 2; a_pct = k
    else: f = c.copy(); estado = 2; a_pct = 1.0
    f = (f * (1 - veu)).astype(np.uint8)
    im = Image.fromarray(f); texto(im, estado, pct, a_pct); return im

def final():
    im = Image.new("RGB", (W, H), (20, 33, 28)); d = ImageDraw.Draw(im)
    d.text((W / 2, 700), "A rua e o satélite", font=F("Black", 84), fill=CLARO, anchor="ma")
    d.text((W / 2, 800), "na mesma medida", font=F("Black", 84), fill=CLARO, anchor="ma")
    d.text((W / 2, 960), "4,5 km de Belo Horizonte, trecho a trecho", font=F("Semibold", 40), fill=SUAVE, anchor="ma")
    d.text((W / 2, 1100), "meridianotecnologia.com.br", font=F("Bold", 50), fill=VERDE, anchor="ma")
    return im

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "teste":
        for nome, taus in ((CENAS[0], (0.3, 1.3, 2.4, 3.8)), (CENAS[3], (2.4,)), (CENAS[4], (3.8,))):
            dd = cena(nome)
            for t in taus: quadro(dd, t).save(FR + "/teste_%s_%s.jpg" % (nome, t), quality=90)
    else:
        a, b = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, len(CENAS))
        por = int(DUR * FPS)
        for k in range(a, b):
            dd = cena(CENAS[k])
            for n in range(por): quadro(dd, n / FPS).save(FR + "/%04d.jpg" % (k * por + n), quality=93)
        if b >= len(CENAS):
            fim = final()
            for n in range(int(2.6 * FPS)): fim.save(FR + "/%04d.jpg" % (len(CENAS) * por + n), quality=93)
    print("ok")
