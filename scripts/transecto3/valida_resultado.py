"""Edição 3: acerto do modelo nos pontos conferidos à mão (mesma conta da edição 2).
Lê validacao/pontos.csv e respostas.csv; acrescenta "validacao" a cruzamento/resultados.json."""
import csv, json, math, os, collections
import cv2
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"; M = "nvidia_segformer-b5-finetuned-ade-640-640"; EW, EH = 2048, 1024
GRUPOS = ["arvore", "ceu", "edificacao", "via", "calcada", "veiculos", "pessoas", "mobiliario", "veg_baixa", "outros"]
def wilson(k, n, z=1.96):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [round((c - h) / d, 3), round((c + h) / d, 3)]
ler = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
hum = {r["id"]: r["classe"] for r in ler(T + "/validacao/respostas.csv")}; pts = {r["id"]: r for r in ler(T + "/validacao/pontos.csv")}
cache = {}; ac = {}; tot = cert = 0; fora = collections.Counter(); conf = collections.Counter()
for pid, cl in hum.items():
    p = pts[pid]; arq = p["arquivo"][:8]
    if arq not in cache: cache[arq] = cv2.imread("%s/mapas/%s/%s.png" % (T, M, arq), 0)
    e = cache[arq]
    if cl == "outros": fora["resposta 'outros'"] += 1; continue
    v = e[min(EH - 1, int((90 - float(p["el"])) / 180 * EH)), int((float(p["az"]) + 180) / 360 * EW) % EW]
    if v >= 250: fora["sobre o próprio veículo"] += 1; continue
    pred = GRUPOS[v]; tot += 1; cert += pred == cl
    if pred != cl: conf[(cl, pred)] += 1
    for nome, conj in (("vegetacao", ("arvore", "veg_baixa")), ("ceu", ("ceu",)), ("edificacao", ("edificacao",)), ("via", ("via",)), ("veiculos", ("veiculos",))):
        a = ac.setdefault(nome, [0, 0, 0, 0]); hs, ms = cl in conj, pred in conj; a[0] += hs and ms; a[1] += hs; a[2] += ms; a[3] += 1
v = dict(respostas=len(hum), pontos=tot, fora_da_conta=dict(fora), acerto_global=round(cert / tot, 3), ic95=wilson(cert, tot),
         por_classe={k: dict(sensibilidade=round(a[0] / max(a[1], 1), 3), ic95=wilson(a[0], a[1]), precisao=round(a[0] / max(a[2], 1), 3), n_humano=a[1]) for k, a in ac.items()},
         erros_mais_comuns=[{"humano": h, "modelo": m, "n": n} for (h, m), n in conf.most_common(6)])
for d in ("cruzamento", "cruzamento_sens"):
    r = json.load(open("%s/%s/resultados.json" % (T, d))); r["validacao"] = v; json.dump(r, open("%s/%s/resultados.json" % (T, d), "w"), indent=1, ensure_ascii=False)
print(json.dumps(v, indent=1, ensure_ascii=False))
