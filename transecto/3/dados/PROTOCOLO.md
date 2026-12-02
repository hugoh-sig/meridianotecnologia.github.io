# Transecto BH, edição 3 — protocolo

Escrito em 01/12/2026, 19h20, **antes** de qualquer medida nas imagens. Até aqui só foram feitos o inventário
dos arquivos, o posicionamento das fotos e a divisão do percurso em trechos (`trilha.py`, o mesmo da edição 2).

## O que é esta coleta

Coleta de 01/12/2026, das 08h33 às 09h14, com a câmera 360° no teto do veículo. Percurso de 5,0 km; depois
do corte das pontas (500 m em cada extremo e raio de 300 m da partida), 3,95 km em **79 trechos de 50 m**,
com 408 fotos úteis. 78 dos 79 trechos ficam a menos de 30 m de um trecho da edição 1 (26/11/2026,
13h35 às 13h55, câmera atrás do para-brisa).

A coleta existe para uma pergunta: a correlação entre o verde da rua e o do satélite subiu de 0,78
(edição 1) para 0,93 (edição 2) por causa da posição da câmera ou por causa do percurso? Aqui o percurso
é o da edição 1 e a câmera é a da edição 2.

## Medidas

As mesmas da edição 2, com o mesmo código: cinco vistas de 100°, SegFormer-B5 treinado no ADE20K, mapa de
classes na esfera, peso por ângulo sólido, verde visível entre −30° e +60°, verde de frente (o recorte
equivalente ao da edição 1), céu aberto. Satélite: mesmas fontes e a mesma janela das edições 1 e 2
(01/12/2025 a 27/11/2026), entorno de 30 m de cada trecho.

Pareamento com a edição 1: cada trecho desta coleta é pareado ao trecho da edição 1 com o ponto médio
mais próximo, até 30 m, sem repetir trecho da edição 1. Os valores da edição 1 são os publicados
(`cruzamento_segmentos.csv`), sem reprocessamento.

## Hipóteses

- **H1 (réplica).** O verde visível acompanha o NDVI nos trechos desta coleta: correlação de Spearman
  positiva, com intervalo de 95% acima de zero.
- **H2 (efeito da câmera, a principal).** Nos trechos pareados, a correlação com o NDVI é maior com a câmera
  no teto do que foi com a câmera no para-brisa. Mede-se a diferença entre as duas correlações, com
  intervalo de 95%. Previsão: diferença positiva. Se o intervalo incluir zero, o resultado é
  "não foi possível distinguir".
- **H2b (campo de visão ou posição?).** A mesma comparação usando o verde de frente desta coleta, que tem a
  câmera no teto mas o campo de visão da edição 1. Se H2 for positiva e H2b não, o ganho vem da vista
  completa; se as duas forem, vem da posição.
- **H3 (as duas câmeras concordam?).** Nos trechos pareados, o verde do para-brisa e o verde do teto
  ordenam os trechos da mesma forma: Spearman e concordância ICC(2,1), para o verde visível e para o
  verde de frente.
- **H4 (os discordantes).** Dos trechos pareados que na edição 1 tinham rua e satélite em desacordo
  (|D| ≥ 0,25), quantos passam a concordar com a câmera no teto, e quantos dos concordantes passam a
  discordar. Descritivo: o número de trechos é pequeno para teste.

Exploratório, sem hipótese: céu aberto e temperatura de superfície; altitude.
**Não será avaliado:** sombra (céu parcialmente nublado) e repetição entre ida e volta (não há).

## Estatística

Como na edição 2: Spearman; reamostragem em blocos de 10 trechos, 2.000 repetições, semente 20261201;
diferença de postos D com limiar 0,25; ICC(2,1). Para H2 e H2b a reamostragem é pareada: os mesmos blocos
de trechos entram nas duas correlações.

## Validação manual

630 pontos: 21 fotos sorteadas (7 em cada terço do percurso), 30 pontos por foto, classificados pelo responsável
sem ver a resposta do modelo. Semente 20261201. Acerto global e por classe, com intervalo de Wilson.

## Privacidade

Como na edição 2: pontas cortadas, rostos e placas borrados por detecção automática, revisão humana de
todas as imagens antes de publicar, sem velocidade do veículo e sem dados pessoais do Garmin.

## Limites conhecidos antes de medir

- **Dia e hora diferentes.** Edição 1 no começo da tarde de 26/11, esta na manhã de 01/12. Parte de
  qualquer diferença pode vir da luz, não da câmera. A H2 compara correlações com o mesmo satélite, o que
  reduz mas não elimina esse efeito.
- **Câmera montada virada para trás.** O centro da imagem olha para a caçamba. Cada foto é girada 180° em
  torno do eixo vertical antes de qualquer medida (deslocamento de meia largura da imagem, sem perda).
- **Trânsito.** Veículo parado em metade do tempo; alguns trechos têm uma única foto útil, e veículos
  vizinhos ocupam mais da vista do que na edição 2.
- **Poucos trechos.** 79, contra 273 da edição 2: intervalos mais largos.
- **Um modelo só.** A edição 2 mostrou que o segundo modelo ordena os trechos quase da mesma forma
  (0,99); aqui não se repete essa conferência.
- 62 fotos do início sem posição de GPS, descartadas.

## Emendas

(Datadas, acrescentadas abaixo; o texto acima não é alterado.)

### Emenda de 01/12/2026, 20h20 — borda do veículo fora da máscara (escrita antes de ver qualquer resultado)

A segmentação terminou (408 fotos) e a tabela de satélite está completa (79 trechos). Antes de rodar a
análise, mediu-se, em cerca de 100 mapas de cada edição, que a máscara do veículo herdada da
edição 2 deixa de fora, nesta coleta, uma borda do próprio veículo: ela entra como "veículos" e ocupa
3,1% da faixa medida (mediana; 2,4% a 4,1% entre os percentis 10 e 90). Na edição 2 era 0,2%.

Decisão: a medida principal **não muda** (mesma máscara, mesmos mapas), para manter o código da edição 2.
Como a parcela é quase constante, o efeito esperado é reduzir todos os percentuais em cerca de 3% do
valor, sem alterar a ordem dos trechos. Para conferir, acrescenta-se uma **análise de sensibilidade**:
o verde visível é recalculado a partir dos mesmos mapas com a máscara estendida 50 px para cima
(no mapa de 2048×1024), e H1, H2 e H3 são repetidas com esse valor. As conclusões valem pela medida
principal; a sensibilidade é relatada ao lado. Onde as duas divergirem, isso é dito.

Outros registros da execução: a miniatura da camada de NDVI foi exportada em 1536 px em vez de 2048
(tempo esgotado no serviço); afeta só a imagem de exibição, a tabela é idêntica nas duas execuções.

### Esclarecimento de 01/12/2026, 22h30 — "duas câmeras"

Onde este protocolo fala em "duas câmeras" ou em "a câmera da edição 2", trata-se do mesmo equipamento
nas três edições (câmera 360°). O que muda é a posição e o aproveitamento da imagem: atrás do para-brisa,
usando só o recorte para a frente (edição 1), ou no teto, usando a vista completa (edições 2 e 3).
O texto original foi mantido; nenhuma hipótese ou medida muda com este esclarecimento.
