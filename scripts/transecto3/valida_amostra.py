"""Amostra para validar a segmentação (protocolo, seção 5).
30 fotos úteis (10 por terço do percurso, semente fixa) x 40 pontos sorteados com probabilidade
proporcional ao ângulo sólido, na região usada pelas medidas (elevação de -30° a +90°), fora do
veículo. Gera validacao/img/*.jpg (recorte em perspectiva centrado no ponto), validacao/pontos.csv
e validacao/index.html (página local para classificar; nada é enviado a lugar nenhum)."""
import csv, json, os, random
import numpy as np, cv2
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"

def le_dcim(caminho, modo):
    """Edição 3: a câmera foi montada virada para trás; gira a foto 180° em torno do eixo vertical."""
    im = cv2.imread(caminho, modo); return None if im is None else np.ascontiguousarray(np.roll(im, im.shape[1] // 2, axis=1))
SEMENTE, N_FOTOS, N_PONTOS, LADO, FOV = 20261201, 21, 30, 560, 70.0
VEIC = [(0, 318), (150, 318), (152, 338), (235, 350), (415, 274), (545, 274), (725, 338), (775, 338), (778, 318), (960, 318)]
m = np.zeros((480, 960), np.uint8); cv2.fillPoly(m, [np.array(VEIC + [(960, 480), (0, 480)], np.int32)], 1)
def no_veiculo(az, el): return bool(m[min(479, int((90 - el) / 180 * 480)), min(959, int((az + 180) / 360 * 960))])
def recorte(eq, az, el):
    h, w = eq.shape[:2]; y, p = np.radians(az), np.radians(el); tg = np.tan(np.radians(FOV / 2))
    f = np.array([np.cos(p) * np.sin(y), np.sin(p), np.cos(p) * np.cos(y)]); r = np.array([np.cos(y), 0, -np.sin(y)]); u = np.cross(f, r)
    c = (2 * (np.arange(LADO) + .5) / LADO - 1) * tg; a, b = np.meshgrid(c, -c)
    d = f + a[..., None] * r + b[..., None] * u; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    mx = ((np.arctan2(d[..., 0], d[..., 2]) / (2 * np.pi) + .5) * w - .5).astype(np.float32); my = ((.5 - np.arcsin(d[..., 1]) / np.pi) * h - .5).astype(np.float32)
    return cv2.remap(eq, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
rnd = random.Random(SEMENTE)
F = [r for r in csv.DictReader(open(T + "/trilha/fotos.csv")) if r["manter"] == "True"]
terco = len(F) // 3; escolhidas = []
for k in range(3): escolhidas += sorted(rnd.sample(range(k * terco, (k + 1) * terco if k < 2 else len(F)), N_FOTOS // 3))
os.makedirs(T + "/validacao/img", exist_ok=True); pontos = []
for i in escolhidas:
    r = F[i]; eq = le_dcim("%s/DCIM/%s/%s" % (RAIZ, r["pasta"], r["arquivo"]), cv2.IMREAD_REDUCED_COLOR_2); n = 0
    while n < N_PONTOS:
        az = rnd.uniform(-180, 180); el = np.degrees(np.arcsin(rnd.uniform(np.sin(np.radians(-30)), 1)))    # uniforme em ângulo sólido
        if no_veiculo(az, el): continue
        pid = "%s_%02d" % (r["arquivo"][:8], n); cv2.imwrite(T + "/validacao/img/" + pid + ".jpg", recorte(eq, az, el), [cv2.IMWRITE_JPEG_QUALITY, 80])
        pontos.append(dict(id=pid, arquivo=r["arquivo"], az=round(az, 3), el=round(float(el), 3))); n += 1
rnd.shuffle(pontos)                                                       # ordem de apresentação embaralhada
with open(T + "/validacao/pontos.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["id", "arquivo", "az", "el"]); w.writeheader(); w.writerows(pontos)
html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "valida_modelo.html"), encoding="utf-8").read()
open(T + "/validacao/index.html", "w", encoding="utf-8").write(html.replace("/*PONTOS*/[]", json.dumps([p["id"] for p in pontos])))
print(len(escolhidas), "fotos,", len(pontos), "pontos")
