#!/usr/bin/env python3
"""
Transecto BH — indicadores orbitais por segmento de rua (Google Earth Engine).

Lê  : _transecto/trilha/segmentos.geojson  (101 segmentos de 50 m)
Grava: _transecto/orbital/indicadores_orbitais.csv   (uma linha por segmento)
       _transecto/orbital/camada_<nome>.tif / .png   (camadas do corredor para o mapa)
       _transecto/orbital/corredor.json              (limites das camadas, para sobrepor na web)

Uso (uma vez):   pip install earthengine-api
                 earthengine authenticate
Rodar:           python gee_indicadores.py --projeto SEU_PROJETO_GCP

Executado em 26/11/2026 no projeto SEU_PROJETO, sem correções.
"""
import argparse
import csv
import json
import pathlib
import urllib.request

import ee

# ----------------------------------------------------------------------------- parâmetros
BUFFER_M = 30            # entorno de cada segmento (m) para a média dos pixels
COLETA = "2026-11-26"    # data da coleta de campo
ATUAL = ("2025-12-01", "2026-11-27")   # janela "atual": 12 meses até a coleta
ANOS_NDVI = list(range(2019, 2027))    # Sentinel-2 SR (10 m)
ANOS_LST = list(range(2014, 2027))     # Landsat 8/9 (banda termal, 30 m reamostrado)
CS_MIN = 0.60            # limiar do Cloud Score+ (0 = nuvem, 1 = limpo)


def s2_ndvi(inicio, fim, regiao):
    """Mediana de NDVI do Sentinel-2 (10 m) com máscara Cloud Score+."""
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    col = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
           .filterBounds(regiao).filterDate(inicio, fim)
           .linkCollection(cs, ["cs"])
           .map(lambda im: im.updateMask(im.select("cs").gte(CS_MIN))
                .normalizedDifference(["B8", "B4"]).rename("ndvi")))
    return col.median()


def landsat_lst(inicio, fim, regiao):
    """Mediana da temperatura de superfície (°C) do Landsat 8/9 Collection 2 Level 2."""
    def prep(im):
        qa = im.select("QA_PIXEL")
        limpo = (qa.bitwiseAnd(1 << 1).eq(0)     # nuvem dilatada
                 .And(qa.bitwiseAnd(1 << 2).eq(0))   # cirrus
                 .And(qa.bitwiseAnd(1 << 3).eq(0))   # nuvem
                 .And(qa.bitwiseAnd(1 << 4).eq(0)))  # sombra
        lst = im.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15)
        return lst.updateMask(limpo).rename("lst")
    l8 = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
    l9 = ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")
    col = l8.merge(l9).filterBounds(regiao).filterDate(inicio, fim).map(prep)
    return col.median()


def dynamic_world(inicio, fim, regiao):
    """Probabilidade média de árvores, gramíneas e área construída (Dynamic World, 10 m)."""
    col = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1")
           .filterBounds(regiao).filterDate(inicio, fim)
           .select(["trees", "grass", "built"]))
    return col.mean().rename(["dw_arvores", "dw_gramineas", "dw_construido"])


def baixar(url, destino):
    urllib.request.urlretrieve(url, destino)
    print("  gravado:", destino)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True, help="ID do projeto Google Cloud com Earth Engine habilitado")
    ap.add_argument("--base", default=str(pathlib.Path(__file__).resolve().parent),
                    help="pasta _transecto (padrão: a pasta deste script)")
    args = ap.parse_args()

    base = pathlib.Path(args.base)
    saida = base / "orbital"
    saida.mkdir(exist_ok=True)
    ee.Initialize(project=args.projeto)

    # ------------------------------------------------------------------------- segmentos
    gj = json.loads((base / "trilha" / "segmentos.geojson").read_text())
    feats = [ee.Feature(ee.Geometry.LineString(f["geometry"]["coordinates"]).buffer(BUFFER_M),
                        {"seg": f["properties"]["seg"]})
             for f in gj["features"]]
    fc = ee.FeatureCollection(feats)
    corredor = fc.geometry().bounds().buffer(300).bounds()

    # ------------------------------------------------------------------------- imagem multibanda
    bandas = [
        s2_ndvi(*ATUAL, corredor).rename("ndvi_atual"),
        landsat_lst(*ATUAL, corredor).rename("lst_atual"),
        dynamic_world(*ATUAL, corredor),
    ]
    for ano in ANOS_NDVI:
        bandas.append(s2_ndvi(f"{ano}-01-01", f"{ano + 1}-01-01", corredor).rename(f"ndvi_{ano}"))
    for ano in ANOS_LST:
        bandas.append(landsat_lst(f"{ano}-01-01", f"{ano + 1}-01-01", corredor).rename(f"lst_{ano}"))
    pilha = ee.Image.cat(bandas)

    # ------------------------------------------------------------------------- tabela por segmento
    print("Reduzindo por segmento...")
    tabela = pilha.reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=10).getInfo()
    linhas = sorted((f["properties"] for f in tabela["features"]), key=lambda p: p["seg"])
    colunas = ["seg"] + sorted({k for l in linhas for k in l} - {"seg"})
    with open(saida / "indicadores_orbitais.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, colunas)
        w.writeheader()
        for l in linhas:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in l.items()})
    print("  gravado:", saida / "indicadores_orbitais.csv", f"({len(linhas)} segmentos)")

    # ------------------------------------------------------------------------- camadas do corredor
    limites = corredor.coordinates().getInfo()[0]
    lons = [c[0] for c in limites]
    lats = [c[1] for c in limites]
    (saida / "corredor.json").write_text(json.dumps(
        {"oeste": min(lons), "sul": min(lats), "leste": max(lons), "norte": max(lats),
         "coleta": COLETA, "janela_atual": ATUAL, "buffer_m": BUFFER_M}, indent=2))

    camadas = {
        "ndvi_atual": dict(min=0.0, max=0.8,
                           palette=["#f7f4ea", "#d9e6b0", "#a3cc7a", "#5fa348", "#2a6f2b", "#0c3d16"]),
        "lst_atual": dict(min=28, max=44,
                          palette=["#2b3a8c", "#3f8fc4", "#a6d5c8", "#f6e58a", "#f29a4a", "#c8322e", "#6e0f1c"]),
        "dw_construido": dict(min=0.0, max=0.8,
                              palette=["#f5f5f2", "#d6cfc4", "#a89b8c", "#6b5f55", "#2e2925"]),
    }
    for nome, vis in camadas.items():
        print("Exportando camada:", nome)
        im = pilha.select(nome).clip(corredor)
        baixar(im.getDownloadURL({"region": corredor, "scale": 10, "crs": "EPSG:4326",
                                  "format": "GEO_TIFF"}), saida / f"camada_{nome}.tif")
        baixar(im.visualize(**vis).getThumbURL({"region": corredor, "dimensions": 2048,
                                                "crs": "EPSG:3857", "format": "png"}),
               saida / f"camada_{nome}.png")

    print("Concluído.")


if __name__ == "__main__":
    main()
