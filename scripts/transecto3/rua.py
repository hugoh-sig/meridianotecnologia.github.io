"""Medidas da rua, edição 2 (câmera no teto): da foto 360° ao mapa de classes da esfera.

Para cada foto útil: cinco vistas em perspectiva (frente, direita, trás, esquerda, cima; 100° de
campo, 1024 px) -> segmentação de cada vista -> remontagem num mapa equirretangular de classes
(2048x1024) -> medidas ponderadas por ângulo sólido, sem os pixels do próprio veículo.

Uso:  python3 rua.py MODELO INICIO FIM        (MODELO: bisenet | hf:<nome no Hugging Face>)
      python3 rua.py MODELO teste ARQ1 ARQ2   (grava pranchas de conferência em _tmp/)
Raiz dos dados: variável TRANSECTO_RAIZ (padrão ~/mnt/2026-12-01)."""
import csv, os, sys, time
import numpy as np, cv2
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"

def le_dcim(caminho, modo):
    """Edição 3: a câmera foi montada virada para trás; gira a foto 180° em torno do eixo vertical."""
    im = cv2.imread(caminho, modo); return None if im is None else np.ascontiguousarray(np.roll(im, im.shape[1] // 2, axis=1))
N, FOV, EW, EH = 1024, 100.0, 2048, 1024
GRUPOS = ["arvore", "ceu", "edificacao", "via", "calcada", "veiculos", "pessoas", "mobiliario", "veg_baixa", "outros"]
PROPRIO, FORA = 254, 255
# contorno do veículo no equirretangular, em fração da largura e da altura (medido na mediana de 48 fotos)
VEIC = [(0, 318), (150, 318), (152, 338), (235, 350), (415, 274), (545, 274), (725, 338), (775, 338), (778, 318), (960, 318)]
VISTAS = [("frente", 0, 0), ("direita", 90, 0), ("tras", 180, 0), ("esquerda", 270, 0), ("cima", 0, 90)]

def base(yaw, pit):
    y, p = np.radians(yaw), np.radians(pit)
    f = np.array([np.cos(p) * np.sin(y), np.sin(p), np.cos(p) * np.cos(y)]); r = np.array([np.cos(y), 0, -np.sin(y)]); return f, r, np.cross(f, r)
TG = np.tan(np.radians(FOV / 2))
def mapa_vista(yaw, pit, w, h):
    """Para cada pixel da vista, a posição correspondente na foto equirretangular (w x h)."""
    f, r, u = base(yaw, pit); c = (2 * (np.arange(N) + .5) / N - 1) * TG; a, b = np.meshgrid(c, -c)
    d = f[None, None] + a[..., None] * r + b[..., None] * u; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    ya = np.arctan2(d[..., 0], d[..., 2]); pi = np.arcsin(d[..., 1])
    return ((ya / (2 * np.pi) + .5) * w - .5).astype(np.float32), ((.5 - pi / np.pi) * h - .5).astype(np.float32)
# esfera -> vista: para cada pixel do mapa final, de qual vista e de que pixel vem a classe
ya = ((np.arange(EW) + .5) / EW - .5) * 2 * np.pi; pi_ = (.5 - (np.arange(EH) + .5) / EH) * np.pi
YA, PI = np.meshgrid(ya, pi_); DIR = np.stack([np.cos(PI) * np.sin(YA), np.sin(PI), np.cos(PI) * np.cos(YA)], -1)
ORIG = np.full((EH, EW), -1, np.int8); IDX = np.zeros((EH, EW, 2), np.int32); melhor = np.full((EH, EW), -1.0)
for k, (_, yaw, pit) in enumerate(VISTAS):
    f, r, u = base(yaw, pit); z = DIR @ f
    with np.errstate(divide="ignore", invalid="ignore"):
        a, b = (DIR @ r) / z, (DIR @ u) / z
    ok = (z > 0) & (np.abs(a) <= TG * .985) & (np.abs(b) <= TG * .985)
    pref = z + (0.25 if k == 4 else 0) * (PI > np.radians(42))            # acima de 42°, prefere a vista de cima
    usa = ok & (pref > melhor); melhor[usa] = pref[usa]; ORIG[usa] = k
    IDX[usa, 0] = np.clip(((a[usa] / TG + 1) / 2 * N).astype(int), 0, N - 1); IDX[usa, 1] = np.clip(((-b[usa] / TG + 1) / 2 * N).astype(int), 0, N - 1)
m = np.zeros((480, 960), np.uint8); cv2.fillPoly(m, [np.array(VEIC + [(960, 480), (0, 480)], np.int32)], 1)
VEICULO = cv2.resize(m, (EW, EH), interpolation=cv2.INTER_NEAREST).astype(bool)
ANG = np.cos(PI)                                                          # ângulo sólido de cada pixel
AZ = np.degrees(YA); EL = np.degrees(PI)

# ---------------- modelos
def carrega(modelo):
    import torch
    if modelo == "bisenet":
        sys.path.insert(0, os.path.expanduser("~/work/models")); import bisenetv2 as B
        B.BiSeNetV2.load_pretrain = lambda self: None
        net = B.BiSeNetV2(19, aux_mode="eval"); net.head = B.SegmentHead(128, 1024, 19, up_factor=8, aux=False)
        net.load_state_dict(torch.load(os.path.expanduser("~/work/models/bisenetv2_city.pth"), map_location="cpu", weights_only=True), strict=False); net.eval()
        MEAN = np.array([0.3257, 0.3690, 0.3223], np.float32); STD = np.array([0.2112, 0.2148, 0.2115], np.float32)
        lut = np.full(256, 9, np.uint8)
        for g, ks in {0: [8], 8: [9], 1: [10], 2: [2, 3, 4], 3: [0], 4: [1], 5: range(13, 19), 6: [11, 12], 7: [5, 6, 7]}.items():
            for c in ks: lut[c] = g
        def seg(bgr):
            x = bgr[:, :, ::-1].astype(np.float32) / 255; x = torch.from_numpy(((x - MEAN) / STD).transpose(2, 0, 1)[None].copy())
            with torch.no_grad():
                lo = net(x)[0]; lo = lo + torch.flip(net(torch.flip(x, [3]))[0], [3])
            return lut[lo.argmax(1)[0].numpy().astype(np.uint8)]
        return seg
    if modelo.startswith("hf:"):
        from transformers import AutoModelForSemanticSegmentation
        nome = modelo[3:]; net = AutoModelForSemanticSegmentation.from_pretrained(nome).eval()
        dev = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"; net.to(dev)
        lado = 640 if "640" in nome else 512 if "512" in nome else 1024       # lado de treino do modelo
        MEAN = np.array([0.485, 0.456, 0.406], np.float32); STD = np.array([0.229, 0.224, 0.225], np.float32)   # ImageNet
        nomes = {int(k): v.lower() for k, v in net.config.id2label.items()}
        REGRAS = [(0, ["tree", "palm", "vegetation"]), (8, ["grass", "plant", "flower", "terrain", "field"]), (1, ["sky"]),
                  (2, ["building", "house", "skyscraper", "wall", "fence", "bridge", "tower", "awning", "railing", "tunnel", "door", "windowpane", "column", "stairs", "stairway", "hovel"]),
                  (3, ["road", "path", "runway"]), (4, ["sidewalk", "pavement"]),
                  (5, ["car", "truck", "bus", "van", "motorcycle", "bicycle", "bike", "minibike", "train", "trailer", "caravan"]), (6, ["person", "rider"]),
                  (7, ["pole", "traffic", "streetlight", "signboard", "sign", "light", "bench", "hydrant", "ashcan", "booth"])]
        lut = np.full(max(nomes) + 1, 9, np.uint8)
        for k, v in nomes.items():
            for g, chaves in REGRAS:
                if any(c in v.replace(",", " ").replace(";", " ").split() or c == v for c in chaves): lut[k] = g; break
        print("classes sem grupo:", sorted(v for k, v in nomes.items() if lut[k] == 9)[:40])
        def seg(bgr):
            x = cv2.resize(bgr, (lado, lado), interpolation=cv2.INTER_AREA) if bgr.shape[0] != lado else bgr
            x = torch.from_numpy(((x[:, :, ::-1].astype(np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1)[None].copy()).to(dev)
            with torch.no_grad():
                lo = net(pixel_values=x).logits
                if os.environ.get("ESPELHO", "1") != "0": lo = lo + torch.flip(net(pixel_values=torch.flip(x, [3])).logits, [3])
            lo = torch.nn.functional.interpolate(lo, size=bgr.shape[:2], mode="bilinear", align_corners=False)
            return lut[lo.argmax(1)[0].cpu().numpy()]
        return seg
    raise SystemExit("modelo desconhecido: " + modelo)

_mapas = {}
def vistas(caminho):
    eq = le_dcim(caminho, cv2.IMREAD_REDUCED_COLOR_2); h, w = eq.shape[:2]
    if (w, h) not in _mapas: _mapas[(w, h)] = [mapa_vista(y, p, w, h) for _, y, p in VISTAS]
    return eq, [cv2.remap(eq, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) for mx, my in _mapas[(w, h)]]
def esfera(rot):
    e = np.full((EH, EW), FORA, np.uint8)
    for k in range(len(VISTAS)):
        s = ORIG == k; e[s] = rot[k][IDX[s, 1], IDX[s, 0]]
    e[VEICULO] = PROPRIO; return e
def medidas(e):
    val = e < 250
    def frac(sel, grupos, peso=ANG):
        den = (peso * (sel & val)).sum(); return float((peso * (sel & val & np.isin(e, grupos))).sum() / den) if den > 0 else float("nan")
    faixa = (EL >= -30) & (EL <= 60); frente = (np.abs(AZ) <= 78) & (EL >= -14) & (EL <= 70); cima = EL > 0
    r = {"verde": frac(faixa, [0, 8]), "verde_frente": frac(frente, [0, 8]), "arvore": frac(faixa, [0]), "veg_baixa": frac(faixa, [8]),
         "ceu": frac(faixa, [1]), "edificacao": frac(faixa, [2]), "via": frac(faixa, [3]), "calcada": frac(faixa, [4]), "veiculos": frac(faixa, [5]),
         "pessoas": frac(faixa, [6]), "mobiliario": frac(faixa, [7]), "outros": frac(faixa, [9]),
         "svf": frac(cima, [1], ANG * np.sin(np.clip(PI, 0, None))),
         "copa_no_ceu": frac(cima, [0, 8], ANG * np.sin(np.clip(PI, 0, None))), "edif_no_ceu": frac(cima, [2], ANG * np.sin(np.clip(PI, 0, None)))}
    return {k: round(v, 4) for k, v in r.items()}
COR = np.array([(35, 142, 107), (180, 130, 70), (90, 90, 90), (128, 64, 128), (232, 35, 244), (142, 0, 0), (60, 20, 220), (30, 170, 250), (152, 251, 152), (200, 200, 200)] + [(0, 0, 0)] * 246, np.uint8)
COR[PROPRIO] = (40, 40, 40)

if __name__ == "__main__":
    modelo = sys.argv[1]; etq = modelo.replace("hf:", "").replace("/", "_"); seg = carrega(modelo)
    F = [r for r in csv.DictReader(open(T + "/trilha/fotos.csv")) if r["manter"] == "True"]
    if os.environ.get("LISTA"):                                           # restringe a uma lista de arquivos (um por linha)
        so = set(open(os.environ["LISTA"]).read().split()); F = [r for r in F if r["arquivo"] in so]
    if sys.argv[2] == "teste":
        os.makedirs(T + "/_tmp", exist_ok=True)
        for nome in sys.argv[3:]:
            r = next(x for x in F if x["arquivo"].startswith(nome)); t0 = time.time()
            eq, vs = vistas("%s/DCIM/%s/%s" % (RAIZ, r["pasta"], r["arquivo"])); t1 = time.time()
            e = esfera([seg(v) for v in vs]); t2 = time.time(); print(nome, "vistas %.1fs seg %.1fs" % (t1 - t0, t2 - t1), medidas(e))
            a = cv2.resize(eq, (EW, EH)); cv2.imwrite(T + "/_tmp/%s_%s.jpg" % (nome, etq), np.vstack([a, cv2.addWeighted(a, .3, COR[e], .7, 0)])[::2, ::2], [cv2.IMWRITE_JPEG_QUALITY, 82])
    else:
        a, b = int(sys.argv[2]), int(sys.argv[3]); od = T + "/mapas/" + etq; os.makedirs(od, exist_ok=True); os.makedirs(T + "/rua", exist_ok=True)
        fcsv = T + "/rua/indicadores_fotos_%s.csv" % etq; feitos = {x["arquivo"] for x in csv.DictReader(open(fcsv))} if os.path.exists(fcsv) else set()
        fo = open(fcsv, "a", newline=""); w = None; t0 = time.time(); n = 0
        for r in F[a:b]:
            if r["arquivo"] in feitos: continue
            eq, vs = vistas("%s/DCIM/%s/%s" % (RAIZ, r["pasta"], r["arquivo"])); e = esfera([seg(v) for v in vs]); m = {"arquivo": r["arquivo"], **medidas(e)}
            cv2.imwrite(od + "/" + r["arquivo"][:8] + ".png", e)
            if w is None:
                w = csv.DictWriter(fo, list(m))
                if not feitos: w.writeheader()
            w.writerow(m); fo.flush(); n += 1
            if time.time() - t0 > float(os.environ.get("LIMITE_S", "1e9")): break
        print("feitas agora", n, "| total", len(feitos) + n, "de", len(F), "| %.1f s por foto" % ((time.time() - t0) / max(n, 1)))
