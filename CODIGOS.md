# Documentação dos Códigos

Este documento descreve tudo o que acontece nos códigos do projeto: o que cada notebook e cada módulo de `src/` faz, em que ordem, com quais parâmetros e o que grava em `outputs/`. O projeto responde à pergunta **"onde instalar pontos de retirada (micro-hubs) no Aglomerado da Serra, e quão robusta é a rede viária a falhas?"**, seguindo `GUIA_IMPLEMENTACAO.md`.

---

## 1. Visão geral

### 1.1 Fluxo de execução

```
data/ (IBGE faces, CNEFE, polígonos de favelas, curvas de nível)
   │
   ├─ exploracao_dados, qualidade_dados ──► exploração e qualidade das bases
   │                                        ──► outputs/resultados.json (bases, qualidade_serra)
   │
   └─ integracao_bases ──► dataset/serra_integrado.gpkg + dataset/mde_serra_5m.tif (as 4 bases unidas)
          │
          └─ area_e_grafo_serra ──► grafo do OSM + IBGE + declividade ──► outputs/grafo_serra_<data>.graphml
                             e diagnóstico da rede de faces do IBGE na Serra (diagnostico_faces)
                                 │
                                 ├─ modelos_de_rede ──► caracterização e modelos nulos (H1a, H1b, H2)
                                 ├─ robustez_rede ────► robustez e elementos críticos (H3, QP2)
                                 └─ localizacao_hubs ─► localização dos pontos de retirada (H4a, H4b)
```

O `exploracao_dados` e os Módulos 1 a 8 do `qualidade_dados` leem só os dados brutos; o Módulo 9 do `qualidade_dados` lê a camada `vilas` do dataset, gerado pelo `integracao_bases`, que deve rodar antes. O `area_e_grafo_serra` lê só o dataset (nada de `data/`). `modelos_de_rede`, `robustez_rede` e `localizacao_hubs` são independentes entre si, mas leem o grafo salvo pelo `area_e_grafo_serra`, que deve rodar primeiro. Todo número citado no artigo é gravado em `outputs/resultados.json` ou em `outputs/tabelas/*.csv`; nada é copiado à mão.

### 1.2 Como executar

Todos os notebooks são executados a partir de `notebooks/`:

```bash
cd notebooks
jupyter nbconvert --to notebook --execute --inplace area_e_grafo_serra.ipynb
jupyter nbconvert --to notebook --execute --inplace qualidade_dados.ipynb
jupyter nbconvert --to notebook --execute --inplace modelos_de_rede.ipynb
jupyter nbconvert --to notebook --execute --inplace robustez_rede.ipynb
jupyter nbconvert --to notebook --execute --inplace localizacao_hubs.ipynb
```

Tempos aproximados (máquina de 12 núcleos): `area_e_grafo_serra` 1–2 min com o grafo salvo, `qualidade_dados` cerca de 25 s, `modelos_de_rede` cerca de 6 min, `robustez_rede` cerca de 2,5 min, `localizacao_hubs` cerca de 15–20 min. O download do OSM só ocorre na primeira execução do `area_e_grafo_serra`; o Overpass pode responder 502 quando está lotado (repetir com espera crescente).

### 1.3 Convenções

- Células de código **sem comentários** (`#`); as explicações ficam nas células de markdown, em português.
- Peso principal das arestas: `length` (metros). O `tempo` (Tobler) só entra nas sensibilidades.
- Aresta sem face do IBGE vinculada fica com `NaN` (ausente ≠ zero). Só vira 0 ao somar a demanda nos nós.
- Vocabulário: "remoção por grau / por intermediação / por demanda"; nunca "ataque" nem "cascata".

---

## 2. Arquivos de apoio

### 2.1 `config.py`

Concentra todos os parâmetros (nenhum número mágico nos notebooks):

| Grupo | Parâmetros principais |
|---|---|
| Área | `CD_FCU_SERRA` (9 polígonos do IBGE), `BUFFER_ENTORNO_M = 500`, `BUFFER_CANDIDATOS_M = 100`, `DIST_MAX_PARTE_M = 500`, `NETWORK_TYPE = "walk"` |
| Integração IBGE | `DIST_MAX_M = 20`, `ANG_MAX = 30`, `PADRAO_VAGO` (regex de comércio vago/fechado) |
| Classificação | `HIGHWAY_VEICULAR` (classes `highway` que contam como via veicular) |
| Declividade | `GRADE_CLIP = 0,5`, `MDE_RESOLUCAO_M = 5`, `MDE_SUAVIZACAO_CELULAS = 3`, `CRS_METRICO_MDE = 31983` |
| Modelos nulos | `N_REPLICAS_MODELOS = 20`, `WS_K = 4`, `WS_P = 0,1`, `SIGMA_OMEGA_NRAND = 10`, `SIGMA_OMEGA_NITER = 5` |
| Robustez | `N_REPLICAS_ROBUSTEZ = 30`, `LIMIAR_FC = 0,05`, `LIMIAR_EFIC = 0,5`, `K_BETWEENNESS_APROX = 300`, `N_FONTES_EFIC_CURVA = 40`, `N_FONTES_EFIC_TOP = 200`, `TOP_CRITICOS = 15`, `N_PASSOS_CURVA = 150` |
| Localização | `P_GRID = 1..10`, `P_MILP_VALIDACAO = [1,2,3,5]`, `D_COBERTURA_M = [300,400,500]`, `COBERTURA_ALVO = 0,90`, `FRAC_REMOCAO_CEN = 0,10`, `PENALIDADE_M = 2000`, `MILP_TIME_LIMIT_S = 600` |
| Estatística | `Z_CRITICO = 1,96`, `ALFA = 0,05` |

Também define os caminhos (`RAIZ`, `DATA`, `OUT`), carrega `config/seeds.json` em `SEEDS` e expõe `seeds(ini, n)`.

### 2.2 `config/seeds.json` e o plano de sementes

200 inteiros obtidos no random.org (data registrada no arquivo). Cada experimento usa uma faixa fixa de índices, para que nenhuma semente seja reutilizada:

| Índices | Uso |
|---|---|
| 0–19 | Réplicas ER / WS / BA / configuração / geométrico (notebook modelos_de_rede) |
| 20–27 | Sensibilidade WS (p) e BA (m) |
| 28–37 | Referências de σ e ω |
| 38–67 | Falhas aleatórias de nós (30) |
| 68–97 | Falhas aleatórias de arestas (30) |
| 98 | Fontes da eficiência e amostragem da intermediação |
| 99–128 | Cenários de **otimização** da p-mediana robusta |
| 129–158 | Cenários de **avaliação** (nunca usados na otimização) |
| 159–188 | Baseline aleatório da localização |
| 189 | k-means do baseline geométrico |
| 190 | Reinícios aleatórios da heurística da p-mediana |

### 2.3 `src/redes.py`

Funções compartilhadas:

| Função | O que faz |
|---|---|
| `gravar(secao, valores)` | Mescla `valores` na chave `secao` de `outputs/resultados.json` (converte tipos do NumPy). |
| `carregar_resultados()` | Lê o `resultados.json`. |
| `grafo_simples(G_multi)` | Remove laços e, entre arestas paralelas, mantém a de menor `length`. |
| `modo_aresta(hw)`, `classes_highway(h)` | Classifica a aresta em `veicular` (todas as classes `highway` em `HIGHWAY_VEICULAR`) ou `pedestre`; trata `highway` como lista ou texto. |
| `direcao`, `integrar_ibge(G, faces)` | Vincula cada face do IBGE à aresta mais próxima (ver 4.4). |
| `v_tobler_kmh(s)` | Velocidade de Tobler: `6·exp(−3,5·|s+0,05|)` km/h. |
| `salvar_grafo`, `carregar_grafo`, `ultimo_grafo` | Gravam/leem o `.graphml` final (geometria em WKT, listas como texto) e localizam o arquivo com data mais recente. |
| `carregar_nucleo()` | Lê `outputs/nucleo_serra.geojson` (polígonos já filtrados). |
| `grafo_faces(extremidades, comprimentos)`, `resumo_rede(G)` | Grafo simples construído só com as faces do IBGE (uma aresta por face) e resumo de uma rede (nós, arestas, extensão, componentes, maior componente, grau médio, agrupamento); usados no Módulo 6 do `area_e_grafo_serra`. |
| `gini(x)` | Coeficiente de Gini. |
| `componente_gigante(G)` | Maior componente conexo. |
| `posicoes_metricas(G, crs)` | Posições dos nós em metros (UTM). |
| `ordem_grau_adaptativa(G, candidatos)` | Ordem de remoção por grau, recalculada a cada remoção. |
| `ordem_betweenness_adaptativa(...)` | Ordem por intermediação, recalculada a cada bloco, com amostragem de `k` origens. |
| `curva_S`, `fc_empirico`, `trap` | Curva de percolação, limiar de fragmentação e regra do trapézio. |
| `nomes_arestas_no`, `nome_via` | Nomes de logradouros de um nó/aresta. |

### 2.4 `src/mde.py`

Cria o raster de elevação a partir das **curvas de nível** da Prefeitura de BH (só havia vetor): amostra pontos a cada 5 m ao longo das curvas, interpola linearmente numa grade de 5 m, suaviza com filtro gaussiano de 3 células e reprojeta o raster de EPSG:31983 para EPSG:4326 (`raster_de_curvas`). O resultado é `data/mde/mde_serra_5m.tif`.

---

## 2b. `integracao_bases` e `src/integracao.py`

Notebook que une as quatro bases brutas (Faces de Logradouros, CNEFE, FCU e curvas de nível) em `dataset/serra_integrado.gpkg` (camadas `faces`, `vilas`, `area_estudo`, `parametros_osm` e `metadados`), `dataset/mde_serra_5m.tif` e a ficha `dataset/README.md`. Uma seção por base; as funções de `src/integracao.py` recebem caminhos e parâmetros.

| Função | O que faz |
|---|---|
| `ler_vilas`, `areas_de_estudo` | Filtra e divide os polígonos FCU, descarta partes distantes e cria núcleo, candidatos e rede |
| `ler_faces`, `contar_cnefe` | Faces com `chave_face` e contagens de comércios e endereços do CNEFE por face |
| `gerar_mde` | Gera o raster a partir das curvas (só se `data/mde/mde_serra_5m.tif` não existe) |
| `integrar` | Monta a camada `faces` (vila, núcleo, altitudes, declividade) e as taxas de vinculação |
| `parametros_osm`, `baixar_osm` | Tabela de argumentos do `ox.graph_from_polygon` e o download feito só com ela |
| `gravar_dataset`, `ler_dataset` | Escrita do GeoPackage e leitura com validação que lista todos os problemas de uma vez |
| `escrever_ficha` | Gera `dataset/README.md` com números tirados do próprio dataset |

`config.DATASET` e `config.DATASET_MDE` apontam para os arquivos (ou para `DATASET_GPKG` e `DATASET_MDE`). `dataset/exemplo_minimo.gpkg` (10 faces, 1 vila) mostra o formato.

## 3. Notebooks de exploração e qualidade das bases (AT2)

### 3.1 `exploracao_dados`
Exploração inicial das faces de logradouros de BH (formato, colunas, tipos) e dos endereços do CNEFE (distribuição por espécie, limites geográficos, níveis de precisão da geocodificação). Não altera dados.

### 3.2 `qualidade_dados`
Verifica a qualidade das duas bases: nulos e duplicados nas faces, chave `CD_SETOR+CD_QUADRA+CD_FACE`, geometrias válidas, CRS, caixa de coordenadas de BH, consistência de `TOT_RES` × `TOT_GERAL`; no CNEFE, `COD_UNICO_ENDERECO` duplicado, domínio de `COD_ESPECIE`, preenchimento de `DSC_ESTABELECIMENTO` e percentual de endereços com face correspondente (97,63%).

**Módulo 8:** exporta para `resultados.json["bases"]` os números dessas verificações (faces, CNEFE, comércios identificados, vagos/fechados, com face e descartados). Nenhuma lógica de tratamento foi alterada.

**Módulo 9 — Qualidade na área da Serra:** repete as verificações só para a área da rede (polígonos da camada `vilas` do dataset expandidos em `BUFFER_ENTORNO_M`) e, separadamente, para o núcleo. Uma face pertence à área se o ponto médio está nela, e um endereço do CNEFE, se a coordenada está nela. Conta faces (total, sem `CD_QUADRA` ou `CD_FACE`, geometrias inválidas e duplicadas, `TOT_RES > TOT_GERAL`), registros do CNEFE e o percentual vinculado a uma face pela `CHAVE_FACE`, e comércios (identificados, vagos ou fechados e ativos) → `resultados.json["qualidade_serra"]`. Exige o `integracao_bases` executado antes.

Os notebooks antigos `03-construcao_rede` (rede de faces e comparação IBGE × OSM em Belo Horizonte inteira) e `04-analise_rede` (análise e parecer da rede de faces) foram removidos: o artigo usa só a Serra, e o diagnóstico das faces está no Módulo 6 do `area_e_grafo_serra`.

---

## 4. `area_e_grafo_serra` (Etapas A a D)

Produz o grafo usado por `modelos_de_rede`, `robustez_rede` e `localizacao_hubs`.

### 4.1 Módulo 0 — Ambiente
Grava `outputs/ambiente.txt` (versões de Python, SO e bibliotecas) e registra a data/fonte das sementes em `resultados.json["seeds"]`.

### 4.2 Módulo 1 — Área de estudo (Etapa A)
1. Lê o dataset (`ler_dataset`): a camada `vilas` já traz os 9 polígonos de `CD_FCU_SERRA` filtrados pelo `integracao_bases` (Santana do Cafezal, Vila Novo São Lucas, Pomar do Cafezal, N. S. de Fátima, Rua Teodomiro Cruz, N. S. da Conceição, Fazendinha, Marçola, N. S. da Aparecida).
2. As partes *secundárias* a mais de 500 m dos corpos principais já foram descartadas na integração; só uma foi (registrada em `metadados`) (0,043 km² de N. S. de Fátima, a ~3,5 km das demais). O corpo principal de cada polígono é sempre mantido. As vilas são copiadas para `outputs/nucleo_serra.geojson`, usado nas figuras.
3. Lê da camada `area_estudo` o **núcleo** (1,754 km²), a **faixa de candidatos** de 100 m e o **entorno** de 500 m (rede de 6,334 km²), calculados em UTM (EPSG:32723).
4. **Download:** se existir `grafo_serra_bruto_<data>.graphml`, lê esse arquivo; senão baixa com `baixar_osm(ds)` (argumentos da tabela `parametros_osm`) e salva. Assim, execuções seguintes dão exatamente os mesmos números.

### 4.3 Módulo 2 — Tratamento do grafo (Etapa B)
- Converte para não direcionado e simples (remove 2 laços e 2 paralelas), garante um único componente (fração registrada).
- Marca cada nó: `nucleo` (dentro do polígono) e `candidato_area` (dentro do núcleo + 100 m).
- Classifica cada aresta em `veicular` ou `pedestre` e cada nó em `veicular` se tiver ao menos uma aresta veicular (só esses podem receber ponto de retirada).
- Resultado: 964 nós (520 no núcleo), 1.347 arestas (657 com as duas extremidades no núcleo); 4,3% das arestas do núcleo são pedestres (8,2% da extensão).

### 4.4 Módulo 3 — Integração com o IBGE (Etapa C)
1. Lê a camada `faces` do dataset (já com `CHAVE_FACE` e os comércios **ativos** do CNEFE contados por face) e renomeia as colunas para o que `integrar_ibge` espera.
3. `integrar_ibge`: para cada face, toma o ponto médio e procura arestas em até 20 m; prefere arestas **paralelas** (diferença de direção ≤ 30°) e, entre elas, a mais próxima. Soma por aresta `tot_res`, `tot_geral` e `n_comercios`; aresta sem face fica `NaN`.
4. Estatísticas separadas para o **núcleo** e para a **área total**: faces vinculadas (78,3% no núcleo), paralelas (84,0%), arestas com dado, extensão coberta, endereços/domicílios/comércios vinculados e o percentil 75 da distância das faces não vinculadas (39,0 m no núcleo).
5. **Demanda por nó:** metade do `tot_geral` de cada aresta vai para cada extremidade (`NaN` conta 0). Núcleo: 11.091 endereços de demanda. Verificação: a soma nos nós é igual à soma nas arestas.

Essas demandas são atributos funcionais; nunca são peso de caminho nem alteram a topologia.

### 4.5 Módulo 4 — Declividade (Etapa D)
1. Lê o raster `dataset/mde_serra_5m.tif` (gerado pelo `integracao_bases` com `src/mde.py`); amostra a elevação em cada nó (836–1182 m) e verifica que não há `NaN` nem valores de preenchimento.
2. Calcula a inclinação `grade = (z_v − z_u)/length` direto no código (o `add_edge_grades` do OSMnx exige multigrafo, e o grafo aqui é simples).
3. Calcula o **tempo de caminhada** pela velocidade de Tobler com a inclinação limitada a ±0,5, tirando a **média de subida e descida** (em grafo não direcionado o sinal depende da ordem de armazenamento). Só 0,74% das arestas foram limitadas.
4. Grava mediana e percentil 90 da inclinação absoluta no núcleo (0,146 e 0,382) contra a mediana no entorno (0,067), e a razão tempo real/tempo em plano (1,365).
5. **Dicionário de dados:** `tabelas/dicionario_faixas.csv` (estatísticas de `length`, `grade`, `tempo`, `tot_*`, `elevation`, grau e demanda) e `tabelas/highway_classes.csv`.

### 4.6 Módulo 5 — Saídas
Salva `outputs/grafo_serra_<data>.graphml` e gera `fig_modelo_serra.png` (polígonos do IBGE, entorno, arestas veiculares × pedestres, espessura proporcional aos endereços) e `fig_declividade.png`.

### 4.7 Módulo 6 — Diagnóstico das faces do IBGE na Serra
Justifica o uso do OSM como estrutura da rede. Usa as faces já lidas no Módulo 3 cujo ponto médio está no fecho convexo dos nós do grafo (mesmo critério de `integrar_ibge`; 2.894 faces) e compara três redes: **faces** (uma aresta por face, extremidades coincidentes formam o mesmo nó), **faces fundidas a 20 m** (`DIST_MAX_M`) e **OSM + IBGE** (o grafo final). Grava em `resultados.json["diagnostico_faces"]` nós, arestas, extensão, componentes, maior componente, grau médio e agrupamento médio de cada uma, e salva `fig_componente_serra.png`, que destaca o maior componente conexo de cada rede.

**Resultados:** as faces têm 701 componentes e o maior reúne 17 nós (0,5%); a fusão a 20 m conecta 93,3% dos nós, mas distorce a topologia (grau médio 3,50, agrupamento 0,197 contra 0,044 e 155 km contra 100 km de extensão); o grafo OSM + IBGE é conexo.

---

## 5. `modelos_de_rede` (Etapa E — AT3)

Caracteriza o núcleo e o compara com modelos nulos. Trabalha no **subgrafo induzido pelo núcleo**, mantendo o maior componente: 498 nós e 642 arestas (95,8% dos 520 nós do núcleo).

| Módulo | O que faz |
|---|---|
| 1 — Subgrafo | Lê o grafo salvo e extrai o núcleo. |
| 2 — Métricas | Grau (médio, mínimo, máximo, desvio), ⟨k²⟩, densidade, agrupamento, transitividade, distância média e diâmetro (não ponderados), intermediação ponderada por `length`. Grava `tabelas/metricas_nucleo.csv`. |
| 3 — Modelos nulos | ER (`gnm`), WS (k = 4, p = 0,1, podado até L arestas), BA duplo (m₁ = 2, m₂ = 1, q ajustado a ⟨k⟩), **configuração** (10·L trocas de arestas, preserva graus) e **geométrico** nas posições reais em metros (probabilidade `exp(−r/λ)` até 3λ; λ calibrado por bisseção para L arestas, 34,5 m). 20 réplicas cada, com `seeds(0, 20)`. |
| 4 — Comparação | Média, desvio e escore z por modelo e métrica → `tabelas/comparacao_modelos.csv`. Se o desvio é nulo, z = `NaN`. |
| 5 — H1a | σ e ω com referências que **preservam a sequência de graus** (`random_reference`, `lattice_reference`). Confirmada se σ > 1 e \|ω\| ≤ 0,5. |
| 6 — H1b | Confirmada se z(k_max) e z(⟨k²⟩) frente ao BA forem ambos < −1,96. |
| 7 — H2 | Gini da intermediação **não ponderada** na rede real, configuração e geométrico; confirmada se os dois z forem > 1,96. |
| 8 — Grau e dispersão | `fig_grau_modelos.png` (P(k)) e `P(k)` do núcleo em `resultados.json["nucleo"]["pk"]`, e `fig_dispersao_modelos.png` (boxplots das réplicas vs. rede real). |
| 9 — Intermediação | Calculada no grafo completo (núcleo + entorno), exibida só para o núcleo (`fig_betweenness.png`), com os nomes das vias de maior intermediação. |
| 10 — Sensibilidade | WS em função de p e BA em função de m, 8 réplicas (`fig_sensibilidade_modelos.png`). Grava em `resultados.json["ws_sensibilidade"]` a faixa de `p` que contém a distância média real (0,01 a 0,05) e a razão `C(p)/C(0)` nos extremos (0,966 e 0,862), além dos `p` dentro de 1 desvio (só 0,01). |
| 11 — Robustez dos modelos | Falha aleatória de nós e remoção por grau em ER, WS, BA e no núcleo isolado; `fc` e `R` → `tabelas/fc_modelos.csv`. |
| 12 — Discussão | Interpretação territorial de cada métrica e conclusão das hipóteses. |

**Resultados:** H1a **refutada** (σ = 8,12, ω = −3,97, regime de reticulado); H1b **confirmada** (z = −3,41 e −4,82); H2 **refutada** (Gini real 0,709; z = +32,4 frente à configuração, mas −4,6 frente ao geométrico, que ficou muito fragmentado, com 34,9% dos nós no maior componente).

---

## 6. `robustez_rede` (Etapa F — AT4)

Mede a robustez do núcleo a remoções, com a perturbação **só no núcleo** e o entorno intacto (nenhum nó ou aresta do entorno é removido).

### 6.1 Métricas
- `S(f)`: fração dos nós do núcleo no componente gigante do grafo completo.
- `A(f)`: fração dos endereços do núcleo nesse componente.
- `E(f)`: eficiência global ponderada por `length`, de 40 origens fixas do núcleo, normalizada pelo tamanho **original** do núcleo e por `E(0)`.
- `fc`: primeira fração removida com `S < 5%`; `R = ∫S df`; `A(0,05)` e `A(0,10)`; `f_E`: primeira fração com `E/E(0) < 0,5`.

### 6.2 Cenários
| Cenário | Ordem | Recalcula? |
|---|---|---|
| Falha aleatória de nós | permutação dos nós do núcleo (30 réplicas, sementes 38–67) | — |
| Falha aleatória de arestas | permutação das arestas que tocam o núcleo (30 réplicas, sementes 68–97) | — |
| Remoção por grau | maior grau entre os nós do núcleo restantes | a cada remoção |
| Remoção por intermediação | maior intermediação (amostra de 300 origens, semente 98) entre nós do núcleo | a cada bloco de `passo` nós |
| Remoção por demanda | `a_N` decrescente | não |

O passo é `max(1, |V_N| // 150)`. As réplicas aleatórias rodam em paralelo (`joblib`), cada uma com a sua semente, então o resultado não depende do número de processos. As curvas completas vão para `tabelas/curvas_robustez.csv` e o resumo (média, desvio, mínimo, percentil 2,5) para `tabelas/resumo_robustez.csv`.

### 6.3 H3 e teoria
H3 é confirmada se, na remoção por intermediação, `fc` e `R` ficam abaixo do percentil 2,5 das réplicas aleatórias e a eficiência cai abaixo de 50% antes do colapso estrutural (também na média das falhas aleatórias).

### 6.4 Elementos críticos (QP2)
- Intermediação calculada no grafo completo; ranking só com nós do núcleo; 15 nós mais críticos, com queda de eficiência (200 origens) e endereços sem acesso → `tabelas/criticos_nos.csv`.
- Pontes e pontos de articulação do grafo completo filtrados para os que tocam o núcleo; para cada ponte, nós, endereços e comércios do núcleo isolados → `tabelas/criticos_pontes.csv`.
- `fig_criticos.png` mostra o núcleo, os 15 cruzamentos e as 10 pontes mais críticas.

### 6.5 Sensibilidade à declividade
Repete a remoção por intermediação e o ranking dos 15 nós com `tempo` como peso (índice de Jaccard entre os dois rankings).

### 6.6 Figuras
`fig_percolacao_S.png`, `fig_percolacao_A.png`, `fig_eficiencia.png` (cenários aleatórios com faixa de ±1 desvio e linhas de limiar), `fig_criticos.png`.

**Resultados:** H3 **confirmada**. `fc` = 0,657 ± 0,058 (nós aleatórios), 0,704 (arestas aleatórias), 0,323 (grau), **0,144 (intermediação)** e 0,623 (demanda). Há 110 pontes que tocam o núcleo (14,8%), das quais 81 isolam ao menos um endereço; a maior (Rua Teodomiro Cruz) isola 128. Jaccard = 0,5 ao trocar o peso por tempo.

---

## 7. `localizacao_hubs` (Etapa G — AT4)

Escolhe onde instalar `p` pontos de retirada.

### 7.1 Conjuntos e distâncias
- `I`: nós do núcleo com demanda > 0 (490, peso `a_i`); `J`: candidatos veiculares no núcleo + 100 m (626).
- `D[i,j]`: distância de caminhada (metros, por `length`) do cruzamento `i` ao candidato `j`, por Dijkstra no grafo completo. Demanda sem caminho recebe a penalidade de 2.000 m; em cenários de falha, a demanda removida zera a linha e sai do denominador da distância média.

### 7.2 Funções de custo
`custo_pmed` (soma ponderada), `dbar` (distância média ponderada), `cobertura` (fração da demanda a até `d` m), `pior_dist` e `gini_dist` (Gini das distâncias ponderado pela demanda).

### 7.3 p-mediana
- **Heurística:** gulosa + busca local de Teitz–Bart + 10 reinícios aleatórios (semente 190).
- **Exata (MILP):** `scipy.optimize.milp` (HiGHS), 307.366 variáveis, limite de 600 s, para `p` ∈ {1, 2, 3, 5}. Todos fecharam como ótimo (23–38 s) e a heurística coincidiu com o ótimo (diferença 0,0%). Nos `p` validados reporta-se a solução exata → `tabelas/validacao_milp.csv`, `tabelas/pmediana_nominal.csv`.

### 7.3b Máxima cobertura (MCLP, exata)
Para cada `p` e distância de 300/400/500 m → `tabelas/mclp.csv`. **p recomendado:** o menor com cobertura ≥ 90% a 400 m (senão, o primeiro com ganho marginal < 2 pontos) = **8** (cobertura 90,1%).

### 7.4 H4a — baselines
Para cada `p`, compara a p-mediana com: **geométrico** (k-means ponderado pela demanda, semente 189, candidato mais próximo de cada centro), **centralidade** (candidatos de maior intermediação) e **aleatório** (30 sorteios, sementes 159–188; média, desvio, percentil 2,5). Confirmada se a p-mediana vence os três em todo `p` → `tabelas/h4a_baselines.csv`, `fig_h4a.png`, `fig_cobertura_p.png`.

### 7.5 H4b — solução robusta
- **Cenário de falha:** remove 10% dos cruzamentos do núcleo ao acaso e recalcula `D`.
- **Otimização:** a solução robusta minimiza a média de `dbar` em 30 cenários (sementes 99–128), por guloso + Teitz–Bart.
- **Avaliação:** nominal e robusta são avaliadas em 30 cenários **diferentes** (sementes 129–158). Teste de Wilcoxon unilateral pareado (`dbar` robusta < nominal). Também se avaliam remoções dirigidas por intermediação de 5% e 10% (cenário único, descritivo) → `resultados.json["h4b"]` e `fig_h4b.png`. A solução robusta é calculada e avaliada só para o `p` recomendado.

### 7.6 Sensibilidade e equidade
- **Declividade:** recalcula a p-mediana com `tempo` como distância (penalidade de 1.440 s, equivalente a 2.000 m a 5 km/h) e compara locais coincidentes e distância média entre soluções.
- **Equidade × eficiência:** p-mediana vs. MCLP a 400 m em distância média, pior distância, Gini das distâncias e cobertura para o `p` recomendado → `tabelas/equidade_eficiencia.csv`.
- **Maior distância:** o cruzamento do núcleo mais distante do ponto de retirada mais próximo no `p` recomendado (osmid, distância e vias) → `resultados.json["loc"]["p_maior_dist"]`.
- **Mapa:** `fig_hubs_p_rec.png`, com cada cruzamento colorido pelo ponto mais próximo.

**Resultados:** H4a **confirmada** (com p = 8: 256,8 m contra 289,7 m do k-means, 714,2 m da centralidade e 442,2 m do sorteio). H4b **refutada** em p = 8 (377,3 m robusta contra 382,1 m nominal; Wilcoxon p = 0,292); na remoção dirigida, a robusta ficou 18% (5%) e 30% (10%) abaixo da nominal, sem teste estatístico. Com tempo de caminhada, só 1 dos 8 locais coincide.

---

## 8. Arquivos gerados em `outputs/`

| Arquivo | Origem |
|---|---|
| `resultados.json` | todos os notebooks (chaves `bases`, `qualidade_serra`, `diagnostico_faces`, `ws_sensibilidade`, `area`, `grafo`, `integracao`, `declividade`, `nucleo`, `nulos`, `h1a`, `h1b`, `h2`, `h3`, `qp2`, `sens_tempo`, `loc`, `h4a`, `h4b`, `seeds`, `osm_data_download`) |
| `ambiente.txt` | `area_e_grafo_serra` |
| `grafo_serra_bruto_<data>.graphml` | `area_e_grafo_serra` (OSM como baixado) |
| `grafo_serra_<data>.graphml` | `area_e_grafo_serra` (grafo final com todos os atributos) |
| `nucleo_serra.geojson` | `area_e_grafo_serra` (cópia da camada `vilas` do dataset) |
| `tabelas/*.csv` (14) | `area_e_grafo_serra`, `modelos_de_rede`, `robustez_rede`, `localizacao_hubs` |
| `figuras/*.png` (15, 300 dpi) | `area_e_grafo_serra` (inclui `fig_componente_serra.png`), `modelos_de_rede`, `robustez_rede`, `localizacao_hubs` |

---

## 9. Decisões e desvios em relação ao guia

- **Polígonos:** os 9 foram escolhidos com o grupo; a parte isolada de N. S. de Fátima foi descartada.
- **MDE:** o insumo era vetor (curvas de nível), então foi interpolado para raster.
- **Inclinação das arestas:** calculada no código, não pelo OSMnx.
- **Verificação da demanda:** a soma da demanda dos nós do núcleo (11.091) difere dos endereços vinculados às faces do núcleo (11.678) por causa da divisão de metade da demanda nas arestas que cruzam a borda; não é um erro de integração.
- **Robustez dos modelos (05):** usa as 20 réplicas dos modelos, não 30, porque o plano de sementes reserva 20 índices a esse bloco.

Pendências do guia que ficam com o grupo: link do repositório e licença (Seção 14, item 6) e a decisão sobre os itens marcados como CONFIRMAR na Seção 13.
