#!/usr/bin/env python3
"""
Transecto BH — validação independente dos indicadores (Earth Engine + dado público da PBH).

Terceira fonte sobre os mesmos 101 segmentos:
  1. Altura de dossel a 1 m (Meta/WRI, Global Canopy Height) -> cobertura de copa por segmento.
     Resolve a árvore isolada que o pixel de 10 m do Sentinel-2 dilui.
  2. Parques municipais e praças (IDE-BHGEO, geoserviço WFS da Prefeitura de BH)
     -> distância de cada segmento ao parque/praça mais próximo.

Lê  : trilha/segmentos.geojson
Grava: orbital/validacao_dossel.csv
       orbital/camada_altura_dossel.tif / .png
       orbital/parques_municipais.geojson, orbital/pracas.geojson

Rodar: python gee_validacao.py --projeto SEU_PROJETO

Executado em 26/11/2026 (projeto SEU_PROJETO). Conferido na execução:

  - o ativo ATIVO_DOSSEL existe; banda única "cover_code", selecionada por posição;
  - o WFS devolve lon,lat; normalizar_eixos não precisou inverter.
"""
import argparse
import csv
import json
import pathlib
import urllib.parse
import urllib.request

import ee

BUFFER_M = 30
ALTURA_MIN_M = 3          # pixel conta como copa a partir desta altura
ATIVO_DOSSEL = "projects/meta-forest-monitoring-okw37/assets/CanopyHeight"
WFS = "https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs"
CAMADAS_PBH = {"parques_municipais": "ide_bhgeo:PARQUES_MUNICIPAIS", "pracas": "ide_bhgeo:PRACA"}


def baixar_wfs(camada):
    """Baixa uma camada inteira do WFS da PBH em GeoJSON (EPSG:4326)."""
    q = urllib.parse.urlencode({
        "service": "WFS", "version": "2.0.0", "request": "GetFeature",
        "typeNames": camada, "outputFormat": "application/json", "srsName": "EPSG:4326"})
    req = urllib.request.Request(f"{WFS}?{q}", headers={"User-Agent": "meridiano-transecto/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode("utf-8"))


def primeiro_par(coords):
    while isinstance(coords[0], (list, tuple)):
        coords = coords[0]
    return coords


def inverter(coords):
    if isinstance(coords[0], (list, tuple)):
        return [inverter(c) for c in coords]
    return [coords[1], coords[0]] + list(coords[2:])


def normalizar_eixos(gj):
    """Garante ordem lon,lat (BH: lon ~ -43.9, lat ~ -19.9)."""
    for f in gj["features"]:
        g = f.get("geometry")
        if not g:
            continue
        x, y = primeiro_par(g["coordinates"])[:2]
        if x > -30:  # veio lat,lon
            g["coordinates"] = inverter(g["coordinates"])
    return gj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--base", default=str(pathlib.Path(__file__).resolve().parent))
    args = ap.parse_args()
    base = pathlib.Path(args.base)
    saida = base / "orbital"
    saida.mkdir(exist_ok=True)
    ee.Initialize(project=args.projeto)

    gj = json.loads((base / "trilha" / "segmentos.geojson").read_text())
    linhas_seg = [ee.Feature(ee.Geometry.LineString(f["geometry"]["coordinates"]),
                             {"seg": f["properties"]["seg"]}) for f in gj["features"]]
    fc_linhas = ee.FeatureCollection(linhas_seg)
    fc = fc_linhas.map(lambda f: f.buffer(BUFFER_M))
    corredor = fc.geometry().bounds().buffer(300).bounds()

    # ------------------------------------------------------------------ 1. altura de dossel (1 m)
    col = ee.ImageCollection(ATIVO_DOSSEL).filterBounds(corredor)
    print("Imagens de altura de dossel no corredor:", col.size().getInfo())
    print("Bandas:", col.first().bandNames().getInfo())
    altura = col.mosaic().select([0]).unmask(0).rename("altura_dossel_m")
    copa = altura.gte(ALTURA_MIN_M).rename("cob_dossel")
    tabela = (altura.addBands(copa)
              .reduceRegions(collection=fc, reducer=ee.Reducer.mean(), scale=1)
              .getInfo())
    dossel = {f["properties"]["seg"]: f["properties"] for f in tabela["features"]}

    # ------------------------------------------------------------------ 2. parques e praças (PBH)
    dist = {}
    for nome, camada in CAMADAS_PBH.items():
        print("Baixando da PBH:", camada)
        dados = normalizar_eixos(baixar_wfs(camada))
        (saida / f"{nome}.geojson").write_text(json.dumps(dados))
        print("  feições:", len(dados["features"]))
        geoms = [ee.Feature(ee.Geometry(f["geometry"])) for f in dados["features"] if f.get("geometry")]
        alvo = ee.FeatureCollection(geoms).filterBounds(corredor.buffer(2000)).geometry()
        res = fc_linhas.map(lambda f: f.set("d", f.geometry().distance(alvo, 1))).getInfo()
        dist[nome] = {f["properties"]["seg"]: f["properties"].get("d") for f in res["features"]}

    # ------------------------------------------------------------------ tabela
    cols = ["seg", "altura_dossel_m", "cob_dossel", "dist_parque_m", "dist_praca_m"]
    with open(saida / "validacao_dossel.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        for seg in sorted(dossel):
            d = dossel[seg]
            w.writerow({
                "seg": seg,
                "altura_dossel_m": round(d.get("altura_dossel_m") or 0, 3),
                "cob_dossel": round(d.get("cob_dossel") or 0, 4),
                "dist_parque_m": None if dist["parques_municipais"].get(seg) is None else round(dist["parques_municipais"][seg], 1),
                "dist_praca_m": None if dist["pracas"].get(seg) is None else round(dist["pracas"][seg], 1),
            })
    print("gravado:", saida / "validacao_dossel.csv")

    # ------------------------------------------------------------------ camada para o mapa
    im = altura.clip(corredor)
    urllib.request.urlretrieve(
        im.toByte().getDownloadURL({"region": corredor, "scale": 2, "crs": "EPSG:4326", "format": "GEO_TIFF"}),
        saida / "camada_altura_dossel.tif")
    urllib.request.urlretrieve(
        im.visualize(min=0, max=20, palette=["#f7f4ea", "#cfe3a6", "#7fb85c", "#2f7a34", "#0c3d16"])
          .getThumbURL({"region": corredor, "dimensions": 3840, "crs": "EPSG:3857", "format": "png"}),
        saida / "camada_altura_dossel.png")
    print("Concluído.")


if __name__ == "__main__":
    main()
