# Acessibilidade Logística e Localização de Pontos de Retirada em Favelas por Meio de Redes Viárias

Projeto da disciplina **XMCO09 — Ciência de Redes**, desenvolvido segundo a metodologia CRISP-NET.

## Objetivo

Analisar como a estrutura da rede viária do **Aglomerado da Serra** (Belo Horizonte, MG) afeta a acessibilidade logística dos moradores, e onde instalar pontos de retirada de encomendas de modo que o acesso seja curto, mesmo quando a rede sofre interdições.

O estudo responde a quatro questões de pesquisa (QP1 a QP4) e testa as hipóteses H1a, H1b, H2, H3, H4a e H4b:

- **Estrutura da rede** (H1a, H1b, H2): comparação do núcleo com cinco modelos de referência (Erdős-Rényi, Watts-Strogatz, Barabási-Albert, configuração e grafo geométrico aleatório).
- **Robustez e elementos críticos** (H3): cinco cenários de remoção, cruzamentos e pontes críticos.
- **Localização dos pontos de retirada** (H4a, H4b): p-mediana e máxima cobertura, com comparação a localizações de referência e a cenários de interrupção.

## Área de estudo e rede

- **Núcleo:** união de nove polígonos de favelas do IBGE (2022) que formam o Aglomerado da Serra, com 1,754 km².
- **Rede:** malha de pedestres do OpenStreetMap (`walk`) sobre o núcleo acrescido de uma faixa de 500 m, com 964 cruzamentos e 1.347 trechos.
- **Dados do IBGE:** as faces de logradouros e o CNEFE são integrados às arestas do OSM e representam a **demanda** (domicílios, endereços e comércios), nunca o custo do caminho. A rede de faces do IBGE, sozinha, é fragmentada, o que justifica o uso do OSM como estrutura (Módulo 6 do `area_e_grafo_serra`).
- **Declividade:** obtida de um modelo de elevação interpolado a partir das curvas de nível da Prefeitura de Belo Horizonte e usada no tempo de caminhada de Tobler, em análises de sensibilidade.

## Dados

A pasta `data/` **não é versionada** (cerca de 950 MB). Para executar os notebooks, baixe os arquivos abaixo e coloque-os nos caminhos indicados:

| Arquivo esperado | O que é | Fonte |
|---|---|---|
| `data/MG/3106200_faces_de_logradouros_2022.json` | Faces de logradouros de Belo Horizonte (município `3106200`) | [IBGE — Base de Faces de Logradouros](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/28971-base-de-faces-de-logradouros-do-brasil.html) |
| `data/3106200_BELO_HORIZONTE.csv` | CNEFE de Belo Horizonte (separador `;`) | [IBGE — CNEFE](https://www.ibge.gov.br/estatisticas/sociais/populacao/38734-cadastro-nacional-de-enderecos-para-fins-estatisticos.html) |
| `data/ibge_fcu/qg_2022_670_fcu_agreg.shp` (e arquivos `.dbf`, `.shx`, `.prj`, `.cpg`) | Favelas e Comunidades Urbanas, agregados de 2022 | IBGE |
| `data/mde/curva_nivel_mestra_ano-2015.shp` (e arquivos associados) | Curvas de nível mestras de 2015 | Prefeitura de Belo Horizonte |

O raster `data/mde/mde_serra_5m.tif` não precisa ser baixado: o notebook `integracao_bases` o gera a partir das curvas de nível quando ele não existe. Dos arquivos de faces do IBGE, apenas o de Belo Horizonte é usado.

## Notebooks

Todos ficam em `notebooks/` e devem ser executados a partir dessa pasta.

| Notebook | O que faz |
|---|---|
| `exploracao_dados` | Exploração das bases do IBGE |
| `integracao_bases` | Une as quatro bases brutas no dataset `dataset/serra_integrado.gpkg` (e gera o MDE) |
| `qualidade_dados` | Verificações de qualidade das bases, em Belo Horizonte e na área da Serra |
| `area_e_grafo_serra` | Lê só o dataset, baixa o OSM, constrói e salva o grafo (OSM + IBGE + declividade) e diagnostica a rede de faces do IBGE na Serra |
| `modelos_de_rede` | Caracterização do núcleo e comparação com os modelos de referência (H1a, H1b, H2) |
| `robustez_rede` | Percolação, elementos críticos e sensibilidade à declividade (H3) |
| `localizacao_hubs` | Pontos de retirada: p-mediana, máxima cobertura e versão robusta (H4a, H4b) |

Ordem: `exploracao_dados`, `integracao_bases`, `qualidade_dados` (o Módulo 9 lê as vilas do dataset) e `area_e_grafo_serra`; depois `modelos_de_rede`, `robustez_rede` e `localizacao_hubs`, que são independentes entre si.

## Como executar

Python 3.8, com versões fixadas por compatibilidade:

```bash
python -m pip install pandas numpy matplotlib networkx shapely osmnx jupyter "scipy>=1.9,<1.11" "scikit-learn<1.4" "rasterio<1.4"
python -m pip install "geopandas==0.13.2"
python -m pip install "fiona==1.9.6"
```

```bash
cd notebooks
jupyter nbconvert --to notebook --execute --inplace integracao_bases.ipynb
jupyter nbconvert --to notebook --execute --inplace area_e_grafo_serra.ipynb
jupyter nbconvert --to notebook --execute --inplace qualidade_dados.ipynb
jupyter nbconvert --to notebook --execute --inplace modelos_de_rede.ipynb
jupyter nbconvert --to notebook --execute --inplace robustez_rede.ipynb
jupyter nbconvert --to notebook --execute --inplace localizacao_hubs.ipynb
```

### Dataset integrado, sem baixar os dados brutos

A pasta [`dataset/`](dataset/README.md) (versionada, poucos MB) traz as quatro bases já unidas em `serra_integrado.gpkg`, com dicionário de dados e taxas de vinculação, mais o MDE e um `exemplo_minimo.gpkg`. Quem só quer reproduzir a construção do grafo e as análises **não precisa baixar os cerca de 950 MB de `data/`**: basta rodar `area_e_grafo_serra` e os demais. Para testar com outros dados, monte um dataset com o mesmo formato e aponte `DATASET_GPKG=meu.gpkg DATASET_MDE=meu_mde.tif`; `ler_dataset` lista todos os problemas de uma vez.

O download do OSM só ocorre na primeira execução do `area_e_grafo_serra`; nas seguintes, o arquivo salvo em `outputs/` é lido. Se o Overpass responder 502, basta tentar novamente.

## Estrutura do repositório

```text
redes/
├── config.py              parâmetros compartilhados
├── config/seeds.json      sementes (random.org) e faixas de índices por experimento
├── src/                   funções compartilhadas (redes.py, mde.py, integracao.py)
├── notebooks/             exploracao_dados, integracao_bases, qualidade_dados, area_e_grafo_serra e análises
├── dataset/               dataset integrado (GeoPackage + MDE + ficha) e exemplo_minimo.gpkg
├── data/                  dados brutos
├── outputs/               grafo salvo, resultados.json, tabelas/ e figuras/
├── CODIGOS.md             documentação detalhada de cada notebook e módulo
└── CLAUDE.md              orientações para o Claude Code
```

Todo número citado no artigo é gravado em `outputs/resultados.json` ou em `outputs/tabelas/`. A documentação completa dos códigos está em [`CODIGOS.md`](CODIGOS.md).

## Repositório

https://github.com/PedroJSilveira/redes-viarias
