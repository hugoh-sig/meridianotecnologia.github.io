# Protocolo — Transecto BH, edição 2 (coleta de 28/11/2026)

Escrito em 28/11/2026, às 16h55 (UTC−3), **antes** de qualquer segmentação ou consulta de
satélite desta coleta. Até aqui só foram lidos os metadados das fotos, o arquivo do Garmin e
oito fotos de amostra, para montar a trilha. Alterações posteriores entram no fim, datadas.

## 1. Pergunta

O que a edição 1 encontrou (o verde visto da rua acompanha o NDVI; onde discordam, o motivo é
de geometria) se repete num percurso novo, mais longo, com a câmera no teto e outro céu?
E o que a vista completa acrescenta: céu visível, sombra, altitude?

## 2. Dados

- Câmera GoPro MAX 2 no teto de uma picape; fotos 360° (7680×3840) a cada 2 s; 28/11/2026.
- Garmin Instinct Solar, 1 Hz. A altitude absoluta do relógio está deslocada (~400 m em relação
  ao GPS da câmera): o relógio serve ao perfil relativo; a altitude absoluta virá de modelo de
  terreno orbital.
- Trilha já calculada (`scripts/trilha.py`): 1.150 fotos posicionadas, 1.067 publicáveis,
  789 úteis (avanço ≥ 3 m), 273 trechos de 50 m. Há um vazio de 1,4 km (câmera pausada).
- Satélite, pelas mesmas fontes e janela da edição 1, para comparabilidade: Sentinel-2
  (NDVI, mediana de 01/12/2025 a 27/11/2026, Cloud Score+ ≥ 0,60), Landsat 8/9 (temperatura
  de superfície, mesma janela), altura de dossel Meta/WRI (cobertura = fração ≥ 3 m), parques
  e praças da IDE-BHGEO. Acréscimo: modelo de terreno para altitude.
- Entorno de 30 m por trecho; trechos de 50 m; limiar de discordância |D| ≥ 0,25. Iguais à edição 1.

## 3. Medidas da rua (definidas antes de ver resultados)

A foto é reprojetada em cinco vistas em perspectiva (frente, direita, trás, esquerda, cima);
cada vista é classificada pixel a pixel; as classes voltam para um mapa único da esfera.
Os pixels do próprio veículo são excluídos do denominador. Tudo é ponderado por ângulo sólido.

1. **Verde visível (principal).** Fração de vegetação na faixa de −30° a +60° de elevação,
   nos 360° de azimute. É a medida comparável ao *Green View Index*.
2. **Verde visível à frente.** A mesma fração restrita a ±78° de azimute e −14° a +70° de
   elevação, o recorte do para-brisa da edição 1, para comparar as duas edições.
3. **Fator de visão do céu.** Fração do hemisfério superior classificada como céu, com
   ponderação pelo cosseno do ângulo zenital.
4. **Edificação, via e demais classes.** Como em (1).
5. **Sombra no momento da foto (exploratória).** Posição do sol calculada por hora, local e
   rumo; classe do pixel nessa direção (céu, vegetação, edificação).

## 4. Hipóteses e o que as derruba

Correlações por postos (Spearman). Intervalos de 95% por reamostragem em blocos de 10 trechos
contíguos (500 m), porque trechos vizinhos se parecem. Sem valores-p.

- **H1, replicação.** Verde visível × NDVI: ρ positivo. *Replicada* se o intervalo contiver
  0,78 ou ficar inteiro acima de 0,60. *Não replicada* se o limite superior ficar abaixo de 0,60.
- **H2, geometria.** Nos trechos "satélite mais verde que a rua", a distância ao parque ou
  praça mais próxima é menor que nos concordantes. *Derrubada* se o intervalo da diferença de
  medianas incluir zero ou tiver o sinal contrário.
- **H3, temperatura.** Verde visível × temperatura de superfície: ρ negativo; fator de visão do
  céu × temperatura: ρ positivo. *Derrubada* cada uma se o intervalo incluir zero.
- **H4, altitude.** A temperatura de superfície cai com a altitude; a relação de H3 se mantém
  na correlação parcial que controla a altitude. *Derrubada* se o intervalo incluir zero.
- **H5, repetibilidade.** Nos trechos percorridos nos dois sentidos (pares a menos de 25 m), a
  correlação intraclasse do verde visível é ≥ 0,75. Abaixo disso, a medida é declarada
  dependente do sentido, e as comparações entre trechos perdem força.
- **H6, modelo.** O verde visível de dois modelos de segmentação diferentes tem ρ ≥ 0,90 entre
  si, e H1 dá o mesmo veredito com os dois. Caso contrário, o resultado é declarado sensível
  ao modelo.

A medida de sombra (5) e qualquer relação com velocidade ou hora são **exploratórias** e
serão apresentadas como tal.

## 5. Validação da segmentação

Amostra de 30 fotos úteis, sorteadas com semente fixa e estratificadas por terço do percurso;
40 pontos por foto, sorteados sobre a esfera com probabilidade proporcional ao ângulo sólido,
fora do veículo. O responsável técnico classifica cada ponto sem ver a resposta do modelo.
Relata-se acerto global e por classe (vegetação, céu, edificação, via), com intervalo de
Wilson. Se o acerto de vegetação ou de céu ficar abaixo de 85%, as medidas correspondentes
são publicadas com esse aviso em destaque.

## 6. Privacidade

Corte de 500 m em cada ponta e de tudo a menos de 300 m da partida. Rostos e placas borrados
por detecção, com revisão humana antes de publicar. Dados pessoais do relógio não são
publicados. Originais não são distribuídos.

## 7. O que este estudo não poderá afirmar

Uma passagem, um dia, um horário (15h32 a 16h15, sol entre nuvens). Descreve este percurso,
não a cidade. A câmera está a cerca de 2 m do chão, não na altura do olho de um pedestre.
A temperatura é a de superfície, de uma mediana anual, e não a do ar na hora da coleta.

## 8. Referências a conferir na fonte antes de publicar

Correlação intraclasse; limites de concordância; reamostragem em blocos; fator de visão do
céu por imagem hemisférica; intervalo de Wilson. Entram na nota com autor, ano e veículo
verificados.

## Alterações

(nenhuma até o momento)

- 28/11/2026, 17h20. Antes de qualquer resultado: (a) os pontos da validação são sorteados na
  região usada pelas medidas (elevação de −30° a +90°), e não na esfera inteira; (b) o modelo
  BiSeNetV2 da edição 1, testado em duas fotos, classifica céu com nuvens como vegetação ou
  via na vista de cima e **não será usado** como modelo principal. H6 passa a comparar dois
  modelos SegFormer-B5 (treinados em ADE20K e em Cityscapes). Nenhuma medida ou correlação
  desta coleta havia sido calculada quando esta alteração foi escrita.
- Conferência do alinhamento da câmera (`scripts/sol.py`): em 55 fotos com sol visível, a
  posição prevista do sol difere do ponto mais brilhante em −3,7° de azimute e +3,9° de
  elevação (medianas). O centro da foto aponta para a frente do veículo.
- 28/11/2026, 17h45. Tamanho da validação: os 1.200 pontos são o teto, não a exigência. A ordem
  de apresentação é embaralhada (semente fixa), então qualquer número inicial de pontos
  classificados é uma amostra aleatória do conjunto. Mínimo aceito: 400 pontos. O classificador
  não vê a resposta do modelo, de modo que parar antes não enviesa o resultado; só alarga o
  intervalo de confiança, que será relatado com o número de pontos efetivamente usado.
- 28/11/2026, 18h40. Segundo modelo (H6): o SegFormer-B5 Cityscapes leva cerca de 40 s por foto
  na máquina local, contra 5 a 9 s do ADE20K; as 789 fotos levariam mais de 9 horas. Ele passa a
  rodar só na foto de referência de cada trecho e nas 30 fotos da validação (lista em
  `rua/lista_modelo2.txt`), sem a segunda passada espelhada. H6 compara os dois modelos nas
  mesmas fotos. Decidido antes de qualquer resultado de H1 a H6.
- Validação: o responsável técnico classificou os 1.200 pontos.
