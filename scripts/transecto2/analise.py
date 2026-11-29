"""Análise da edição 2, conforme PROTOCOLO.md (hipóteses H1 a H6, validação, sombra).
Entradas: trilha/, rua/indicadores_fotos_<modelo>.csv, mapas/<modelo>/, orbital/indicadores_orbitais.csv,
          validacao/pontos.csv + validacao/respostas.csv (se existir).
Saídas  : cruzamento/segmentos.csv, cruzamento/resultados.json, cruzamento/relatorio.txt
Uso: python3 analise.py MODELO_PRINCIPAL [MODELO_SECUNDARIO]   (etiquetas das pastas em mapas/)"""
import csv, json, math, os, random, sys
import numpy as np
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-11-28")); T = RAIZ + "/_transecto"
SEMENTE, BLOCO, N_BOOT, LIMIAR_D, PAR_M = 20261128, 10, 2000, 0.25, 25.0
EW, EH = 2048, 1024
GRUPOS = ["arvore", "ceu", "edificacao", "via", "calcada", "veiculos", "pessoas", "mobiliario", "veg_baixa", "outros"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sol import fotos as fotos_com_sol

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
def parcial(a, b, c):
    """Correlação de postos entre a e b, controlando c."""
    ra, rb, rc = postos(a), postos(b), postos(c); ab, ac, bc = pearson(ra, rb), pearson(ra, rc), pearson(rb, rc)
    return (ab - ac * bc) / math.sqrt((1 - ac ** 2) * (1 - bc ** 2))
def blocos(grupos_contiguos):
    """Lista de blocos de BLOCO trechos contíguos (não atravessa pausas da câmera)."""
    out = []
    for g in grupos_contiguos:
        for i in range(0, len(g), BLOCO): out.append(g[i:i + BLOCO])
    return out
def intervalo(estat, bl, rnd):
    """IC de 95% por reamostragem de blocos; estat recebe a lista de índices."""
    vals = []
    for _ in range(N_BOOT):
        idx = [i for _ in range(len(bl)) for i in bl[rnd.randrange(len(bl))]]
        try:
            v = estat(idx)
            if v == v: vals.append(v)
        except Exception: pass
    return [round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)] if len(vals) > N_BOOT // 2 else [None, None]
def icc21(x, y):
    """Correlação intraclasse, modelo de dois fatores, concordância absoluta, medida única."""
    m = np.column_stack([x, y]).astype(float); n, k = m.shape; g = m.mean()
    msr = k * ((m.mean(1) - g) ** 2).sum() / (n - 1); msc = n * ((m.mean(0) - g) ** 2).sum() / (k - 1)
    mse = ((m - m.mean(1, keepdims=True) - m.mean(0, keepdims=True) + g) ** 2).sum() / ((n - 1) * (k - 1))
    return float((msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n))
def wilson(k, n, z=1.96):
    if n == 0: return [None, None]
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [round((c - h) / d, 3), round((c + h) / d, 3)]

def carregar(modelo):
    ind = {r["arquivo"]: r for r in ler(T + "/rua/indicadores_fotos_%s.csv" % modelo)}
    F = [r for r in fotos_com_sol() if r["arquivo"] in ind]
    return ind, F
def sombra(modelo, F):
    """Classe do mapa na direção do sol (disco de 3°), por foto. Exploratório."""
    import cv2
    out = {}
    for r in F:
        p = "%s/mapas/%s/%s.png" % (T, modelo, r["arquivo"][:8])
        if not os.path.exists(p): continue
        e = cv2.imread(p, 0); x = int((r["sol_rel"] + 180) / 360 * EW) % EW; y = int((90 - r["sol_el"]) / 180 * EH); rr = int(3 / 180 * EH)
        ys = np.clip(np.arange(y - rr, y + rr + 1), 0, EH - 1); xs = np.arange(x - rr * 2, x + rr * 2 + 1) % EW
        j = e[np.ix_(ys, xs)].ravel(); j = j[j < 250]
        if len(j): out[r["arquivo"]] = GRUPOS[np.bincount(j, minlength=10).argmax()]
    return out
def por_trecho(ind, F, sol_cls):
    segs = {}
    for r in F: segs.setdefault(int(r["seg"]), []).append(r)
    cols = [c for c in next(iter(ind.values())) if c != "arquivo"]; linhas = []
    for s in sorted(segs):
        fs = segs[s]; l = {"seg": s, "n_fotos": len(fs), "trecho": int(fs[0]["trecho"]), "lat": np.mean([float(f["lat"]) for f in fs]), "lon": np.mean([float(f["lon"]) for f in fs]),
                           "rumo": float(fs[len(fs) // 2]["rumo"]), "hora": fs[0]["hora"], "vel_kmh": np.mean([float(f["vel_kmh"] or 0) for f in fs])}
        for c in cols: l["rua_" + c] = float(np.mean([float(ind[f["arquivo"]][c]) for f in fs]))
        cs = [sol_cls[f["arquivo"]] for f in fs if f["arquivo"] in sol_cls]
        if cs:
            l["sol_em_ceu"] = sum(c == "ceu" for c in cs) / len(cs); l["sol_em_copa"] = sum(c in ("arvore", "veg_baixa") for c in cs) / len(cs); l["sol_em_edif"] = sum(c == "edificacao" for c in cs) / len(cs)
        linhas.append(l)
    return linhas

def main():
    mod = sys.argv[1]; mod2 = sys.argv[2] if len(sys.argv) > 2 else None; rnd = random.Random(SEMENTE); rel = []; res = {"modelo": mod, "parametros": dict(bloco=BLOCO, reamostragens=N_BOOT, limiar_d=LIMIAR_D, par_m=PAR_M, semente=SEMENTE)}
    ind, F = carregar(mod); L = por_trecho(ind, F, sombra(mod, F))
    orb = {int(r["seg"]): r for r in ler(T + "/orbital/indicadores_orbitais.csv")}
    L = [l for l in L if l["seg"] in orb and orb[l["seg"]]["ndvi_atual"] not in ("", None)]
    for l in L:
        for k, v in orb[l["seg"]].items():
            if k != "seg": l[k] = float(v) if v not in ("", None) else float("nan")
    n = len(L); col = lambda k: np.array([l.get(k, float("nan")) for l in L], float)
    # diferença de postos entre verde visível e NDVI (termo d de Spearman, dividido por n)
    D = (postos(col("rua_verde")) - postos(col("ndvi_atual"))) / n
    for l, d in zip(L, D): l["dif_postos_D"] = float(d); l["leitura"] = "rua" if d >= LIMIAR_D else "sat" if d <= -LIMIAR_D else "igual"
    # blocos contíguos: mesma numeração seguida e mesmo trecho
    grupos = [[0]]
    for i in range(1, n):
        (grupos[-1].append(i) if L[i]["seg"] == L[i - 1]["seg"] + 1 and L[i]["trecho"] == L[i - 1]["trecho"] else grupos.append([i]))
    bl = blocos(grupos); res["n_trechos"] = n; res["n_blocos"] = len(bl)
    def corr(a, b, nome):
        x, y = col(a), col(b); ok = np.where(np.isfinite(x) & np.isfinite(y))[0]; okset = set(ok.tolist())
        v = spearman(x[ok], y[ok]); ic = intervalo(lambda idx: spearman(x[[i for i in idx if i in okset]], y[[i for i in idx if i in okset]]), bl, rnd)
        res[nome] = dict(rho=round(v, 3), ic95=ic, pearson=round(pearson(x[ok], y[ok]), 3), n=int(len(ok))); rel.append("%-46s rho = %+.3f  IC95 %s  (r = %+.3f, n = %d)" % (nome, v, ic, res[nome]["pearson"], len(ok))); return v, ic
    # H1
    v, ic = corr("rua_verde", "ndvi_atual", "H1 verde visível x NDVI")
    res["H1_veredito"] = "replicada" if ic[0] is not None and (ic[0] <= 0.78 <= ic[1] or ic[0] > 0.60) else "não replicada" if ic[1] is not None and ic[1] < 0.60 else "inconclusiva"
    corr("rua_verde_frente", "ndvi_atual", "   verde à frente (recorte da edição 1) x NDVI")
    corr("rua_verde", "cob_dossel", "   verde visível x cobertura de copa (1 m)"); corr("ndvi_atual", "cob_dossel", "   NDVI x cobertura de copa (1 m)")
    # H2
    dmin = np.minimum(col("dist_parque_m"), col("dist_praca_m")); lei = np.array([l["leitura"] for l in L])
    def dif_med(idx):
        idx = np.array(idx); a = dmin[idx][lei[idx] == "sat"]; b = dmin[idx][lei[idx] == "igual"]; return float(np.median(a) - np.median(b)) if len(a) >= 3 and len(b) >= 3 else float("nan")
    h2 = dif_med(list(range(n))); ic2 = intervalo(dif_med, bl, rnd)
    res["H2"] = dict(n_sat=int((lei == "sat").sum()), n_rua=int((lei == "rua").sum()), n_igual=int((lei == "igual").sum()), dif_mediana_dist_m=None if h2 != h2 else round(h2, 1), ic95=ic2,
                     veredito="sustentada" if ic2[1] is not None and ic2[1] < 0 else "derrubada" if ic2[0] is not None else "sem dados")
    rel.append("H2 distância a parque/praça, 'satélite mais verde' - concordantes: %s m  IC95 %s  (%d sat, %d rua, %d iguais)" % (res["H2"]["dif_mediana_dist_m"], ic2, res["H2"]["n_sat"], res["H2"]["n_rua"], res["H2"]["n_igual"]))
    # H3, H4
    corr("rua_verde", "lst_atual", "H3 verde visível x temperatura de superfície"); corr("rua_svf", "lst_atual", "H3 fator de visão do céu x temperatura"); corr("ndvi_atual", "lst_atual", "   NDVI x temperatura")
    corr("altitude_dem_m", "lst_atual", "H4 altitude x temperatura")
    x, y, z = col("rua_verde"), col("lst_atual"), col("altitude_dem_m"); ok = np.where(np.isfinite(x) & np.isfinite(y) & np.isfinite(z))[0]; oks = set(ok.tolist())
    pv = parcial(x[ok], y[ok], z[ok]); pic = intervalo(lambda idx: (lambda q: parcial(x[q], y[q], z[q]))([i for i in idx if i in oks]), bl, rnd)
    res["H4_parcial_verde_temp_dado_altitude"] = dict(rho=round(pv, 3), ic95=pic); rel.append("H4 verde x temperatura, controlando altitude      rho = %+.3f  IC95 %s" % (pv, pic))
    # H5: pares ida/volta
    pares = []; usados = set()
    for i in range(n):
        if i in usados: continue
        melhor = None
        for j in range(i + 20, n):
            if j in usados: continue
            dd = hav((L[i]["lat"], L[i]["lon"]), (L[j]["lat"], L[j]["lon"])); dr = abs((L[i]["rumo"] - L[j]["rumo"] + 180) % 360 - 180)
            if dd <= PAR_M and dr >= 120 and (melhor is None or dd < melhor[0]): melhor = (dd, j)
        if melhor: pares.append((i, melhor[1])); usados.add(i); usados.add(melhor[1])
    res["H5"] = dict(n_pares=len(pares))
    if len(pares) >= 8:
        for k in ("rua_verde", "rua_svf", "rua_edificacao"):
            a = np.array([L[i][k] for i, j in pares]); b = np.array([L[j][k] for i, j in pares]); d = a - b
            res["H5"][k] = dict(icc=round(icc21(a, b), 3), vies=round(float(d.mean()), 4), limites_concordancia=[round(float(d.mean() - 1.96 * d.std(ddof=1)), 4), round(float(d.mean() + 1.96 * d.std(ddof=1)), 4)])
            rel.append("H5 ida x volta, %-16s ICC = %.3f  viés = %+.4f  limites %s  (%d pares)" % (k, res["H5"][k]["icc"], res["H5"][k]["vies"], res["H5"][k]["limites_concordancia"], len(pares)))
        res["H5"]["veredito"] = "repetível" if res["H5"]["rua_verde"]["icc"] >= 0.75 else "dependente do sentido"
    # H6: segundo modelo
    if mod2:
        ind2, F2 = carregar(mod2); comuns = {f["arquivo"] for f in F2} & set(ind)          # mesmas fotos nos dois modelos
        Fc = [f for f in F if f["arquivo"] in comuns]; L1c = {l["seg"]: l for l in por_trecho(ind, Fc, {})}; L2 = {l["seg"]: l for l in por_trecho(ind2, Fc, {})}
        segs = [l["seg"] for l in L if l["seg"] in L2 and l["seg"] in L1c]; res["H6_fotos_comuns"] = len(comuns)
        a = np.array([L1c[s]["rua_verde"] for s in segs]); b = np.array([L2[s]["rua_verde"] for s in segs]); nd = np.array([next(l for l in L if l["seg"] == s)["ndvi_atual"] for s in segs])
        res["H6"] = dict(modelo2=mod2, rho_entre_modelos=round(spearman(a, b), 3), dif_media=round(float((a - b).mean()), 4), h1_modelo2=round(spearman(b, nd), 3),
                         veredito="robusto" if spearman(a, b) >= 0.90 else "sensível ao modelo")
        rel.append("H6 verde visível, %s x %s: rho = %.3f, diferença média %+.4f; H1 com o segundo modelo: rho = %.3f" % (mod, mod2, res["H6"]["rho_entre_modelos"], res["H6"]["dif_media"], res["H6"]["h1_modelo2"]))
    # sombra (exploratório)
    if any("sol_em_ceu" in l for l in L):
        res["sombra_exploratoria"] = {k: round(float(np.nanmean(col(k))), 3) for k in ("sol_em_ceu", "sol_em_copa", "sol_em_edif")}
        corr("sol_em_copa", "rua_verde", "   (exploratório) sol atrás de copa x verde visível")
    # validação por pontos
    pr = T + "/validacao/respostas.csv"
    if os.path.exists(pr):
        import cv2
        hum = {r["id"]: r["classe"] for r in ler(pr)}; pts = {r["id"]: r for r in ler(T + "/validacao/pontos.csv")}; res["validacao"] = {}
        for m in [mod] + ([mod2] if mod2 else []):
            cache = {}; ac = {}; tot = cert = 0
            for pid, cl in hum.items():
                p = pts[pid]; arq = p["arquivo"][:8]
                if arq not in cache: cache[arq] = cv2.imread("%s/mapas/%s/%s.png" % (T, m, arq), 0)
                e = cache[arq]
                if e is None or cl == "outros": continue
                v = e[min(EH - 1, int((90 - float(p["el"])) / 180 * EH)), int((float(p["az"]) + 180) / 360 * EW) % EW]
                if v >= 250: continue
                pred = GRUPOS[v]; tot += 1; cert += pred == cl
                for nome, conj in (("vegetacao", ("arvore", "veg_baixa")), ("ceu", ("ceu",)), ("edificacao", ("edificacao",)), ("via", ("via",)), ("arvore", ("arvore",))):
                    a = ac.setdefault(nome, [0, 0, 0, 0])                    # humano sim e modelo sim, humano sim, modelo sim, total
                    hs, ms = cl in conj, pred in conj; a[0] += hs and ms; a[1] += hs; a[2] += ms; a[3] += 1
            res["validacao"][m] = dict(pontos=tot, acerto_global=round(cert / max(tot, 1), 3), ic95=wilson(cert, tot),
                                       por_classe={k: dict(sensibilidade=round(a[0] / max(a[1], 1), 3), ic95=wilson(a[0], a[1]), precisao=round(a[0] / max(a[2], 1), 3), n_humano=a[1]) for k, a in ac.items()})
            rel.append("validação %s: acerto global %.3f %s em %d pontos; %s" % (m, res["validacao"][m]["acerto_global"], res["validacao"][m]["ic95"], tot, {k: v["sensibilidade"] for k, v in res["validacao"][m]["por_classe"].items()}))
    os.makedirs(T + "/cruzamento", exist_ok=True); cols = list(L[0]) + [k for k in ("sol_em_ceu", "sol_em_copa", "sol_em_edif") if k not in L[0]]
    with open(T + "/cruzamento/segmentos.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader()
        for l in L: w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in l.items()})
    json.dump(res, open(T + "/cruzamento/resultados.json", "w"), indent=1, ensure_ascii=False)
    open(T + "/cruzamento/relatorio.txt", "w", encoding="utf-8").write("\n".join(rel) + "\n"); print("\n".join(rel)); print("H1:", res["H1_veredito"])

if __name__ == "__main__":
    main()
