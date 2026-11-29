"""Vídeos verticais 2 e 3 (1080x1920): um trecho visto da rua e de cima.
  python3 vertical2.py arvore   -> trecho 44, "Uma árvore, duas medidas"
  python3 vertical2.py parque   -> trecho 62, "O parque que a rua não alcança"
Usa só as imagens já borradas (web2/), as máscaras, a camada de altura das árvores e os
parques municipais (IDE-BHGEO). Os números vêm de transecto/dados/fichas.json."""
import json, math, os, sys
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
O = os.path.expanduser("~/mnt/2026-11-26/_transecto/")
W, H, FPS = 1080, 1920, 30
F = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf" % n, s)
FUNDO, CLARO, SUAVE, VERDE, COPA, MARCA = (20, 33, 28), (232, 239, 235), (159, 179, 170), (122, 201, 110), (91, 191, 176), (255, 90, 60)
CASOS = {
    "arvore": dict(seg=44, titulo="Uma árvore, duas medidas", n_aprox=13, janela_m=420,
                   fim=["Da rua, uma árvore junto à pista", "ocupa 41% da vista.", "De cima, é um décimo da área."]),
    "parque": dict(seg=62, titulo="O parque que a rua não alcança", n_aprox=13, janela_m=520,
                   fim=["De cima, o parque está a 12 metros.", "Da pista, sobre o viaduto,", "vê-se concreto e céu."]),
}
caso = sys.argv[1]; C = CASOS[caso]
FR = os.path.expanduser("~/work/v_" + caso); os.makedirs(FR, exist_ok=True)
T = json.load(open(O + "pacote_site/transecto/dados/transecto.json")); fotos = T["fotos"]
S = json.load(open(O + "pacote_site/transecto/dados/fichas.json"))["segs"][C["seg"]]
ref = next(i for i, f in enumerate(fotos) if f["f"] == S["foto"])
seq = list(range(ref - C["n_aprox"], ref + 1))

# ---- painéis de imagem (2:1)
IW, IH, CORTE = 1080, 540, 30
Y_FOTO, Y_MAPA = 440, 1100
CL = [(107, 142, 35), (70, 130, 180), (90, 90, 90), (128, 64, 128), (244, 35, 232), (0, 0, 142), (220, 20, 60), (250, 170, 30)]
GRUPO = {0: 3, 1: 4, 2: 2, 3: 2, 4: 2, 5: 7, 6: 7, 7: 7, 8: 0, 9: 0, 10: 1, 11: 6, 12: 6, **{k: 5 for k in range(13, 19)}}
LUT = []
for k in range(256):
    LUT += list(CL[GRUPO[k]]) if k in GRUPO else [0, 0, 0]
def painel(im, filtro):
    im = im.resize((IW, round(IW * im.height / im.width)), filtro); return im.crop((0, CORTE, IW, CORTE + IH))
def foto(i): return painel(Image.open(O + "web2/" + fotos[i]["f"] + ".jpg").convert("RGB"), Image.LANCZOS)
def mascara(i):
    m = Image.open(O + "pacote_site/transecto/masc/" + fotos[i]["f"] + ".png").convert("P"); m.putpalette(LUT)
    return painel(m.convert("RGB"), Image.NEAREST)
FOTOS = {i: foto(i) for i in seq}; MASC = mascara(ref)

# ---- mapa de cima: recorte da camada de altura das árvores
b = json.load(open(O + "orbital/corredor.json")); cam = Image.open(O + "orbital/camada_altura_dossel.png").convert("RGBA")
fundo_mapa = Image.new("RGBA", cam.size, (12, 21, 18, 255)); fundo_mapa.alpha_composite(cam); cam = fundo_mapa.convert("RGB")
mw, mh = cam.size
my = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))
def pxy(lon, lat): return ((lon - b["oeste"]) / (b["leste"] - b["oeste"]) * mw, (my(b["norte"]) - my(lat)) / (my(b["norte"]) - my(b["sul"])) * mh)
larg_m = 6378137 * math.radians(b["leste"] - b["oeste"]) * math.cos(math.radians((b["norte"] + b["sul"]) / 2))
ppm = mw / larg_m                                   # pixels da camada por metro
do_seg = [pxy(f["lon"], f["lat"]) for f in fotos if f["s"] == C["seg"]]
cx = sum(p[0] for p in do_seg) / len(do_seg); cy = sum(p[1] for p in do_seg) / len(do_seg)
jw = C["janela_m"] * ppm; jh = jw * IH / IW; esc = IW / jw
x0, y0 = cx - jw / 2, cy - jh / 2
def mp(lon, lat): p = pxy(lon, lat); return ((p[0] - x0) * esc, (p[1] - y0) * esc)
mapa = cam.crop((round(x0), round(y0), round(x0 + jw), round(y0 + jh))).resize((IW, IH), Image.NEAREST)
dm = ImageDraw.Draw(mapa, "RGBA")
for ft in json.load(open(O + "orbital/parques_municipais.geojson"))["features"]:
    g = ft["geometry"]; polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for pol in polis:
        pts = [mp(x, y) for x, y in pol[0]]
        if max(p[0] for p in pts) < 0 or min(p[0] for p in pts) > IW or max(p[1] for p in pts) < 0 or min(p[1] for p in pts) > IH: continue
        dm.line(pts + [pts[0]], fill=VERDE + (255,), width=6)
if caso == "parque":
    dm.text((IW - 28, IH - 54), "PARQUE MUNICIPAL", font=F("Black", 28), fill=(27, 77, 62, 255), anchor="ra")
rota = [mp(f["lon"], f["lat"]) for f in fotos]
dm.line(rota, fill=(12, 21, 18, 255), width=12, joint="curve"); dm.line(rota, fill=(255, 255, 255, 255), width=5, joint="curve")
SEGPTS = [mp(f["lon"], f["lat"]) for f in fotos if abs(f["s"] - C["seg"]) <= 0]
if len(SEGPTS) < 2:
    k = ref; SEGPTS = [rota[k - 1], rota[k], rota[k + 1]]
RAIO = 30 * ppm * esc                                # entorno de 30 m, em pixels do painel

def mapa_quadro(i_foto, a_entorno):
    m = mapa.copy()
    if a_entorno > 0:
        cam2 = Image.new("RGBA", m.size, (0, 0, 0, 0)); d2 = ImageDraw.Draw(cam2)
        d2.line(SEGPTS, fill=(255, 255, 255, 255), width=int(2 * RAIO), joint="curve")
        for p in (SEGPTS[0], SEGPTS[-1]): d2.ellipse([p[0] - RAIO, p[1] - RAIO, p[0] + RAIO, p[1] + RAIO], fill=(255, 255, 255, 255))
        forma = cam2.getchannel("A")                     # entorno como forma única, sem sobreposição
        cor = Image.new("RGBA", m.size, MARCA + (0,)); cor.putalpha(forma.point(lambda v: int(v * 0.30 * a_entorno)))
        m = Image.alpha_composite(m.convert("RGBA"), cor).convert("RGB")
    d = ImageDraw.Draw(m); p = rota[i_foto]
    d.ellipse([p[0] - 17, p[1] - 17, p[0] + 17, p[1] + 17], fill=MARCA, outline=(255, 255, 255), width=5)
    return m

def mistura(c, a): return tuple(int(FUNDO[k] + (c[k] - FUNDO[k]) * a) for k in range(3))
def br(v, c): return ("%.*f" % (c, v)).replace(".", ",")
base = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(base)
d.text((60, 150), "TRANSECTO BH", font=F("Black", 32), fill=CLARO)
d.text((W - 60, 154), "meridianotecnologia.com.br", font=F("Semibold", 28), fill=SUAVE, anchor="ra")
ft = F("Black", 64 if len(C["titulo"]) < 27 else 58); d.text((60, 214), C["titulo"], font=ft, fill=CLARO)

def linha_dado(dd, y, numero, texto, cor, a):
    if a <= 0: return
    dd.text((60, y), numero, font=F("Black", 84), fill=mistura(cor, a))
    dd.text((60 + dd.textlength(numero, font=F("Black", 84)) + 22, y + 40), texto, font=F("Semibold", 33), fill=mistura(CLARO, a))

rampa = lambda t, t0, dur: max(0.0, min(1.0, (t - t0) / dur))
T_APROX = 3.6; T_TOTAL = 14.0; T_FIM = 3.6
def quadro(t):
    im = base.copy(); dd = ImageDraw.Draw(im)
    k = min(len(seq) - 1, int(t / T_APROX * len(seq))); i = seq[k]
    f = FOTOS[i]
    am = rampa(t, 5.2, 0.7) - rampa(t, 7.6, 0.7)            # máscara entra e sai
    if am > 0: f = Image.blend(f, MASC, am * 0.92)
    im.paste(f, (0, Y_FOTO))
    linha_dado(dd, 312, "%d%%" % math.floor(S["comp"][0] * 100 + 0.5), "do que se vê da rua é verde", VERDE, rampa(t, 3.8, 0.6))
    if rampa(t, 3.8, 0.6) <= 0:
        dd.text((60, 352), "km " + br(fotos[i]["d"] / 1000, 2), font=F("Bold", 36), fill=SUAVE)
    im.paste(mapa_quadro(i, rampa(t, 8.6, 0.6)), (0, Y_MAPA))
    a2 = rampa(t, 9.2, 0.6)
    linha_dado(dd, 990, br(S["copa"] * 100, 1 if caso == "arvore" else 0) + "%", "da área ao redor é copa de árvore", COPA, a2)
    if a2 <= 0:
        dd.text((60, 1040), "DE CIMA · ALTURA DAS ÁRVORES, 1 M", font=F("Bold", 26), fill=SUAVE)
    if a2 > 0:
        extra = "NDVI " + br(S["ndvi"], 2) + ("   ·   parque municipal a %d m" % S["dparque"] if caso == "parque" else "   ·   entorno de 30 m do trecho")
        dd.text((60, Y_MAPA + IH + 18), extra, font=F("Semibold", 30), fill=mistura(SUAVE, a2))
    return im

def final():
    im = Image.new("RGB", (W, H), FUNDO); dd = ImageDraw.Draw(im); y = 640
    for ln in C["fim"]:
        dd.text((W / 2, y), ln, font=F("Black", 56), fill=CLARO, anchor="ma"); y += 80
    dd.text((W / 2, y + 60), "A rua e o satélite na mesma medida", font=F("Semibold", 40), fill=SUAVE, anchor="ma")
    dd.text((W / 2, y + 150), "meridianotecnologia.com.br", font=F("Bold", 50), fill=VERDE, anchor="ma")
    return im

if __name__ == "__main__":
    if len(sys.argv) > 2:                      # quadros de teste, em segundos
        for t in sys.argv[2:]:
            quadro(float(t)).save(FR + "/teste_%s.jpg" % t, quality=90)
        final().save(FR + "/teste_fim.jpg", quality=90)
    else:
        n = 0
        for n in range(int(T_TOTAL * FPS)):
            quadro(n / FPS).save(FR + "/%04d.jpg" % n, quality=93)
        fim = final()
        for k in range(int(T_FIM * FPS)):
            fim.save(FR + "/%04d.jpg" % (n + 1 + k), quality=93)
    print("ok", caso, ref, round(RAIO), round(esc, 2))
