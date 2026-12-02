"""Imagens para publicação (edição 2): uma faixa panorâmica de 360° por trecho, com borrão.
Faixa: 360° de azimute, de +68° a -12° de elevação (fora do veículo), frente no centro.
Borrão a partir de privacidade/deteccoes*.csv, filtrado pelo mapa de classes do modelo principal:
  rosto  -> só se o centro cai sobre pessoa ou veículo (com folga) e a largura é <= 12°
  placa  -> só se o centro cai sobre veículo (com folga), largura <= 12°, proporção de placa
  cabeça -> terço superior de cada região classificada como pessoa
Uso: python3 publica.py INICIO FIM   (índices na lista de trechos; retoma; LIMITE_S)
Saída: web/<arquivo>.jpg (3072 px de largura) e web/registro.csv"""
import csv, json, os, sys, time
import numpy as np, cv2
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"

def le_dcim(caminho, modo):
    """Edição 3: a câmera foi montada virada para trás; gira a foto 180° em torno do eixo vertical."""
    im = cv2.imread(caminho, modo); return None if im is None else np.ascontiguousarray(np.roll(im, im.shape[1] // 2, axis=1))
MODELO = "nvidia_segformer-b5-finetuned-ade-640-640"
EL_TOPO, EL_BASE, LARG_SAIDA, QUALIDADE = 68.0, -12.0, 3072, 76
EW, EH = 2048, 1024
TODAS = os.environ.get("TODAS") == "1"; SAIDA = "web_todas" if TODAS else "web"      # TODAS=1: as 789 fotos úteis, para vídeo (não vão ao site)

def borra(img, x0, y0, x1, y1, folga=0.35, reto=False):
    H, W = img.shape[:2]; w, h = x1 - x0, y1 - y0
    a, b, c, d = max(0, int(x0 - w * folga)), max(0, int(y0 - h * folga)), min(W, int(x1 + w * folga)), min(H, int(y1 + h * folga))
    if c - a < 3 or d - b < 3: return
    s = max(5, max(c - a, d - b) * 0.25); reg = img[b:d, a:c]; br = cv2.GaussianBlur(reg, (0, 0), s)
    al = np.zeros(reg.shape[:2], np.float32)
    if reto: al[:] = 1
    else:
        cv2.ellipse(al, ((c - a) // 2, (d - b) // 2), (max(1, (c - a) // 2), max(1, (d - b) // 2)), 0, 0, 360, 1, -1); al = cv2.GaussianBlur(al, (0, 0), max(1.5, s * 0.25))
    img[b:d, a:c] = (reg * (1 - al[..., None]) + br * al[..., None]).astype(np.uint8)

DET = {}
for suf in ("", "_b"):
    if not os.path.exists(T + "/privacidade/deteccoes%s.csv" % suf): continue      # edição 3: um só arquivo de detecções
    for r in csv.DictReader(open(T + "/privacidade/deteccoes%s.csv" % suf)): DET.setdefault(r["arquivo"], []).append(r)

def processa(arq, pasta):
    eq = le_dcim("%s/DCIM/%s/%s" % (RAIZ, pasta, arq), cv2.IMREAD_COLOR); H, W = eq.shape[:2]; ppg = W / 360.0
    y0 = int((90 - EL_TOPO) / 180 * H); y1 = int((90 - EL_BASE) / 180 * H); f = eq[y0:y1].copy()
    m = cv2.imread("%s/mapas/%s/%s.png" % (T, MODELO, arq[:8]), 0)
    pes = cv2.dilate((m == 6).astype(np.uint8), np.ones((25, 25), np.uint8)); vei = cv2.dilate((m == 5).astype(np.uint8), np.ones((31, 31), np.uint8))
    def no_mapa(az, el): return min(EH - 1, max(0, int((90 - el) / 180 * EH))), int((az + 180) / 360 * EW) % EW
    n = {"rostos": 0, "placas": 0, "cabecas": 0, "rostos_fora": 0, "placas_fora": 0}
    for d in DET.get(arq, []):
        az = [float(d["az%d" % k]) for k in (1, 2, 3, 4)]; el = [float(d["el%d" % k]) for k in (1, 2, 3, 4)]
        if max(az) - min(az) > 180: az = [a + 360 if a < 0 else a for a in az]             # caixa atravessa a emenda traseira
        la = max(az) - min(az); ca = (max(az) + min(az)) / 2; ce = (max(el) + min(el)) / 2; ca = ((ca + 180) % 360) - 180
        iy, ix = no_mapa(ca, ce)
        if d["tipo"] == "rosto": ok = la <= 12 and (pes[iy, ix] or vei[iy, ix])
        else: ok = la <= 12 and vei[iy, ix] and 1.1 <= la / max(0.05, max(el) - min(el)) <= 7.5
        if not ok: n[d["tipo"] + "s_fora"] += 1; continue
        xa, xb = (min(az) + 180) * ppg, (max(az) + 180) * ppg; ya, yb = (90 - max(el)) / 180 * H - y0, (90 - min(el)) / 180 * H - y0
        for dx in (0, -W, W):                                                              # cobre os dois lados da emenda
            if xb + dx > 0 and xa + dx < W: borra(f, xa + dx, ya, xb + dx, yb, 0.4 if d["tipo"] == "rosto" else 0.35, reto=d["tipo"] == "placa")
        n[d["tipo"] + "s"] += 1
    # cabeças: terço superior de cada região de pessoa, em faixas verticais
    k = W / EW; my0, my1 = int((90 - EL_TOPO) / 180 * EH), int((90 - EL_BASE) / 180 * EH)
    nn, lab, S, _ = cv2.connectedComponentsWithStats((m[my0:my1] == 6).astype(np.uint8), connectivity=8)
    for i in range(1, nn):
        x, y, w, h, a = S[i]
        if h < 5 or a < 14: continue
        sw = max(4, int(0.4 * h)); mm = lab[y:y + h, x:x + w] == i
        for xs in range(0, w, sw):
            rows = np.where(mm[:, xs:xs + sw].any(1))[0]
            if len(rows) < 3: continue
            yt, yb2 = rows[0], rows[-1]; ws = min(sw, w - xs)
            borra(f, (x + xs) * k, (y + yt) * k, (x + xs + ws) * k, (y + yt + max(2, (yb2 - yt) * 0.32)) * k, 0.3); n["cabecas"] += 1
    out = cv2.resize(f, (LARG_SAIDA, round(f.shape[0] * LARG_SAIDA / W)), interpolation=cv2.INTER_AREA)
    cv2.imwrite(T + "/" + SAIDA + "/" + arq[:8] + ".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, QUALIDADE, cv2.IMWRITE_JPEG_PROGRESSIVE, 1]); return n

if __name__ == "__main__":
    os.makedirs(T + "/" + SAIDA, exist_ok=True)
    pasta = {r["arquivo"]: r["pasta"] for r in csv.DictReader(open(T + "/trilha/fotos.csv"))}
    refs = [f["properties"]["foto_ref"] for f in json.load(open(T + "/trilha/segmentos.geojson"))["features"]]
    if TODAS: refs = [r["arquivo"] for r in csv.DictReader(open(T + "/trilha/fotos.csv")) if r["manter"] == "True"]
    reg = T + "/" + SAIDA + "/registro.csv"; feitos = {r["arquivo"] for r in csv.DictReader(open(reg))} if os.path.exists(reg) else set()
    novo = not os.path.exists(reg); fo = open(reg, "a", newline=""); w = csv.writer(fo)
    if novo: w.writerow(["arquivo", "rostos", "placas", "cabecas", "rostos_fora", "placas_fora"])
    a, b = int(sys.argv[1]), int(sys.argv[2]); t0 = time.time(); k = 0
    for arq in refs[a:b]:
        if arq in feitos: continue
        n = processa(arq, pasta[arq]); w.writerow([arq, n["rostos"], n["placas"], n["cabecas"], n["rostos_fora"], n["placas_fora"]]); fo.flush(); k += 1
        if time.time() - t0 > float(os.environ.get("LIMITE_S", "1e9")): break
    print("feitas agora %d (%.1f s cada) | total %d de %d" % (k, (time.time() - t0) / max(k, 1), len(feitos) + k, len(refs)))
