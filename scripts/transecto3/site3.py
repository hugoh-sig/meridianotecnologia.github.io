"""Monta o pacote da edição 3 para o site: pacote/transecto/3/ (index.html, img/, dados/) e scripts/transecto3/.
Só entram no pacote imagens borradas e revisadas (web/); nenhuma velocidade, nenhum caminho pessoal."""
import csv, json, os, shutil
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-12-01")); T = RAIZ + "/_transecto"
ED1 = os.environ.get("TRANSECTO_ED1", os.path.expanduser("~/mnt/2026-11-26/_transecto")); P = T + "/pacote/transecto/3"; DESLOC_ED1 = 10   # trecho publicado da edição 1 = trecho da trilha - 10
for d in ("img", "dados"): os.makedirs(P + "/" + d, exist_ok=True)
os.makedirs(T + "/pacote/scripts/transecto3", exist_ok=True)
ler = lambda p: list(csv.DictReader(open(p, encoding="utf-8")))
R = json.load(open(T + "/cruzamento/resultados.json")); L = ler(T + "/cruzamento/segmentos.csv")
ref3 = {f["properties"]["seg"]: f["properties"] for f in json.load(open(T + "/trilha/segmentos.geojson"))["features"]}
f1 = {s["s"]: s["foto"] for s in json.load(open(ED1 + "/pacote_site/transecto/dados/fichas.json"))["segs"]}
h1 = {}
for r in ler(ED1 + "/trilha/fotos.csv"): h1.setdefault(r["arquivo"][:8], r["hora"][:5])
pares = []; tab = []
for l in L:
    s3 = int(l["seg"]); foto3 = ref3[s3]["foto_ref"][:8]; linha = {"trecho_ed3": s3, "hora_ed3": l["hora"][:5], "n_fotos": l["n_fotos"], "lat": l["lat"], "lon": l["lon"],
        "verde_teto": l["rua_verde"], "verde_teto_frente": l["rua_verde_frente"], "ceu_aberto_teto": l["rua_svf"], "ndvi": l["ndvi_atual"], "lst_c": l["lst_atual"], "altitude_m": l["altitude_dem_m"], "dif_postos_D": l["dif_postos_D"]}
    if l.get("ed1_seg"):
        s1 = int(float(l["ed1_seg"])) - DESLOC_ED1; linha.update(trecho_ed1=s1, distancia_m=l["ed1_dist_m"], verde_parabrisa=l["ed1_verde"], ndvi_ed1=l["ed1_ndvi"], dif_postos_D_ed1=l["ed1_D"])
        assert os.path.exists(ED1 + "/pacote_site/transecto/img/%s.jpg" % f1[s1])
        pares.append({"s3": s3, "s1": s1, "f3": foto3, "f1": f1[s1], "v3": float(l["rua_verde"]), "vf3": float(l["rua_verde_frente"]), "v1": float(l["ed1_verde"]), "ndvi": float(l["ndvi_atual"]), "lst": float(l["lst_atual"]), "h3": l["hora"][:5], "h1": h1.get(f1[s1], "")})
        shutil.copyfile(T + "/web/%s.jpg" % foto3, P + "/img/%s.jpg" % foto3)
    tab.append(linha)
cols = list(dict.fromkeys(k for l in tab for k in l))
with open(P + "/dados/pares.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(tab)
json.dump(R, open(P + "/dados/resultados.json", "w"), indent=1, ensure_ascii=False)
shutil.copyfile(T + "/PROTOCOLO.md", P + "/dados/PROTOCOLO.md"); shutil.copyfile(T + "/validacao/pontos.csv", P + "/dados/validacao_pontos.csv"); shutil.copyfile(T + "/validacao/respostas.csv", P + "/dados/validacao_respostas.csv")
nv = lambda v, c=2: ("%.*f" % (c, v)).replace(".", ","); ic = lambda a: "de %s a %s" % (nv(a[0]).replace("-", "−"), nv(a[1]).replace("-", "−"))
h2 = R["H2"]; d = h2["teto_menos_parabrisa"]; h3 = R["H3"]["rua_verde"]; h4 = R["H4"]; v = R["validacao"]
troca = {"/*PARES*/[]": json.dumps(pares, separators=(",", ":")), "/*N_PARES*/": str(len(pares)), "/*ACERTO*/": nv(v["acerto_global"] * 100, 0) if False else str(round(v["acerto_global"] * 100)), "/*N_PONTOS*/": str(v["pontos"]),
    "/*H1*/": "Sim: %s (%s), em %d trechos" % (nv(R["H1"]["verde_x_ndvi"]["rho"]), ic(R["H1"]["verde_x_ndvi"]["ic95"]), R["trechos"]),
    "/*H2*/": "Não dá para distinguir: diferença de %s%s (%s)" % ("+" if d["diferenca"] > 0 else "", nv(d["diferenca"]), ic(d["ic95"])),
    "/*H3*/": "Sim: %s (%s)" % (nv(h3["rho"]), ic(h3["ic95"])), "/*H4*/": "Não: eram %d, são %d" % (h4["discordantes_ed1"], h4["discordantes_ed1"] - h4["deles_concordam_agora"] + h4["deles_discordam_agora"]),
    "/*R_TETO*/": nv(h2["teto_verde_x_ndvi"]["rho"]), "/*R_PARA*/": nv(h2["parabrisa_verde_x_ndvi_ed1"]["rho"]), "/*R_CAM*/": nv(h3["rho"]), "/*M_TETO*/": str(round(h3["media_teto"] * 100)), "/*M_PARA*/": str(round(h3["media_parabrisa"] * 100)),
    "/*D1*/": str(h4["discordantes_ed1"]), "/*D1OK*/": str(h4["deles_concordam_agora"]), "/*D3NOVO*/": str(h4["deles_discordam_agora"]),
    "/*INICIAL*/0": str(max(range(len(pares)), key=lambda k: pares[k]["v3"]))}
html = open(os.path.dirname(os.path.abspath(__file__)) + "/site3_modelo.html", encoding="utf-8").read()
for a, b in troca.items():
    assert a in html, a; html = html.replace(a, b)
assert "/*" not in html.split("<script>")[0].split("</style>")[1], "marcador sem preencher"
open(P + "/index.html", "w", encoding="utf-8").write(html)
for n in ("trilha.py", "rua.py", "gee.py", "privacidade.py", "publica.py", "valida_amostra.py", "valida_modelo.html", "valida_resultado.py", "sensibilidade.py", "analise3.py", "site3.py", "site3_modelo.html"):
    shutil.copyfile(os.path.dirname(os.path.abspath(__file__)) + "/" + n, T + "/pacote/scripts/transecto3/" + n)
shutil.copyfile(T + "/PROTOCOLO.md", T + "/pacote/scripts/transecto3/PROTOCOLO.md")
print("pares:", len(pares), "| imagens:", len(os.listdir(P + "/img")), "| trechos na tabela:", len(tab))
for k in ("/*H1*/", "/*H2*/", "/*H3*/", "/*H4*/"): print(k, troca[k])
