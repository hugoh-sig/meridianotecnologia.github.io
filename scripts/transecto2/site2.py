"""Monta a peça interativa da edição 2 em _transecto/pacote/transecto/2/.
Lê cruzamento/segmentos.csv, trilha/, mapas/ (modelo principal), orbital/camada_*.png e web/.
Grava dados/transecto2.json, dados/segmentos.csv, masc/*.png, camadas/*.jpg, index.html
(a partir de site2_modelo.html) e, com o argumento 'imagens', copia web/*.jpg para img/."""
import csv, json, os, shutil, sys
import numpy as np, cv2
RAIZ = os.environ.get("TRANSECTO_RAIZ", os.path.expanduser("~/mnt/2026-11-28")); T = RAIZ + "/_transecto"; P = T + "/pacote/transecto/2"
MODELO = "nvidia_segformer-b5-finetuned-ade-640-640"; EL_TOPO, EL_BASE, EH = 68.0, -12.0, 1024
for d in ("dados", "masc", "camadas", "img"): os.makedirs(P + "/" + d, exist_ok=True)
L = list(csv.DictReader(open(T + "/cruzamento/segmentos.csv"))); gj = json.load(open(T + "/trilha/segmentos.geojson"))
prop = {f["properties"]["seg"]: f["properties"] for f in gj["features"]}
F = [r for r in csv.DictReader(open(T + "/trilha/fotos.csv")) if r["publicavel"] == "True"]
fl = lambda v: float(v) if v not in ("", "nan", None) else None
segs = []
for l in L:
    s = int(l["seg"]); p = prop[s]
    segs.append(dict(s=s, f=p["foto_ref"][:8], d=p["dist_ini_m"], t=int(l["trecho"]), lat=round(float(l["lat"]), 6), lon=round(float(l["lon"]), 6), h=l["hora"][:5], n=int(l["n_fotos"]),
                     verde=round(float(l["rua_verde"]), 4), arv=round(float(l["rua_arvore"]), 4), ceu=round(float(l["rua_svf"]), 4), edif=round(float(l["rua_edificacao"]), 4),
                     ndvi=round(float(l["ndvi_atual"]), 3), lst=round(float(l["lst_atual"]), 1), copa=round(float(l["cob_dossel"]), 3), alt=round(float(l["altitude_dem_m"])),
                     D=round(float(l["dif_postos_D"]), 2), lei=l["leitura"], sol=[fl(l.get("sol_em_ceu")), fl(l.get("sol_em_copa")), fl(l.get("sol_em_edif"))]))
rota = [[] ]
for i, r in enumerate(F):
    if i and r["trecho"] != F[i - 1]["trecho"]: rota.append([])
    rota[-1].append([round(float(r["lat"]), 5), round(float(r["lon"]), 5)])
lim = json.load(open(T + "/orbital/corredor.json"))
json.dump(dict(limites={k: lim[k] for k in ("oeste", "sul", "leste", "norte")}, rota=rota, segs=segs), open(P + "/dados/transecto2.json", "w"), separators=(",", ":"))
# tabela para baixar: sem velocidade
fora = {"vel_kmh"}; cols = [c for c in L[0] if c not in fora]
with open(P + "/dados/segmentos.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["foto_ref", "dist_ini_m"] + cols, extrasaction="ignore"); w.writeheader()
    for l in L: w.writerow({**l, "foto_ref": prop[int(l["seg"])]["foto_ref"][:8], "dist_ini_m": prop[int(l["seg"])]["dist_ini_m"]})
# máscaras na mesma faixa das imagens
y0, y1 = int((90 - EL_TOPO) / 180 * EH), int((90 - EL_BASE) / 180 * EH)
for s in segs:
    m = cv2.imread("%s/mapas/%s/%s.png" % (T, MODELO, s["f"]), 0); cv2.imwrite(P + "/masc/" + s["f"] + ".png", m[y0:y1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
for n in ("ndvi_atual", "lst_atual", "altitude_dem", "altura_dossel"):
    im = cv2.imread(T + "/orbital/camada_%s.png" % n, cv2.IMREAD_UNCHANGED); a = im[..., 3:4].astype(np.float32) / 255
    rgb = (im[..., :3] * a + np.array([18, 21, 12], np.float32) * (1 - a)).astype(np.uint8)
    cv2.imwrite(P + "/camadas/" + n + ".jpg", cv2.resize(rgb, (1739, 2048), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 82])
shutil.copy(T + "/scripts/site2_modelo.html", P + "/index.html")
if len(sys.argv) > 1 and sys.argv[1] == "imagens":
    for s in segs: shutil.copy(T + "/web/" + s["f"] + ".jpg", P + "/img/" + s["f"] + ".jpg")
print(len(segs), "trechos;", sum(len(r) for r in rota), "pontos de rota em", len(rota), "partes")
