"""Detecção de rostos e placas nas fotos úteis (edição 2), independente da segmentação.
Cada foto vira quatro vistas horizontais (100° de campo, 2048 px, resolução próxima da original).
Rostos: YuNet (OpenCV Zoo). Placas: YOLOv9 (open-image-models), em duas escalas.
Cada detecção é gravada em coordenadas da esfera (azimute e elevação dos quatro cantos), para
ser aplicada depois em qualquer recorte. A filtragem por máscara de pessoa e veículo e a
revisão humana vêm depois; aqui se prefere detectar a mais.
Uso: python3 privacidade.py INICIO FIM   (retoma de onde parou; LIMITE_S limita o tempo)"""
import csv, os, sys, time
import numpy as np, cv2
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"

def le_dcim(caminho, modo):
    """Edição 3: a câmera foi montada virada para trás; gira a foto 180° em torno do eixo vertical."""
    im = cv2.imread(caminho, modo); return None if im is None else np.ascontiguousarray(np.roll(im, im.shape[1] // 2, axis=1))
MODELOS = T + "/modelos"                     # yunet.onnx (OpenCV Zoo, face_detection_yunet_2023mar)
N, FOV = 2048, 100.0; TG = np.tan(np.radians(FOV / 2))
def base(yaw):
    y = np.radians(yaw); f = np.array([np.sin(y), 0, np.cos(y)]); r = np.array([np.cos(y), 0, -np.sin(y)]); return f, r, np.cross(f, r)
def mapa(yaw, w, h):
    f, r, u = base(yaw); c = (2 * (np.arange(N) + .5) / N - 1) * TG; a, b = np.meshgrid(c, -c)
    d = f + a[..., None] * r + b[..., None] * u; d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return ((np.arctan2(d[..., 0], d[..., 2]) / (2 * np.pi) + .5) * w - .5).astype(np.float32), ((.5 - np.arcsin(d[..., 1]) / np.pi) * h - .5).astype(np.float32)
def esfera(yaw, x, y):
    """Pixel (x, y) da vista -> (azimute, elevação) em graus."""
    f, r, u = base(yaw); a = (2 * x / N - 1) * TG; b = -(2 * y / N - 1) * TG; d = f + a * r + b * u; d /= np.linalg.norm(d)
    return float(np.degrees(np.arctan2(d[0], d[2]))), float(np.degrees(np.arcsin(d[1])))
_fd = None; _pd = None
def rostos(v, y0, y1):
    global _fd; tw, th = 1280, 896; out = []
    if _fd is None: _fd = cv2.FaceDetectorYN.create(MODELOS + "/yunet.onnx", "", (tw, th), 0.5, 0.3, 500)
    for y in range(y0, y1 - th // 2, th - 160):
        for x in range(0, N - tw // 2, tw - 256):
            t = v[y:y + th, x:x + tw]
            if t.shape[0] < th or t.shape[1] < tw: t = cv2.copyMakeBorder(t, 0, th - t.shape[0], 0, tw - t.shape[1], cv2.BORDER_CONSTANT)
            _, f = _fd.detect(t)
            if f is not None:
                for r in f: out.append((r[0] + x, r[1] + y, r[0] + r[2] + x, r[1] + r[3] + y, float(r[14])))
    return out
def placas(v, y0, y1):
    global _pd
    if _pd is None:
        from open_image_models import LicensePlateDetector
        _pd = LicensePlateDetector(detection_model="yolo-v9-s-608-license-plate-end2end", conf_thresh=0.20)
    out = []; Tm = 608
    for sc in (1.0, 0.5):
        b = v[y0:y1] if sc == 1 else cv2.resize(v[y0:y1], None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        for ty in range(0, max(1, b.shape[0] - Tm // 3), Tm - 120):
            for tx in range(0, max(1, b.shape[1] - Tm // 3), Tm - 120):
                t = b[ty:ty + Tm, tx:tx + Tm]
                if t.shape[0] < Tm or t.shape[1] < Tm: t = cv2.copyMakeBorder(t, 0, Tm - t.shape[0], 0, Tm - t.shape[1], cv2.BORDER_CONSTANT)
                for r in _pd.predict(np.ascontiguousarray(t)):
                    bb = r.bounding_box; out.append(((bb.x1 + tx) / sc, (bb.y1 + ty) / sc + y0, (bb.x2 + tx) / sc, (bb.y2 + ty) / sc + y0, float(r.confidence)))
    return out
_m = {}
def processa(r):
    eq = le_dcim("%s/DCIM/%s/%s" % (RAIZ, r["pasta"], r["arquivo"]), cv2.IMREAD_COLOR); h, w = eq.shape[:2]; linhas = []
    for yaw in (0, 90, 180, 270):
        if (yaw, w) not in _m: _m[(yaw, w)] = mapa(yaw, w, h)
        v = cv2.remap(eq, *_m[(yaw, w)], cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        for tipo, dets in (("rosto", rostos(v, int(N * .30), int(N * .80))), ("placa", placas(v, int(N * .42), int(N * .80)))):
            for (x0, y0, x1, y1, cf) in dets:
                lw, lh = x1 - x0, y1 - y0
                if tipo == "placa" and not (8 <= lw <= 420 and 4 <= lh <= 210 and 1.1 <= lw / max(1.0, lh) <= 7.5): continue
                if tipo == "rosto" and lw > 320: continue
                c = [esfera(yaw, x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
                linhas.append([r["arquivo"], tipo, yaw, round(cf, 3), round(lw), round(lh)] + [round(q, 3) for p in c for q in p])
    return linhas
if __name__ == "__main__":
    F = [r for r in csv.DictReader(open(T + "/trilha/fotos.csv")) if r["manter"] == "True"]
    os.makedirs(T + "/privacidade", exist_ok=True); suf = os.environ.get("SUF", ""); fd = T + "/privacidade/deteccoes%s.csv" % suf; ff = T + "/privacidade/feitas%s.txt" % suf
    feitas = set(open(ff).read().split()) if os.path.exists(ff) else set()
    novo = not os.path.exists(fd); fo = open(fd, "a", newline=""); w = csv.writer(fo); fl = open(ff, "a")
    if novo: w.writerow(["arquivo", "tipo", "vista", "conf", "larg_px", "alt_px", "az1", "el1", "az2", "el2", "az3", "el3", "az4", "el4"])
    a, b = int(sys.argv[1]), int(sys.argv[2]); t0 = time.time(); n = nd = 0; lim = float(os.environ.get("LIMITE_S", "1e9"))
    for r in F[a:b]:
        if r["arquivo"] in feitas: continue
        ls = processa(r); w.writerows(ls); fo.flush(); fl.write(r["arquivo"] + "\n"); fl.flush(); n += 1; nd += len(ls)
        if time.time() - t0 > lim: break
    print("fotos agora %d (%.1f s cada), detecções %d | feitas no total %d de %d" % (n, (time.time() - t0) / max(n, 1), nd, len(feitas) + n, len(F)))
