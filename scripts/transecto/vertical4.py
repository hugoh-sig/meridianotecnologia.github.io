"""Peças verticais 5 a 8 (1080x1920) do Transecto BH. Só imagens já borradas (web2/) e máscaras.
  python3 vertical4.py barras   [teste]   -> "O percurso em código de barras" (+ pôster em pecas/)
  python3 vertical4.py camadas  [teste]   -> "Uma camada por vez"
  python3 vertical4.py contorno [teste | INI FIM]  -> "A cidade em contorno"
  python3 vertical4.py duplo    [teste | INI FIM]  -> "A rua e o satélite, lado a lado"
Os quadros vão para ~/work/v_<nome>; o vídeo é montado depois com ffmpeg."""
import csv, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
O = os.path.expanduser("~/mnt/2026-11-26/_transecto/")
W, H, FPS = 1080, 1920, 30
F = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf" % n, s)
FUNDO, CLARO, SUAVE, VERDE, C_NDVI, MARCA = (20, 33, 28), (232, 239, 235), (175, 192, 184), (122, 201, 110), (214, 226, 120), (255, 90, 60)
NOMES = ["Vegetação", "Céu", "Edificação", "Via", "Calçada", "Veículos", "Pessoas", "Mobiliário"]
CHAVES = ["verde", "ceu", "edificacao", "via", "calcada", "veiculos", "pessoas", "mobiliario"]
PAL = np.array([(107, 142, 35), (70, 130, 180), (120, 120, 120), (128, 64, 128), (244, 35, 232), (0, 0, 142), (220, 20, 60), (250, 170, 30)], np.float32)
PALI = [tuple(int(v) for v in c) for c in PAL]
GRUPO = {0: 3, 1: 4, 2: 2, 3: 2, 4: 2, 5: 7, 6: 7, 7: 7, 8: 0, 9: 0, 10: 1, 11: 6, 12: 6, **{k: 5 for k in range(13, 19)}}
LUT = np.full(256, 2, np.uint8)
for k, g in GRUPO.items(): LUT[k] = g
T = json.load(open(O + "pacote_site/transecto/dados/transecto.json")); fotos = T["fotos"]; DT = fotos[-1]["d"]
segs = json.load(open(O + "pacote_site/transecto/dados/fichas.json"))["segs"]; NS = len(segs)
IND = {r["arquivo"][:8]: [float(r[k]) for k in CHAVES] for r in csv.DictReader(open(O + "pacote_site/transecto/dados/indicadores_fotos.csv"))}
br = lambda v, c: ("%.*f" % (c, v)).replace(".", ",")
pct = lambda v: "%d%%" % math.floor(v * 100 + 0.5)
nome_peca = sys.argv[1]; FR = os.path.expanduser("~/work/v_" + nome_peca); os.makedirs(FR, exist_ok=True)

def interp(f, d):
    x = d / 50 - 0.5; i = max(0, min(NS - 2, int(math.floor(x)))); t = max(0, min(1, x - i)); return f(segs[i]) * (1 - t) + f(segs[i + 1]) * t
def cabecalho(d, titulo, tam=64):
    d.text((60, 150), "TRANSECTO BH", font=F("Black", 32), fill=CLARO)
    d.text((W - 60, 154), "meridianotecnologia.com.br", font=F("Semibold", 28), fill=SUAVE, anchor="ra")
    d.text((60, 214), titulo, font=F("Black", tam), fill=CLARO)
def final(linhas=("A rua e o satélite", "na mesma medida")):
    im = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(im); y = 700
    for ln in linhas: d.text((W / 2, y), ln, font=F("Black", 84), fill=CLARO, anchor="ma"); y += 100
    d.text((W / 2, y + 60), "4,5 km de Belo Horizonte, trecho a trecho", font=F("Semibold", 40), fill=SUAVE, anchor="ma")
    d.text((W / 2, y + 200), "meridianotecnologia.com.br", font=F("Bold", 50), fill=VERDE, anchor="ma")
    return im
def placa(im, linhas, y=1372):
    """Bloco de leitura: lista de (texto, fonte, cor); devolve a imagem com a placa."""
    d = ImageDraw.Draw(im); larg = max(d.textlength(t, font=f) for t, f, c in linhas); alt = sum(f.size + 14 for t, f, c in linhas) + 22
    p = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(p).rounded_rectangle([36, y, 60 + larg + 28, y + alt], radius=14, fill=(12, 21, 18, 195))
    im = Image.alpha_composite(im.convert("RGBA"), p).convert("RGB"); d = ImageDraw.Draw(im); yy = y + 14
    for t, f, c in linhas: d.text((60, yy), t, font=f, fill=c); yy += f.size + 14
    return im
def veu(arr):
    y = np.arange(H, dtype=np.float32)[:, None, None]
    v = np.maximum(0.80 * np.clip(1 - y / 520, 0, 1) ** 1.5, 0.78 * np.clip((y - 1180) / 740, 0, 1) ** 1.3)
    return (arr * (1 - v)).astype(np.uint8)

# ---------- leitura de uma cena em tela cheia: foto, classes com borda suave, luminância
LARG = 1200
def cena(nome, larg=LARG, alto=H, centro=0.52):
    im = Image.open(O + "web2/" + nome + ".jpg").convert("RGB"); esc = alto / im.height
    cw = larg / esc; x0 = max(0, min(im.width - cw, im.width * centro - cw / 2))
    A = np.asarray(im.crop((round(x0), 0, round(x0 + cw), im.height)).resize((larg, alto), Image.LANCZOS), np.float32)
    G = classes(nome, (larg, alto), (x0 / im.width, 0, (x0 + cw) / im.width, 1))
    lum = (A @ np.array([0.299, 0.587, 0.114], np.float32)) / 255.0
    return A, G, lum
def classes(nome, tam, caixa_rel):
    m = Image.open(O + "pacote_site/transecto/masc/" + nome + ".png"); g = LUT[np.asarray(m)]
    cx = (caixa_rel[0] * m.width, caixa_rel[1] * m.height, caixa_rel[2] * m.width, caixa_rel[3] * m.height)
    prob = np.stack([np.asarray(Image.fromarray(((g == k) * 255).astype(np.uint8)).resize(tam, Image.BICUBIC, box=cx), np.float32) for k in range(8)])
    return prob.argmax(0)
def bordas(G, e=2):
    b = np.zeros(G.shape, bool); b[:, e:] |= G[:, e:] != G[:, :-e]; b[e:, :] |= G[e:, :] != G[:-e, :]; return b
def painel_foto(nome, iw=1080, ih=540, corte=30):
    im = Image.open(O + "web2/" + nome + ".jpg").convert("RGB"); im = im.resize((iw, round(iw * im.height / im.width)), Image.LANCZOS)
    hh = im.height; return im.crop((0, corte, iw, corte + ih)), (0, corte / hh, 1, (corte + ih) / hh)

# ======================================================================= 5. código de barras
ORDEM = [1, 2, 0, 7, 6, 5, 4, 3]                 # de cima para baixo: céu ... via
def faixa(larg, alto):
    """O percurso inteiro: cada imagem ocupa o trecho de distância até a seguinte."""
    arr = np.zeros((alto, larg, 3), np.uint8); lim = []
    for i, f in enumerate(fotos):
        a = f["d"] if i else 0; b = fotos[i + 1]["d"] if i + 1 < len(fotos) else DT + 12
        xa, xb = int(a / (DT + 12) * larg), max(int(a / (DT + 12) * larg) + 1, int(b / (DT + 12) * larg)); lim.append(xb)
        y = 0.0; c = IND[f["f"]]
        for k in ORDEM:
            y2 = y + c[k] * alto; arr[int(round(y)):int(round(y2)), xa:xb] = PALI[k]; y = y2
    return arr, lim
def legenda(d, x, y, fonte, passo=None, por_linha=4, cor=CLARO, q=24):
    x0 = x
    for n, k in enumerate(ORDEM):
        if n and n % por_linha == 0: x = x0; y += q + 22
        d.rounded_rectangle([x, y, x + q, y + q], radius=4, fill=PALI[k]); d.text((x + q + 10, y - 4), NOMES[k], font=fonte, fill=cor)
        x += passo if passo else q + 10 + d.textlength(NOMES[k], font=fonte) + 30
def barras(teste):
    BX, BY, BW, BH = 60, 1040, 960, 420
    arr, lim = faixa(BW, BH); barra = Image.fromarray(arr)
    base = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(base); cabecalho(d, "O percurso em código de barras", 56)
    d.text((60, 300), "Cada coluna é uma imagem do trajeto.", font=F("Semibold", 34), fill=CLARO)
    d.text((60, 346), "Cada cor, o que o modelo viu nela.", font=F("Semibold", 34), fill=SUAVE)
    d.rectangle([BX, BY, BX + BW, BY + BH], fill=(12, 21, 18))
    for km in range(5):
        x = BX + km * 1000 / (DT + 12) * BW; d.line([(x, BY + BH + 4), (x, BY + BH + 16)], fill=SUAVE, width=2)
        d.text((x, BY + BH + 22), "%d km" % km, font=F("Semibold", 24), fill=SUAVE, anchor="ma" if km else "la")
    legenda(d, 60, BY + BH + 74, F("Semibold", 24), passo=240)
    T_CRESCE, T_PARA = 14.0, 3.0
    def quadro(t):
        k = min(len(fotos) - 1, int(t / T_CRESCE * len(fotos))); im = base.copy()
        im.paste(painel_foto(fotos[k]["f"])[0], (0, 420))
        x = lim[k]; im.paste(barra.crop((0, 0, x, BH)), (BX, BY)); dd = ImageDraw.Draw(im)
        if t < T_CRESCE: dd.line([(BX + x, BY - 8), (BX + x, BY + BH + 8)], fill=CLARO, width=3)
        dd.text((W - 60, 980), "km " + br(fotos[k]["d"] / 1000, 1), font=F("Bold", 32), fill=SUAVE, anchor="ra")
        dd.text((60, 980), "339 IMAGENS", font=F("Bold", 26), fill=SUAVE)
        return im
    if teste:
        for t in (3, 9, 16): quadro(t).save(FR + "/teste_%s.jpg" % t, quality=90)
    else:
        n = 0
        for n in range(int((T_CRESCE + T_PARA) * FPS)): quadro(n / FPS).save(FR + "/%04d.jpg" % n, quality=93)
        fim = final(("4,5 km de cidade", "em uma imagem"))
        for k in range(int(2.6 * FPS)): fim.save(FR + "/%04d.jpg" % (n + 1 + k), quality=93)
    # pôster estático (paisagem)
    PW, PH, M = 3600, 1560, 120
    arr2, _ = faixa(PW - 2 * M, 900); p = Image.new("RGB", (PW, PH), FUNDO); d = ImageDraw.Draw(p)
    d.text((M, 96), "O percurso em código de barras", font=F("Black", 92), fill=CLARO)
    d.text((M, 214), "Cada coluna é uma das 339 imagens de um trajeto de 4,5 km em Belo Horizonte. Cada cor, a fração da vista que o modelo atribuiu a uma classe.", font=F("Semibold", 38), fill=SUAVE)
    p.paste(Image.fromarray(arr2), (M, 310))
    for km in range(5):
        x = M + km * 1000 / (DT + 12) * (PW - 2 * M); d.line([(x, 1214), (x, 1234)], fill=SUAVE, width=3)
        d.text((x, 1244), "%d km" % km, font=F("Semibold", 36), fill=SUAVE, anchor="ma" if km else "la")
    legenda(d, M, 1340, F("Semibold", 36), por_linha=8, q=34)
    d.text((M, 1450), "Transecto BH · 26/11/2026 · câmera 360° dentro do veículo, recorte do para-brisa · meridianotecnologia.com.br", font=F("Semibold", 34), fill=SUAVE)
    p.save(O + "pecas/percurso-codigo-de-barras.png")

# ======================================================================= 6. uma camada por vez
def camadas(teste):
    CENAS = ["GSAB5445", "GSAB5576", "GSAB5226"]
    PASSOS = [("CÉU", [1], 0.6), ("EDIFICAÇÃO", [2], 1.6), ("VIA E CALÇADA", [3, 4], 2.6), ("VEGETAÇÃO", [0], 3.6)]
    DUR, PAN = 6.0, 120
    def prepara(nome):
        A, G, lum = cena(nome)
        cinza = np.repeat((lum * 62 + 10)[..., None], 3, 2) * np.array([0.85, 1.0, 0.93], np.float32)
        return A, G, cinza, IND[nome]
    def quadro(dd, tau):
        A, G, cinza, c = dd; x = int(PAN * tau / DUR); a, g, z = A[:, x:x + W], G[:, x:x + W], cinza[:, x:x + W]
        M = np.zeros(g.shape, np.float32); rot = ("O QUE SOBRA SEM AS CLASSES", ""); 
        for nome, ks, t0 in PASSOS:
            k = max(0.0, min(1.0, (tau - t0) / 0.4))
            if k > 0: M = np.maximum(M, np.isin(g, ks) * k); rot = (nome, pct(sum(c[q] for q in ks)))
        kf = max(0.0, min(1.0, (tau - 4.9) / 0.5))
        if kf > 0: M = np.maximum(M, kf); rot = ("TUDO JUNTO", "") if kf > 0.5 else rot
        f = z + (a - z) * M[..., None]
        im = Image.fromarray(veu(f)); d = ImageDraw.Draw(im); cabecalho(d, "Uma camada por vez")
        if tau < 0.6: return placa(im, [("A CENA, ANTES DAS CLASSES", F("Bold", 30), CLARO)])
        linhas = [(rot[0], F("Bold", 30), CLARO)] + ([(rot[1] + " da vista", F("Black", 76), VERDE if rot[0] == "VEGETAÇÃO" else CLARO)] if rot[1] else [])
        return placa(im, linhas)
    if teste:
        dd = prepara(CENAS[0])
        for t in (0.3, 1.2, 2.2, 3.2, 4.3, 5.7): quadro(dd, t).save(FR + "/teste_%s.jpg" % t, quality=90)
    else:
        por = int(DUR * FPS)
        for k, nome in enumerate(CENAS):
            dd = prepara(nome)
            for n in range(por): quadro(dd, n / FPS).save(FR + "/%04d.jpg" % (k * por + n), quality=93)
        fim = final()
        for n in range(int(2.6 * FPS)): fim.save(FR + "/%04d.jpg" % (len(CENAS) * por + n), quality=93)

# ======================================================================= 7. a cidade em contorno
def contorno(args):
    def quadro(i):
        nome = fotos[i]["f"]; im0 = Image.open(O + "web2/" + nome + ".jpg"); esc = H / im0.height; cw = W / esc
        x0 = max(0, min(im0.width - cw, im0.width * 0.52 - cw / 2))
        G = classes(nome, (W, H), (x0 / im0.width, 0, (x0 + cw) / im0.width, 1))
        f = np.array(FUNDO, np.float32) * 0.6 + PAL[G] * 0.17
        b = bordas(G, 2) | bordas(G, 4); f[b] = (232, 239, 235)
        im = Image.fromarray(veu(f)); d = ImageDraw.Draw(im); cabecalho(d, "A cidade em contorno")
        return placa(im, [("O QUE O MODELO DESENHA", F("Bold", 30), CLARO), ("km " + br(fotos[i]["d"] / 1000, 1), F("Black", 76), CLARO)])
    if args and args[0] == "teste":
        for i in (20, 157, 230): quadro(i).save(FR + "/teste_%s.jpg" % i, quality=90)
        return
    a, b = (int(args[0]), int(args[1])) if args else (0, len(fotos))
    for i in range(a, min(b, len(fotos))): quadro(i).save(FR + "/%04d.jpg" % i, quality=93)
    if b >= len(fotos):
        fim = final()
        for n in range(40): fim.save(FR + "/%04d.jpg" % (len(fotos) + n), quality=93)

# ======================================================================= 8. rua e satélite lado a lado
def duplo(args):
    b = json.load(open(O + "orbital/corredor.json")); cam = Image.open(O + "orbital/camada_ndvi_atual.png").convert("RGBA")
    fm = Image.new("RGBA", cam.size, (12, 21, 18, 255)); fm.alpha_composite(cam); cam = fm.convert("RGB"); mw, mh = cam.size
    my = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
    pxy = lambda lon, lat: ((lon - b["oeste"]) / (b["leste"] - b["oeste"]) * mw, (my(b["norte"]) - my(lat)) / (my(b["norte"]) - my(b["sul"])) * mh)
    ppm = mw / (6378137 * math.radians(b["leste"] - b["oeste"]) * math.cos(math.radians((b["norte"] + b["sul"]) / 2)))
    MRG = 320                                    # margem escura, para a janela caber nas pontas do trajeto
    larga = Image.new("RGB", (mw + 2 * MRG, mh + 2 * MRG), (12, 21, 18)); larga.paste(cam, (MRG, MRG)); cam = larga
    P = [(p[0] + MRG, p[1] + MRG) for p in (pxy(f["lon"], f["lat"]) for f in fotos)]
    # centro do mapa suavizado, para a janela não tremer
    def centro(i):
        ks = range(max(0, i - 6), min(len(P), i + 7)); return (sum(P[k][0] for k in ks) / len(ks), sum(P[k][1] for k in ks) / len(ks))
    IW, IH = 1080, 540; JW = 800 * ppm; JH = JW * IH / IW; esc = IW / JW
    Y_FOTO, Y_MAPA = 420, 1050
    base = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(base); cabecalho(d, "A rua e o satélite, lado a lado", 58)
    CICLO = 68                                   # imagens por ciclo real -> modelo -> real (15 por segundo)
    def quadro(i):
        nome = fotos[i]["f"]; im = base.copy(); dd = ImageDraw.Draw(im)
        ft, caixa = painel_foto(nome); fase = i % CICLO
        if fase >= 30:                           # a varredura entra pela esquerda e sai pela direita
            A = np.asarray(ft, np.float32); G = classes(nome, (IW, IH), caixa); lum = (A @ np.array([0.299, 0.587, 0.114], np.float32)) / 255
            B = np.clip(PAL[G] * (0.42 + 0.78 * lum[..., None]), 0, 255); bd = bordas(G, 2); B[bd] = B[bd] * 0.35 + 255 * 0.65
            xa = 0 if fase >= 36 else int((fase - 30) / 6 * IW); xb = IW if fase < 62 else int((1 - (fase - 62) / 6) * IW)
            if fase < 36: xa, xb = 0, xa
            A[:, xa:xb] = B[:, xa:xb]; ft = Image.fromarray(A.astype(np.uint8))
            for xl in ((xb,) if fase < 36 or fase >= 62 else ()):
                ImageDraw.Draw(ft).line([(xl, 0), (xl, IH)], fill=(200, 255, 215), width=5)
        im.paste(ft, (0, Y_FOTO))
        cx, cy = centro(i); bx = (cx - JW / 2, cy - JH / 2, cx + JW / 2, cy + JH / 2)
        mp = cam.resize((IW, IH), Image.NEAREST, box=bx); dm = ImageDraw.Draw(mp)
        rota = [((p[0] - bx[0]) * esc, (p[1] - bx[1]) * esc) for p in P]
        dm.line(rota, fill=(12, 21, 18), width=12, joint="curve"); dm.line(rota, fill=(255, 255, 255), width=5, joint="curve")
        p = rota[i]; dm.ellipse([p[0] - 18, p[1] - 18, p[0] + 18, p[1] + 18], fill=MARCA, outline=(255, 255, 255), width=5)
        im.paste(mp, (0, Y_MAPA))
        dist = fotos[i]["d"]; v = interp(lambda s: s["comp"][0], dist); nd = interp(lambda s: s["ndvi"], dist)
        n = pct(v); dd.text((60, 312), n, font=F("Black", 84), fill=VERDE)
        dd.text((60 + dd.textlength(n, font=F("Black", 84)) + 22, 352), "de verde visto da rua", font=F("Semibold", 33), fill=CLARO)
        n = br(nd, 2); dd.text((60, 958), n, font=F("Black", 72), fill=C_NDVI)
        dd.text((60 + dd.textlength(n, font=F("Black", 72)) + 22, 990), "NDVI do satélite, pixels de 10 m", font=F("Semibold", 33), fill=CLARO)
        dd.text((W - 60, 352), "km " + br(dist / 1000, 1), font=F("Bold", 34), fill=SUAVE, anchor="ra")
        dd.text((60, Y_MAPA + IH + 18), "Sentinel-2, mediana de dez/2025 a nov/2026 · mais escuro: mais vegetação", font=F("Semibold", 26), fill=SUAVE)
        return im
    if args and args[0] == "teste":
        for i in (20, 33, 50, 233): quadro(i).save(FR + "/teste_%s.jpg" % i, quality=90)
        return
    a, bb = (int(args[0]), int(args[1])) if args else (0, len(fotos))
    for i in range(a, min(bb, len(fotos))): quadro(i).save(FR + "/%04d.jpg" % i, quality=93)
    if bb >= len(fotos):
        fim = final()
        for n in range(40): fim.save(FR + "/%04d.jpg" % (len(fotos) + n), quality=93)

if __name__ == "__main__":
    resto = sys.argv[2:]
    if nome_peca == "barras": barras(bool(resto))
    elif nome_peca == "camadas": camadas(bool(resto))
    elif nome_peca == "contorno": contorno(resto)
    elif nome_peca == "duplo": duplo(resto)
    print("ok", nome_peca, resto)
