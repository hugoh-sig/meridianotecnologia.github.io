# Procedência — Transecto BH, edição 2

Gerado em 28/11/2026. Complementa a Nota técnica 2 (`/notas/transecto-bh-2/`). O protocolo, com as
alterações datadas, está em `PROTOCOLO.md`.

## Insumos próprios (não versionados; 7,7 GB)

- Câmera: GoPro MAX 2, firmware H24.02.01.34.00, no teto do veículo. 1.248 fotos `.36P`
  (7680×3840), 28/11/2026, 15h27 a 16h16 (UTC−3).
- GPS de apoio: Garmin Instinct Solar, atividade de 28/11/2026. Altitude do relógio não usada.
- Excluídos da análise publicada: os primeiros e os últimos 500 m do percurso e tudo a menos de
  300 m do ponto de partida (`trilha.py`).
- Hashes SHA-256 das 789 fotos usadas e do arquivo `.fit`: `hashes_insumos.csv`.

## Insumos públicos

- Sentinel-2 SR harmonizado e Cloud Score+, janela 2025-12-01 a 2026-11-27; Landsat 8 e 9, Coleção 2
  Nível 2, mesma janela; altura de dossel `projects/meta-forest-monitoring-okw37/assets/CanopyHeight`;
  Copernicus DEM GLO-30 (`COPERNICUS/DEM/GLO30`, banda DEM). Google Earth Engine, extração em 28/11/2026.
- Parques municipais e praças: WFS da IDE-BHGEO, consulta em 28/11/2026 (84 parques, 865 praças).

## Modelos

| Uso | Modelo | Origem |
|---|---|---|
| Segmentação principal | SegFormer-B5, ADE20K, 640 px | Hugging Face, `nvidia/segformer-b5-finetuned-ade-640-640` |
| Segundo modelo (H6) | SegFormer-B5, Cityscapes, 1024 px, sem passada espelhada | Hugging Face, `nvidia/segformer-b5-finetuned-cityscapes-1024-1024` |
| Rostos | YuNet | github.com/opencv/opencv_zoo, face_detection_yunet_2023mar.onnx, SHA-256 `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4` |
| Placas | YOLOv9 | pacote PyPI open-image-models, `yolo-v9-s-608-license-plate-end2end` |

As revisões dos modelos do Hugging Face usadas na execução estão em `revisoes_modelos.txt`.

## Ambiente

- Segmentação, satélite e parte da detecção: macOS, Apple M2, Python 3.12; torch 2.15.0; transformers 5.24.1;
  opencv 5.1.0; numpy 2.5.5; earthengine-api 1.7.53; onnxruntime 1.32.0.
- Trilha, análise, borrão, peça e nota: Linux, Python 3.10.12; opencv 5.0.0; numpy 2.2.6. As 272 primeiras
  fotos da detecção de rostos e placas foram feitas neste ambiente (onnxruntime 1.23.2); 20 fotos refeitas no
  outro ambiente deram as mesmas detecções.

## Ordem de execução

1. `trilha.py` — posição de cada foto, corte de privacidade, trechos de 50 m.
2. `rua.py` — cinco vistas por foto, segmentação, mapa de classes da esfera, medidas por foto.
3. `gee.py` — NDVI, temperatura de superfície, altitude, altura de dossel, parques e praças por trecho.
   A miniatura da altura de dossel foi reduzida de 3840 para 3072 px por limite do serviço; a tabela não muda.
4. `privacidade.py` — rostos e placas, em coordenadas da esfera.
5. `valida_amostra.py` — sorteio dos pontos de validação e página local de classificação.
6. `sol.py`, `analise.py` — posição do sol, hipóteses H1 a H6, validação, sombra.
7. `publica.py` — faixas panorâmicas com borrão. Revisão humana das 273 imagens em 28/11/2026.
8. `site2.py`, `nota2.py` — peça interativa e nota técnica.

Os caminhos nos scripts (`~/mnt/2026-11-28`) são os do ambiente de trabalho; a variável
`TRANSECTO_RAIZ` os substitui.

## Vídeos (28/11/2026)

- `transecto/2/video/abertura.mp4` (1280×720, 25 s, sem som) e as duas capas: gerados por `video2.py abertura`, com 375 fotos seguidas do segundo trecho, no recorte voltado para a frente, a partir das imagens já borradas. O responsável assistiu ao vídeo e o aprovou antes da publicação.
- `video2.py subida` e `video2_volta.py` geram os vídeos verticais de divulgação, que não ficam no site.
