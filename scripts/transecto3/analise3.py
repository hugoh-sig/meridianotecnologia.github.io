"""Transecto BH, edição 3 — análise conforme PROTOCOLO.md (01/12/2026).
Agrega os indicadores por trecho, pareia com a edição 1 e testa H1 a H4.
Uso: python3 analise3.py [modelo]   Saídas em cruzamento/: segmentos.csv, pares.csv, resultados.json, relatorio.txt"""
import csv, json, math, os, random, sys
import numpy as np
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"
ED1 = os.environ.get("TRANSECTO_ED1", os.path.expanduser("~/mnt/2026-11-26/_transecto"))
SEMENTE, BLOCO, N_BOOT, LIMIAR_D, PAR_M = 20261201, 10, 2000, 0.25, 30.0
MODELO = sys.argv[1] if len(sys.argv) > 1 else "nvidia_segformer-b5-finetuned-ade-640-640"
def ler(p): return list(csv.DictReader(open(p, encoding="utf-8")))
def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0]); dl = math.radians(b[1] - a[1])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2; return 2 * 6371000 * math.asin(math.sqrt(h))
def postos(v):
    v = np.asarray(v, float); o = np.argsort(v, kind="mergesort"); r = np.empty(len(v)); i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[o[j + 1]] == v[o[i]]: j += 1
        r[o[i:j + 1]] = (i + j) / 2 + 1; i = j + 1
    return r
def pearson(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float); a = a - a.mean(); b = b - b.mean(); d = math.sqrt((a * a).sum() * (b * b).sum()); return float((a * b).sum() / d) if d > 0 else float("nan")
def spearman(a, b): return pearson(postos(a), postos(b))
def icc21(x, y):
    m = np.column_stack([x, y]).astype(float); n, k = m.shape; g = m.mean()
    msr = k * ((m.mean(1) - g) ** 2).sum() / (n - 1); msc = n * ((m.mean(0) - g) ** 2).sum() / (k - 1)
    mse = ((m - m.mean(1, keepdims=True) - m.mean(0, keepdims=True) + g) ** 2).sum() / ((n - 1) * (k - 1))
    return float((msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n))
def blocos(n): return [list(range(i, min(i + BLOCO, n))) for i in range(0, n, BLOCO)]
def intervalo(estat, n, rnd):
    bl = blocos(n); vals = []
    for _ in range(N_BOOT):
        idx = [i for _ in range(len(bl)) for i in bl[rnd.randrange(len(bl))]]
        try:
            v = estat(idx)
            if v == v: vals.append(v)
        except Exception: pass
    return [round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)] if len(vals) > N_BOOT // 2 else [None, None]
def meio(f): c = f["geometry"]["coordinates"]; return ((c[0][1] + c[-1][1]) / 2, (c[0][0] + c[-1][0]) / 2)

# ---- pareamento com a edição 1 (ponto médio mais próximo, até 30 m, sem repetir)
S3 = json.load(open(T + "/trilha/segmentos.geojson"))["features"]; S1 = json.load(open(ED1 + "/trilha/segmentos.geojson"))["features"]
C1 = {int(r["seg"]): r for r in ler(ED1 + "/cruzamento/cruzamento_segmentos.csv")}
cand = sorted((hav(meio(a), meio(b)), a["properties"]["seg"], b["properties"]["seg"]) for a in S3 for b in S1 if b["properties"]["seg"] in C1 and hav(meio(a), meio(b)) <= PAR_M)
par, usados = {}, set()
for d, s3, s1 in cand:
    if s3 not in par and s1 not in usados: par[s3] = (s1, round(d, 1)); usados.add(s1)
print("trechos: %d | pareados com a edição 1: %d (distância mediana %.0f m)" % (len(S3), len(par), np.median([v[1] for v in par.values()])))
if not os.path.exists(T + "/rua/indicadores_fotos_%s.csv" % MODELO): raise SystemExit("faltam os indicadores das fotos; só o pareamento foi feito")

# ---- indicadores por trecho (média das fotos úteis do trecho)
IND = {r["arquivo"]: r for r in ler(T + "/rua/indicadores_fotos_%s.csv" % MODELO)}; ORB = {int(r["seg"]): r for r in ler(T + "/orbital/indicadores_orbitais.csv")}
CAMPOS = ["verde", "verde_frente", "arvore", "veg_baixa", "ceu", "edificacao", "via", "veiculos", "svf"]
fot = {}
for r in ler(T + "/trilha/fotos.csv"):
    if r["manter"] == "True" and r["arquivo"] in IND: fot.setdefault(int(r["seg"]), []).append(IND[r["arquivo"]])
L = []
for f in S3:
    s = f["properties"]["seg"]
    if s not in fot or s not in ORB: continue
    l = {"seg": s, "n_fotos": len(fot[s]), "lat": round(meio(f)[0], 6), "lon": round(meio(f)[1], 6), "hora": f["properties"]["hora"]}
    for c in CAMPOS: l["rua_" + c] = round(float(np.mean([float(x[c]) for x in fot[s]])), 4)
    for c in ("ndvi_atual", "lst_atual", "altitude_dem_m", "cob_dossel"): l[c] = float(ORB[s][c]) if ORB[s][c] not in ("", "None") else float("nan")
    if s in par:
        e = C1[par[s][0]]; l.update(ed1_seg=par[s][0], ed1_dist_m=par[s][1], ed1_verde=float(e["rua_verde"]), ed1_ndvi=float(e["ndvi_atual"]), ed1_D=float(e["discordancia"]))
    L.append(l)
L = [l for l in L if l["ndvi_atual"] == l["ndvi_atual"]]; n = len(L)
rv, rn = postos([l["rua_verde"] for l in L]), postos([l["ndvi_atual"] for l in L])
for l, a, b in zip(L, rv, rn): l["dif_postos_D"] = round(float((a - b) / n), 3)
rnd = random.Random(SEMENTE); res = {"modelo": MODELO, "trechos": n, "parametros": dict(bloco=BLOCO, reamostragens=N_BOOT, limiar_d=LIMIAR_D, semente=SEMENTE, pareamento_m=PAR_M)}
col = lambda k, idx=None, base=None: [(base or L)[i][k] for i in (idx if idx is not None else range(len(base or L)))]
def corr(a, b, base=None):
    m = len(base or L); return {"rho": round(spearman(col(a, base=base), col(b, base=base)), 3), "ic95": intervalo(lambda idx: spearman(col(a, idx, base), col(b, idx, base)), m, rnd), "n": m}
res["H1"] = {"verde_x_ndvi": corr("rua_verde", "ndvi_atual"), "verde_frente_x_ndvi": corr("rua_verde_frente", "ndvi_atual")}
P = [l for l in L if "ed1_seg" in l]; m = len(P); res["pareados"] = m
def dif(a3):
    f = lambda idx: spearman(col(a3, idx, P), col("ndvi_atual", idx, P)) - spearman(col("ed1_verde", idx, P), col("ed1_ndvi", idx, P)); return {"diferenca": round(f(range(m)), 3), "ic95": intervalo(f, m, rnd)}
res["H2"] = {"teto_verde_x_ndvi": corr("rua_verde", "ndvi_atual", P), "parabrisa_verde_x_ndvi_ed1": corr("ed1_verde", "ed1_ndvi", P), "teto_menos_parabrisa": dif("rua_verde"),
             "ndvi_ed3_x_ndvi_ed1": round(spearman(col("ndvi_atual", base=P), col("ed1_ndvi", base=P)), 3)}
res["H2b"] = {"teto_frente_x_ndvi": corr("rua_verde_frente", "ndvi_atual", P), "frente_menos_parabrisa": dif("rua_verde_frente")}
res["H3"] = {k: {"rho": round(spearman(col(k, base=P), col("ed1_verde", base=P)), 3), "ic95": intervalo(lambda idx, k=k: spearman(col(k, idx, P), col("ed1_verde", idx, P)), m, rnd),
                 "icc21": round(icc21(col(k, base=P), col("ed1_verde", base=P)), 3), "media_teto": round(float(np.mean(col(k, base=P))), 3), "media_parabrisa": round(float(np.mean(col("ed1_verde", base=P))), 3)} for k in ("rua_verde", "rua_verde_frente")}
d1 = [abs(l["ed1_D"]) >= LIMIAR_D for l in P]; d3 = [abs(l["dif_postos_D"]) >= LIMIAR_D for l in P]
res["H4"] = {"discordantes_ed1": sum(d1), "deles_concordam_agora": sum(a and not b for a, b in zip(d1, d3)), "concordantes_ed1": m - sum(d1), "deles_discordam_agora": sum(b and not a for a, b in zip(d1, d3)), "discordantes_agora_todos_os_trechos": sum(abs(l["dif_postos_D"]) >= LIMIAR_D for l in L)}
res["exploratorio"] = {"svf_x_lst": corr("rua_svf", "lst_atual"), "verde_x_lst": corr("rua_verde", "lst_atual"), "altitude_x_lst": corr("altitude_dem_m", "lst_atual"), "veiculos_media": round(float(np.mean(col("rua_veiculos"))), 3)}
SAI = T + "/cruzamento" + os.environ.get("SUF", ""); os.makedirs(SAI, exist_ok=True)
chaves = list(dict.fromkeys(k for l in L for k in l))
with open(SAI + "/segmentos.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, chaves); w.writeheader(); w.writerows(L)
json.dump(res, open(SAI + "/resultados.json", "w"), indent=1, ensure_ascii=False)
txt = json.dumps(res, indent=1, ensure_ascii=False); open(SAI + "/relatorio.txt", "w", encoding="utf-8").write(txt); print(txt)
