"""Fichas de trecho do Transecto BH.

Lê transecto/dados/segmentos.geojson (um registro por segmento de 50 m) e escreve:
  transecto/dados/fichas.json   dados que a página usa
  transecto/dados/fichas.csv    a mesma tabela, para baixar
  transecto/fichas/index.html   a página, a partir de fichas_modelo.html (tabela estática incluída)

Nada é recalculado a partir das imagens: as frações de classe, os indicadores orbitais e a
diferença de postos vêm das etapas anteriores. Aqui só se derivam a declividade e os postos.

Uso (na raiz do site):  python3 scripts/transecto/fichas.py
"""
import csv, json, math, os

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
DADOS = os.path.join(RAIZ, "transecto", "dados")
LIMIAR_D = 0.25          # convenção declarada na nota técnica
PASSO_M = 50.0
CLASSES = ["verde", "ceu", "edificacao", "via", "calcada", "veiculos", "pessoas", "mobiliario"]


def br(v, casas):
    return f"{v:.{casas}f}".replace(".", ",")


def pct(v):
    """Arredonda meio para cima, como o Math.round da página, para tabela e ficha baterem."""
    return math.floor(v + 0.5)


def postos(valores):
    """Posto 1 = maior valor. Empates recebem o menor posto do grupo."""
    ordem = sorted(valores, reverse=True)
    return [ordem.index(v) + 1 for v in valores]


def main():
    g = json.load(open(os.path.join(DADOS, "segmentos.geojson"), encoding="utf-8"))
    P = [f["properties"] for f in g["features"]]
    n = len(P)
    alt = [p["alt_m"] for p in P]
    segs = []
    for i, p in enumerate(P):
        a, b = max(i - 1, 0), min(i + 1, n - 1)
        decl = (alt[b] - alt[a]) / (PASSO_M * (b - a)) * 100      # % no sentido do percurso
        d = p["discordancia"]
        grupo = "rua" if d >= LIMIAR_D else "sat" if d <= -LIMIAR_D else "igual"
        segs.append({
            "s": p["seg"], "km0": p["dist_ini_m"], "foto": p["foto_ref"].split(".")[0],
            "n": p["n_uteis"], "alt": round(alt[i], 1), "decl": round(decl, 1),
            "comp": [round(p["rua_" + c], 4) for c in CLASSES],
            "ndvi": round(p["ndvi_atual"], 3), "lst": round(p["lst_atual"], 1),
            "copa": round(p["cob_dossel"], 3), "hdossel": round(p["altura_dossel_m"], 1),
            "dparque": round(p["dist_parque_m"]), "dpraca": round(p["dist_praca_m"]),
            "D": round(d, 2), "grupo": grupo,
        })
    for chave, origem in (("verde", [s["comp"][0] for s in segs]), ("ndvi", [s["ndvi"] for s in segs]),
                          ("copa", [s["copa"] for s in segs]), ("lst", [s["lst"] for s in segs])):
        for s, r in zip(segs, postos(origem)):
            s["p_" + chave] = r

    json.dump({"classes": CLASSES, "limiar_d": LIMIAR_D, "segs": segs},
              open(os.path.join(DADOS, "fichas.json"), "w", encoding="utf-8"),
              ensure_ascii=False, separators=(",", ":"))

    cols = ["trecho", "km_ini", "km_fim", "foto_ref", "n_imagens", "altitude_m", "declividade_pct"] + \
           ["rua_" + c for c in CLASSES] + ["ndvi", "temp_superficie_c", "cob_copa", "altura_dossel_m",
           "dist_parque_m", "dist_praca_m", "dif_postos_D", "leitura",
           "posto_verde", "posto_ndvi", "posto_copa", "posto_temp"]
    NOME = {"rua": "rua mais verde que o satelite", "sat": "satelite mais verde que a rua", "igual": "concordante"}
    with open(os.path.join(DADOS, "fichas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(cols)
        for s in segs:
            w.writerow([s["s"], s["km0"] / 1000, (s["km0"] + 50) / 1000, s["foto"], s["n"], s["alt"], s["decl"]] +
                       s["comp"] + [s["ndvi"], s["lst"], s["copa"], s["hdossel"], s["dparque"], s["dpraca"],
                       s["D"], NOME[s["grupo"]], s["p_verde"], s["p_ndvi"], s["p_copa"], s["p_lst"]])

    LEIT = {"rua": "Rua mais verde", "sat": "Satélite mais verde", "igual": "Concordante"}
    linhas = []
    for s in segs:
        linhas.append(
            f'<tr id="t{s["s"]}"><th scope="row"><a href="#t{s["s"]}">{s["s"]}</a></th><td>{br(s["km0"]/1000,2)}</td>'
            f'<td>{pct(s["comp"][0]*100)}%</td><td>{pct(s["comp"][1]*100)}%</td><td>{pct(s["comp"][2]*100)}%</td>'
            f'<td>{br(s["ndvi"],2)}</td><td>{pct(s["copa"]*100)}%</td><td>{br(s["lst"],1)}</td>'
            f'<td>{br(s["decl"],1)}</td><td class="l">{LEIT[s["grupo"]]}</td></tr>')
    modelo = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fichas_modelo.html"), encoding="utf-8").read()
    assert "<!--LINHAS-->" in modelo
    os.makedirs(os.path.join(RAIZ, "transecto", "fichas"), exist_ok=True)
    open(os.path.join(RAIZ, "transecto", "fichas", "index.html"), "w", encoding="utf-8").write(
        modelo.replace("<!--LINHAS-->", "\n".join(linhas)))
    k = {x: sum(1 for s in segs if s["grupo"] == x) for x in ("rua", "sat", "igual")}
    print(n, "trechos;", k, "; declividade de", min(s["decl"] for s in segs), "a", max(s["decl"] for s in segs), "%")


if __name__ == "__main__":
    main()
