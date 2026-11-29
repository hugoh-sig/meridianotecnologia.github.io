# Procedência — Transecto BH

Gerado em 26/11/2026. Complementa a Nota técnica 1 (`/notas/transecto-bh/`).

## Insumos próprios (não versionados; 13,1 GB)

- Câmera: GoPro MAX 2, firmware H24.02.01.34.00. Sequência GSAB5155–GSAB5714 (560 fotos `.36P`, 7680×3840), 26/11/2026, 13h35–13h55 (UTC−3).
- GPS de apoio: Garmin Instinct Solar, atividade `2026-11-26-13-35-44.fit`.
- Os primeiros 500 m do percurso foram excluídos da análise publicada (`corte.py`), para não expor o ponto de partida.
- Hashes SHA-256 das 339 fotos usadas e do arquivo `.fit`: `hashes_insumos.csv`.

## Insumos públicos

- Sentinel-2 SR harmonizado (`COPERNICUS/S2_SR_HARMONIZED`) e Cloud Score+ (`GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED`), janela 2025-12-01 a 2026-11-27, via Google Earth Engine, extração em 26/11/2026.
- Landsat 8 e 9, Coleção 2 Nível 2 (`LANDSAT/LC08/C02/T1_L2`, `LANDSAT/LC09/C02/T1_L2`), mesma janela.
- Altura de dossel: `projects/meta-forest-monitoring-okw37/assets/CanopyHeight`, banda `cover_code`. Apesar do nome, o valor é a altura do dossel em metros: o script de exemplo do catálogo comunitário do Earth Engine (`users/sat-io/awesome-gee-catalog-examples:agriculture-vegetation-forestry/GLOBAL-1m-CANOPY-HEIGHT`) lê essa banda e a apresenta como "Canopy Height [m]". Conferido em 26/11/2026; não foi encontrada tabela formal de bandas.
- Parques municipais e praças: WFS da IDE-BHGEO (`ide_bhgeo:PARQUES_MUNICIPAIS`, `ide_bhgeo:PRACA`), consulta em 26/11/2026: 84 parques, 865 praças.

## Modelos

| Arquivo | Origem | SHA-256 |
|---|---|---|
| `bisenetv2_city.pth` | github.com/CoinCheung/BiSeNet, release 0.0.0, model_final_v2_city.pth | `a6f4f9f5967bc6d249ec3fa6524d767f11244fc09e6aefb80dc82c7dba1b8228` |
| `bisenetv2.py` | github.com/CoinCheung/BiSeNet, lib/models/bisenetv2.py (master em 26/11/2026) | `c67cb04995daedee1de09dcacd432d0666962f4b201ee4b78b359856b41f2a44` |
| `yunet.onnx` | github.com/opencv/opencv_zoo, face_detection_yunet_2023mar.onnx | `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` |
| `lpd.onnx` | github.com/opencv/opencv_zoo, license_plate_detection_lpd_yunet_2023mar.onnx | `6d4978a7b6d25514d5e24811b82bfb511d166bdd8ca3b03aa63c1623d4d039c7` |
| `yolo-v9-s-608-license-plates-end2end.onnx` | github.com/ankandrew/open-image-models, release assets (pacote PyPI open-image-models 0.6.0) | `2b878b38d9aa07b6ddc3ea75c4ffcb39869bc5c218e0a14002f60ab2f7b0be9a` |

## Ambiente

- Python 3.10.12; torch 2.14.1+cu130; opencv 5.0.0; numpy 2.2.6; Pillow 12.3.0
- fitdecode 0.11.0; exifread 3.5.1; earthengine-api (versão do `.venv` local, não registrada)
- ffmpeg version 4.4.2-0ubuntu0.22.04.1 Copyright (c) 2000-2021 the FFmpeg developers

## Ordem de execução

1. `fit.py`, `exif.py`, `cross.py`, `trilha.py` — trilha única e segmentos de 50 m.
2. `processa.py` (usa `prep.py`, `prep2.py`) — recorte do para-brisa, segmentação, primeira passada de borrão, indicadores por foto.
3. `gee_indicadores.py`, `gee_validacao.py` — indicadores orbitais e validação (Earth Engine, projeto do usuário).
4. `limpo.py` (usa `placas_yolo.py`) — borrão das imagens publicadas, refeito a partir das fotos originais: rostos (YuNet) e cabeças restritos às máscaras de pessoa e veículo; placas pelo detector YOLOv9. Substitui `passada2.py` e `passada3.py`, usados na primeira publicação e mantidos como registro.
5. `corte.py` — exclusão dos primeiros 500 m, renumeração e tabelas publicadas.
6. `video.py`, `video_limpo.py` e ffmpeg — vídeos.

## O que não é reproduzível a partir do repositório

- As fotos originais não são distribuídas (rostos e placas). Os hashes permitem conferir que uma cópia é a mesma.
- Os scripts foram escritos durante a análise e têm caminhos fixos da máquina de trabalho; não foram reexecutados do zero em ambiente limpo.
- Os indicadores orbitais dependem do estado dos catálogos do Earth Engine na data da extração.

## Fichas de trecho (27/11/2026)
`fichas.py` lê `transecto/dados/segmentos.geojson` e gera `transecto/dados/fichas.json`,
`transecto/dados/fichas.csv` e `transecto/fichas/index.html` (a partir de `fichas_modelo.html`).
Não reprocessa imagens. Deriva apenas: declividade (diferença de altitude entre os trechos
vizinhos, dividida pela distância entre eles) e postos (1 = maior valor) de verde visível,
NDVI, cobertura de copa e temperatura de superfície. Só biblioteca padrão do Python.

## Vídeos verticais (27/11/2026)
`vertical1.py` a `vertical4.py` montam vídeos 1080x1920 para redes sociais a partir das imagens
já borradas, das máscaras, de `transecto/dados/fichas.json`, da camada de altura das árvores e
dos parques municipais (IDE-BHGEO). Dependem de Pillow, ffmpeg e da fonte Lato; os caminhos de
entrada apontam para a pasta de trabalho local. Os vídeos não são versionados.
