"""Edição 3, emenda de 20h20: recalcula os indicadores com a máscara do veículo estendida 50 px para cima,
a partir dos mesmos mapas. Grava rua/indicadores_fotos_<modelo>_sens.csv (mesmas colunas)."""
import csv, glob, os, sys
import numpy as np, cv2
sys.argv = sys.argv[:1]; import rua
M = "nvidia_segformer-b5-finetuned-ade-640-640"; V2 = rua.VEICULO.copy(); V2[:-50] |= rua.VEICULO[50:]
fs = sorted(glob.glob(rua.T + "/mapas/" + M + "/*.png")); out = []
for f in fs:
    e = cv2.imread(f, 0); e[V2] = rua.PROPRIO; out.append({"arquivo": os.path.basename(f)[:-4] + ".36P", **rua.medidas(e)})
with open(rua.T + "/rua/indicadores_fotos_%s_sens.csv" % M, "w", newline="") as f:
    w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), "fotos")
