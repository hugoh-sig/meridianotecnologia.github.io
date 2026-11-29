"""Vídeos da edição 2, a partir das imagens já borradas (web_todas/, 789 faixas panorâmicas).
  python3 video2.py abertura      -> vídeo de abertura da home (1280x720, 25 s, sem som)
  python3 video2.py subida A B    -> quadros do vertical "A subida" (1080x1920), fotos A..B
Os quadros vão para ~/work/v2_<nome>; a montagem é feita com ffmpeg."""
import csv, json, math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-11-28")); T = RAIZ + "/_transecto"
F = [r for r in csv.DictReader(open(T + "/trilha/fotos.csv")) if r["manter"] == "True"]
L = {int(l["seg"]): l for l in csv.DictReader(open(T + "/cruzamento/segmentos.csv"))}
fonte = lambda n, s: ImageFont.truetype("/usr/share/fonts/truetype/lato/Lato-%s.ttf" % n, s)
FUNDO, CLARO, SUAVE, VERDE, LARANJA, TURQ = (20, 33, 28), (232, 239, 235), (175, 192, 184), (122, 201, 110), (242, 154, 74), (91, 191, 176)
def pano(i): return cv2.imread(T + "/web_todas/" + F[i]["arquivo"][:8] + ".jpg")
def frente(im, larg, alt, topo=120):
    """Recorte para a frente do veículo (centro da faixa), na proporção pedida."""
    h = im.shape[0] - topo; w = int(h * larg / alt); x0 = (im.shape[1] - w) // 2
    return cv2.resize(im[topo:, x0:x0 + w], (larg, alt), interpolation=cv2.INTER_CUBIC)

def abertura():
    out = os.path.expanduser("~/work/v2_abertura"); os.makedirs(out, exist_ok=True)
    ini = min(i for i, r in enumerate(F) if r["trecho"] == "1"); fim = ini + 374; n = 0; ant = None  # 375 fotos seguidas do segundo trecho
    for i in range(ini, fim + 1):
        a = frente(pano(i), 1280, 720)
        if ant is not None: cv2.imwrite(out + "/%04d.jpg" % n, cv2.addWeighted(ant, .5, a, .5, 0), [cv2.IMWRITE_JPEG_QUALITY, 92]); n += 1
        cv2.imwrite(out + "/%04d.jpg" % n, a, [cv2.IMWRITE_JPEG_QUALITY, 92]); n += 1; ant = a
    cv2.imwrite(T + "/video/abertura2-capa.jpg", frente(pano(next(i for i, r in enumerate(F) if r["seg"] == "128")), 1280, 720), [cv2.IMWRITE_JPEG_QUALITY, 86])
    cv2.imwrite(T + "/video/abertura2-capa-800.jpg", cv2.resize(frente(pano(next(i for i, r in enumerate(F) if r["seg"] == "128")), 1280, 720), (800, 450), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 84])
    print("abertura:", n, "quadros; fotos", ini, "a", fim, F[ini]["hora"], F[fim]["hora"])

def subida(a, b):
    out = os.path.expanduser("~/work/v2_subida"); os.makedirs(out, exist_ok=True); W, H = 1080, 1920
    segs = sorted(L); dist = {s: json.loads("0") for s in segs}
    prop = {f["properties"]["seg"]: f["properties"] for f in json.load(open(T + "/trilha/segmentos.geojson"))["features"]}
    xs = [prop[s]["dist_ini_m"] for s in segs]; alt = [float(L[s]["altitude_dem_m"]) for s in segs]; lst = [float(L[s]["lst_atual"]) for s in segs]; ver = [float(L[s]["rua_verde"]) for s in segs]
    DT = xs[-1] + 50; GX, GW, GY, GH = 60, 960, 1370, 340
    gx = lambda d: GX + d / DT * GW; ga = lambda v: GY + GH - (v - 830) / (1140 - 830) * GH; gt = lambda v: GY + GH - (v - 27) / (35.5 - 27) * GH
    base = Image.new("RGB", (W, H), FUNDO); d = ImageDraw.Draw(base)
    d.text((60, 150), "TRANSECTO BH · EDIÇÃO 2", font=fonte("Black", 32), fill=CLARO); d.text((W - 60, 154), "meridianotecnologia.com.br", font=fonte("Semibold", 28), fill=SUAVE, anchor="ra")
    d.text((60, 214), "280 m de subida", font=fonte("Black", 74), fill=CLARO); d.text((60, 310), "Quanto mais alto, mais fria a superfície.", font=fonte("Semibold", 36), fill=SUAVE)
    # perfil: área de altitude e linha de temperatura, com quebra no vazio da câmera
    partes = [[]]
    for k, s in enumerate(segs):
        if k and L[s]["trecho"] != L[segs[k - 1]]["trecho"]: partes.append([])
        partes[-1].append(k)
    for p in partes:
        d.polygon([(gx(xs[p[0]]), GY + GH)] + [(gx(xs[k] + 25), ga(alt[k])) for k in p] + [(gx(xs[p[-1]] + 50), GY + GH)], fill=(34, 62, 56))
        d.line([(gx(xs[k] + 25), ga(alt[k])) for k in p], fill=TURQ, width=4); d.line([(gx(xs[k] + 25), gt(lst[k])) for k in p], fill=LARANJA, width=4)
    d.text((GX, GY - 60), "ALTITUDE", font=fonte("Bold", 26), fill=TURQ); d.text((GX + 190, GY - 60), "TEMPERATURA DE SUPERFÍCIE", font=fonte("Bold", 26), fill=LARANJA)
    d.text((GX, GY + GH + 12), "0 km", font=fonte("Semibold", 24), fill=SUAVE); d.text((GX + GW, GY + GH + 12), ("%.1f km" % (DT / 1000)).replace(".", ","), font=fonte("Semibold", 24), fill=SUAVE, anchor="ra")
    for i in range(a, min(b, len(F))):
        r = F[i]; s = int(r["seg"]); l = L.get(s)
        if l is None: continue
        im = base.copy(); im.paste(Image.fromarray(frente(pano(i), 1080, 640, topo=40)[:, :, ::-1]), (0, 420)); dd = ImageDraw.Draw(im)
        x = gx(float(r["dist_pub_m"])); dd.line([(x, GY - 6), (x, GY + GH + 6)], fill=CLARO, width=3)
        dd.ellipse([x - 9, ga(float(l["altitude_dem_m"])) - 9, x + 9, ga(float(l["altitude_dem_m"])) + 9], fill=TURQ, outline=CLARO, width=3)
        dd.ellipse([x - 9, gt(float(l["lst_atual"])) - 9, x + 9, gt(float(l["lst_atual"])) + 9], fill=LARANJA, outline=CLARO, width=3)
        for k, (rot, val, cor) in enumerate((("altitude", "{:,.0f} m".format(float(l["altitude_dem_m"])).replace(",", "."), TURQ), ("superfície", ("%.1f °C" % float(l["lst_atual"])).replace(".", ","), LARANJA), ("verde na vista", "%d%%" % round(float(l["rua_verde"]) * 100), VERDE))):
            dd.text((60 + k * 330, 1106), val, font=fonte("Black", 64), fill=cor); dd.text((60 + k * 330, 1184), rot, font=fonte("Semibold", 28), fill=SUAVE)
        im.save(out + "/%04d.jpg" % i, quality=92)
    if b >= len(F):
        fim = Image.new("RGB", (W, H), FUNDO); dd = ImageDraw.Draw(fim); y = 660
        for ln in ("273 trechos,", "a rua e o satélite", "na mesma medida"): dd.text((W / 2, y), ln, font=fonte("Black", 72), fill=CLARO, anchor="ma"); y += 96
        dd.text((W / 2, y + 60), "Correlação de 0,93 entre o verde da rua e o do satélite", font=fonte("Semibold", 34), fill=SUAVE, anchor="ma")
        dd.text((W / 2, y + 160), "meridianotecnologia.com.br", font=fonte("Bold", 50), fill=VERDE, anchor="ma")
        for k in range(75): fim.save(out + "/%04d.jpg" % (len(F) + k), quality=92)
    print("subida: fotos", a, "a", min(b, len(F)))

if __name__ == "__main__":
    if sys.argv[1] == "abertura": abertura()
    elif sys.argv[1] == "subida": subida(int(sys.argv[2]), int(sys.argv[3]))
