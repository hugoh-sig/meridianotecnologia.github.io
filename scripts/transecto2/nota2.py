"""Gera a Nota técnica 2 (pacote/notas/transecto-bh-2/index.html) a partir de
cruzamento/resultados.json e cruzamento/segmentos.csv. Os números do texto vêm desses arquivos;
a figura de dispersão é SVG estático (sem JavaScript)."""
import csv, json, os, statistics as st
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-11-28")); T = RAIZ + "/_transecto"
R = json.load(open(T + "/cruzamento/resultados.json")); L = list(csv.DictReader(open(T + "/cruzamento/segmentos.csv")))
A, B = "nvidia_segformer-b5-finetuned-ade-640-640", "nvidia_segformer-b5-finetuned-cityscapes-1024-1024"
def br(v, c=2): return ("%.*f" % (c, v)).replace(".", ",").replace("-", "−")
def pc(v, c=1): return br(v * 100, c) + "%"
def ic(x, c=2): return "%s a %s" % (br(x[0], c), br(x[1], c))
F = lambda k: [float(l[k]) for l in L]
n = len(L); h1 = R["H1 verde visível x NDVI"]; h3a = R["H3 verde visível x temperatura de superfície"]; h3b = R["H3 fator de visão do céu x temperatura"]
h4a = R["H4 altitude x temperatura"]; h4b = R["H4_parcial_verde_temp_dado_altitude"]; h5 = R["H5"]; h6 = R["H6"]; h2 = R["H2"]; va, vb = R["validacao"][A], R["validacao"][B]
fr = R["   verde à frente (recorte da edição 1) x NDVI"]; vc = R["   verde visível x cobertura de copa (1 m)"]; nc = R["   NDVI x cobertura de copa (1 m)"]; nt = R["   NDVI x temperatura"]; so = R["sombra_exploratoria"]
t = sorted(L, key=lambda l: float(l["rua_verde"])); k = n // 3; terc = [st.mean(float(l["lst_atual"]) for l in g) for g in (t[:k], t[k:2 * k], t[2 * k:])]
def grupo(nome):
    g = [l for l in L if l["leitura"] == nome]
    return len(g), st.mean(float(l["rua_verde"]) for l in g), st.mean(float(l["ndvi_atual"]) for l in g), st.mean(float(l["cob_dossel"]) for l in g)
# dispersão
W, H, ML, MR, MT, MB = 720, 420, 56, 16, 16, 48
X = lambda v: ML + v / 0.65 * (W - ML - MR); Y = lambda v: H - MB - v / 0.70 * (H - MT - MB); s = []
for i in range(7): s.append('<line x1="%.1f" x2="%.1f" y1="%d" y2="%d" stroke="#e6ebe8"/><text x="%.1f" y="%d" text-anchor="middle">%s</text>' % (X(i * .1), X(i * .1), MT, H - MB, X(i * .1), H - MB + 18, br(i * .1, 1)))
for i in range(8): s.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#e6ebe8"/><text x="%d" y="%.1f" text-anchor="end">%d%%</text>' % (ML, W - MR, Y(i * .1), Y(i * .1), ML - 8, Y(i * .1) + 4, i * 10))
s.append('<text x="%d" y="%d" text-anchor="middle">NDVI do satélite (Sentinel-2, 10 m)</text>' % ((ML + W - MR) // 2, H - 8))
s.append('<text x="14" y="%d" text-anchor="middle" transform="rotate(-90 14 %d)">Verde visível ao nível da rua</text>' % ((MT + H - MB) // 2, (MT + H - MB) // 2))
for l in L:
    cor = {"rua": "#c8322e", "sat": "#2b6cb0", "igual": "#1B4D3E"}[l["leitura"]]; d = l["leitura"] != "igual"
    s.append('<circle cx="%.1f" cy="%.1f" r="%s" fill="%s" fill-opacity="%s"/>' % (X(float(l["ndvi_atual"])), Y(float(l["rua_verde"])), "5" if d else "3.2", cor, "1" if d else ".4"))
SVG = '<svg id="disp" viewBox="0 0 %d %d" role="img" aria-label="Dispersão entre NDVI e verde visível nos %d trechos">%s</svg>' % (W, H, n, "".join(s))
linha_val = lambda nome, chave: "<tr><td>%s</td><td class=\"n\">%s</td><td class=\"n\">%s</td><td class=\"n\">%s</td><td class=\"n\">%s</td></tr>" % (
    nome, pc(va["por_classe"][chave]["sensibilidade"]), "%s a %s" % (pc(va["por_classe"][chave]["ic95"][0]), pc(va["por_classe"][chave]["ic95"][1])), pc(vb["por_classe"][chave]["sensibilidade"]), va["por_classe"][chave]["n_humano"])
g_rua, g_sat, g_ig = grupo("rua"), grupo("sat"), grupo("igual")
HTML = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "nota2_modelo.html"), encoding="utf-8").read()
sub = dict(
    N=n, H1=br(h1["rho"]), H1IC=ic(h1["ic95"]), H1R=br(h1["pearson"]), FR=br(fr["rho"]), FRIC=ic(fr["ic95"]), VC=br(vc["rho"]), VCIC=ic(vc["ic95"]), NC=br(nc["rho"]), NCIC=ic(nc["ic95"]),
    H3A=br(h3a["rho"]), H3AIC=ic(h3a["ic95"]), H3B=br(h3b["rho"]), H3BIC=ic(h3b["ic95"]), NT=br(nt["rho"]), NTIC=ic(nt["ic95"]),
    H4A=br(h4a["rho"]), H4AIC=ic(h4a["ic95"]), H4B=br(h4b["rho"]), H4BIC=ic(h4b["ic95"]),
    PARES=h5["n_pares"], ICCV=br(h5["rua_verde"]["icc"]), VIESV=pc(h5["rua_verde"]["vies"]).replace("%", ""), LCV="%s a %s" % (br(h5["rua_verde"]["limites_concordancia"][0] * 100, 1), br(h5["rua_verde"]["limites_concordancia"][1] * 100, 1)),
    ICCC=br(h5["rua_svf"]["icc"]), LCC="%s a %s" % (br(h5["rua_svf"]["limites_concordancia"][0] * 100, 0), br(h5["rua_svf"]["limites_concordancia"][1] * 100, 0)), ICCE=br(h5["rua_edificacao"]["icc"]),
    H6=br(h6["rho_entre_modelos"], 3), H6D=br(abs(h6["dif_media"]) * 100, 1), H6H1=br(h6["h1_modelo2"]), H6N=R["H6_fotos_comuns"],
    NSAT=h2["n_sat"], NRUA=h2["n_rua"], NIG=h2["n_igual"], NDISC=h2["n_sat"] + h2["n_rua"],
    VA=pc(va["acerto_global"]), VAIC="%s a %s" % (pc(va["ic95"][0]), pc(va["ic95"][1])), VB=pc(vb["acerto_global"]), VBIC="%s a %s" % (pc(vb["ic95"][0]), pc(vb["ic95"][1])), VPTS="{:,}".format(va["pontos"]).replace(",", "."),
    VALINHAS="\n".join(linha_val(a, b) for a, b in (("Céu", "ceu"), ("Via", "via"), ("Vegetação", "vegetacao"), ("Árvore", "arvore"), ("Edificação", "edificacao"))),
    VMIN=pc(min(F("rua_verde"))), VMAX=pc(max(F("rua_verde")), 0), VMED=pc(st.mean(F("rua_verde")), 0), NMIN=br(min(F("ndvi_atual"))), NMAX=br(max(F("ndvi_atual"))), NMED=br(st.mean(F("ndvi_atual"))),
    TMIN=br(min(F("lst_atual")), 1), TMAX=br(max(F("lst_atual")), 1), AMIN="{:,.0f}".format(min(F("altitude_dem_m"))).replace(",", "."), AMAX="{:,.0f}".format(max(F("altitude_dem_m"))).replace(",", "."),
    CMIN=pc(min(F("rua_svf")), 0), CMAX=pc(max(F("rua_svf")), 0), T1=br(terc[0], 1), T2=br(terc[1], 1), T3=br(terc[2], 1),
    SOLCEU=pc(so["sol_em_ceu"], 0), SOLCOPA=pc(so["sol_em_copa"], 0), SOLEDIF=pc(so["sol_em_edif"], 0),
    GRUA="<td class=\"n\">%d</td><td class=\"n\">%s</td><td class=\"n\">%s</td><td class=\"n\">%s</td>" % (g_rua[0], pc(g_rua[1], 0), br(g_rua[2]), pc(g_rua[3], 0)),
    GSAT="<td class=\"n\">%d</td><td class=\"n\">%s</td><td class=\"n\">%s</td><td class=\"n\">%s</td>" % (g_sat[0], pc(g_sat[1], 0), br(g_sat[2]), pc(g_sat[3], 0)),
    GIG="<td class=\"n\">%d</td><td class=\"n\">%s</td><td class=\"n\">%s</td><td class=\"n\">%s</td>" % (g_ig[0], pc(g_ig[1], 0), br(g_ig[2]), pc(g_ig[3], 0)),
    SVG=SVG)
for kx, v in sub.items(): HTML = HTML.replace("{{%s}}" % kx, str(v))
assert "{{" not in HTML, HTML[HTML.index("{{"):HTML.index("{{") + 40]
os.makedirs(T + "/pacote/notas/transecto-bh-2", exist_ok=True); open(T + "/pacote/notas/transecto-bh-2/index.html", "w", encoding="utf-8").write(HTML)
print("nota gravada;", len(HTML), "caracteres;", {k: sub[k] for k in ("H1", "H1IC", "ICCV", "VA", "H6", "T1", "T2", "T3", "VMIN", "VMAX")})
