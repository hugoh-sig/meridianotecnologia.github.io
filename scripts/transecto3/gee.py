#!/usr/bin/env python3
"""Transecto BH, edição 2 — indicadores de satélite por trecho (Google Earth Engine).

Mesmas fontes, janela e parâmetros da edição 1, para comparabilidade (ver PROTOCOLO.md),
mais a altitude por modelo de terreno. Não inclui nada que o protocolo não preveja.

Lê  : <base>/trilha/segmentos.geojson
Grava: <base>/orbital/indicadores_orbitais.csv      (uma linha por trecho)
       <base>/orbital/camada_<nome>.tif / .png      (camadas do corredor)
       <base>/orbital/corredor.json, parques_municipais.geojson, pracas.geojson

Rodar: python gee.py --projeto SEU_PROJETO --base CAMINHO/_transecto
"""
import argparse, csv, json, pathlib, urllib.error, urllib.parse, urllib.request
import ee

BUFFER_M = 30
COLETA = "2026-12-01"
JANELA = ("2025-12-01", "2026-11-27")          # a mesma da edição 1
CS_MIN = 0.60
ALTURA_MIN_M = 3
ATIVO_DOSSEL = "projects/meta-forest-monitoring-okw37/assets/CanopyHeight"
WFS = "https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs"
CAMADAS_PBH = {"parques_municipais": "ide_bhgeo:PARQUES_MUNICIPAIS", "pracas": "ide_bhgeo:PRACA"}
LOTE = 60                                       # trechos por chamada, para não estourar o limite de resposta


def s2_ndvi(regiao):
    cs = ee.ImageCollection("GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED")
    col = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(regiao).filterDate(*JANELA)
           .linkCollection(cs, ["cs"])
           .map(lambda im: im.updateMask(im.select("cs").gte(CS_MIN)).normalizedDifference(["B8", "B4"]).rename("ndvi")))
    return col.median().rename("ndvi_atual")


def landsat_lst(regiao):
    def prep(im):
        qa = im.select("QA_PIXEL")
        limpo = (qa.bitwiseAnd(1 << 1).eq(0).And(qa.bitwiseAnd(1 << 2).eq(0))
                 .And(qa.bitwiseAnd(1 << 3).eq(0)).And(qa.bitwiseAnd(1 << 4).eq(0)))
        return im.select("ST_B10").multiply(0.00341802).add(149.0).subtract(273.15).updateMask(limpo).rename("lst")
    col = (ee.ImageCollection("LANDSAT/LC08/C02/T1_L2").merge(ee.ImageCollection("LANDSAT/LC09/C02/T1_L2"))
           .filterBounds(regiao).filterDate(*JANELA).map(prep))
    print("  cenas Landsat na janela:", col.size().getInfo())
    return col.median().rename("lst_atual")


def baixar_wfs(camada):
    q = urllib.parse.urlencode({"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                                "typeNames": camada, "outputFormat": "application/json", "srsName": "EPSG:4326"})
    req = urllib.request.Request(f"{WFS}?{q}", headers={"User-Agent": "meridiano-transecto/2.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read().decode("utf-8"))


def primeiro_par(c):
    while isinstance(c[0], (list, tuple)):
        c = c[0]
    return c


def inverter(c):
    return [inverter(x) for x in c] if isinstance(c[0], (list, tuple)) else [c[1], c[0]] + list(c[2:])


def reduzir(imagem, fc_lista, escala):
    """reduceRegions em lotes; devolve {seg: propriedades}."""
    out = {}
    for i in range(0, len(fc_lista), LOTE):
        res = imagem.reduceRegions(collection=ee.FeatureCollection(fc_lista[i:i + LOTE]), reducer=ee.Reducer.mean(), scale=escala).getInfo()
        for f in res["features"]:
            out[f["properties"]["seg"]] = f["properties"]
        print("   trechos reduzidos:", len(out))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--projeto", required=True)
    ap.add_argument("--base", default=str(pathlib.Path(__file__).resolve().parent.parent))
    args = ap.parse_args()
    base = pathlib.Path(args.base); saida = base / "orbital"; saida.mkdir(exist_ok=True)
    ee.Initialize(project=args.projeto)

    gj = json.loads((base / "trilha" / "segmentos.geojson").read_text())
    linhas = [ee.Feature(ee.Geometry.LineString(f["geometry"]["coordinates"]), {"seg": f["properties"]["seg"]}) for f in gj["features"]]
    entornos = [f.buffer(BUFFER_M) for f in linhas]
    corredor = ee.FeatureCollection(entornos).geometry().bounds().buffer(300).bounds()
    print("trechos:", len(linhas))

    # ---- 10 m e 30 m: NDVI, temperatura de superfície, altitude
    dem = ee.ImageCollection("COPERNICUS/DEM/GLO30").filterBounds(corredor).select("DEM").mosaic().rename("altitude_dem_m")
    pilha = ee.Image.cat([s2_ndvi(corredor), landsat_lst(corredor), dem])
    print("Reduzindo NDVI, temperatura e altitude...")
    t10 = reduzir(pilha, entornos, 10)

    # ---- 1 m: altura de dossel
    col = ee.ImageCollection(ATIVO_DOSSEL).filterBounds(corredor)
    print("Imagens de altura de dossel no corredor:", col.size().getInfo(), "| bandas:", col.first().bandNames().getInfo())
    altura = col.mosaic().select([0]).unmask(0).rename("altura_dossel_m")
    print("Reduzindo altura de dossel (1 m)...")
    t1 = reduzir(altura.addBands(altura.gte(ALTURA_MIN_M).rename("cob_dossel")), entornos, 1)

    # ---- parques e praças
    dist = {}
    for nome, camada in CAMADAS_PBH.items():
        print("Baixando da PBH:", camada)
        dados = baixar_wfs(camada)
        for f in dados["features"]:
            g = f.get("geometry")
            if g and primeiro_par(g["coordinates"])[0] > -30:
                g["coordinates"] = inverter(g["coordinates"])
        (saida / f"{nome}.geojson").write_text(json.dumps(dados))
        print("  feições:", len(dados["features"]))
        alvo = ee.FeatureCollection([ee.Feature(ee.Geometry(f["geometry"])) for f in dados["features"] if f.get("geometry")]).filterBounds(corredor.buffer(2000)).geometry()
        dist[nome] = {}
        for i in range(0, len(linhas), LOTE):
            res = ee.FeatureCollection(linhas[i:i + LOTE]).map(lambda f: f.set("d", f.geometry().distance(alvo, 1))).getInfo()
            for f in res["features"]:
                dist[nome][f["properties"]["seg"]] = f["properties"].get("d")

    cols = ["seg", "ndvi_atual", "lst_atual", "altitude_dem_m", "altura_dossel_m", "cob_dossel", "dist_parque_m", "dist_praca_m"]
    arred = lambda v, n: None if v is None else round(v, n)
    with open(saida / "indicadores_orbitais.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols); w.writeheader()
        for seg in sorted(t10):
            a, b = t10[seg], t1.get(seg, {})
            w.writerow({"seg": seg, "ndvi_atual": arred(a.get("ndvi_atual"), 4), "lst_atual": arred(a.get("lst_atual"), 3),
                        "altitude_dem_m": arred(a.get("altitude_dem_m"), 1), "altura_dossel_m": arred(b.get("altura_dossel_m"), 3),
                        "cob_dossel": arred(b.get("cob_dossel"), 4), "dist_parque_m": arred(dist["parques_municipais"].get(seg), 1),
                        "dist_praca_m": arred(dist["pracas"].get(seg), 1)})
    print("gravado:", saida / "indicadores_orbitais.csv", len(t10), "trechos")

    # ---- camadas do corredor
    lim = corredor.coordinates().getInfo()[0]; lons = [c[0] for c in lim]; lats = [c[1] for c in lim]
    (saida / "corredor.json").write_text(json.dumps({"oeste": min(lons), "sul": min(lats), "leste": max(lons), "norte": max(lats),
                                                      "coleta": COLETA, "janela_atual": JANELA, "buffer_m": BUFFER_M}, indent=2))
    camadas = {
        "ndvi_atual": (pilha.select("ndvi_atual"), 10, 2048, dict(min=0.0, max=0.8, palette=["#f7f4ea", "#d9e6b0", "#a3cc7a", "#5fa348", "#2a6f2b", "#0c3d16"])),
        "lst_atual": (pilha.select("lst_atual"), 30, 2048, dict(min=26, max=44, palette=["#2b3a8c", "#3f8fc4", "#a6d5c8", "#f6e58a", "#f29a4a", "#c8322e", "#6e0f1c"])),
        "altitude_dem": (dem, 30, 2048, dict(min=800, max=1200, palette=["#1b2b25", "#3f6b55", "#9fb3aa", "#e8efeb"])),
        "altura_dossel": (altura.toByte(), 3, 3072, dict(min=0, max=20, palette=["#f7f4ea", "#cfe3a6", "#7fb85c", "#2f7a34", "#0c3d16"])),
    }
    for nome, (im, escala, dim, vis) in camadas.items():
        print("Exportando camada:", nome)
        im = im.clip(corredor)
        urllib.request.urlretrieve(im.getDownloadURL({"region": corredor, "scale": escala, "crs": "EPSG:4326", "format": "GEO_TIFF"}), saida / f"camada_{nome}.tif")
        for d in (dim, dim * 3 // 4, dim // 2):           # edição 3: o serviço esgotou o tempo em 2048 px; tenta menor (só a miniatura; a tabela e o .tif não mudam)
            try:
                urllib.request.urlretrieve(im.visualize(**vis).getThumbURL({"region": corredor, "dimensions": d, "crs": "EPSG:3857", "format": "png"}), saida / f"camada_{nome}.png")
                print("  miniatura:", d, "px"); break
            except urllib.error.HTTPError as e:
                print("  miniatura em", d, "px falhou:", e.code)
        else:
            raise SystemExit("miniatura não exportada: " + nome)
    print("Concluído.")


if __name__ == "__main__":
    main()
