# Análise da Acessibilidade Logística em Favelas por Meio de Redes Viárias

Projeto desenvolvido para a disciplina **Ciência de Redes**, com o objetivo de analisar como a estrutura da rede viária de favelas e comunidades urbanas pode influenciar a acessibilidade logística, especialmente em operações de entrega.

A proposta utiliza dados georreferenciados do **IBGE** para representar ruas, avenidas, becos, escadarias e demais vias como uma rede, permitindo posteriormente aplicar métricas e algoritmos de Ciência de Redes.

## Objetivo

O principal objetivo do projeto é construir e analisar uma rede viária de uma comunidade urbana, investigando fatores que podem dificultar ou facilitar a circulação logística.

A análise pretende considerar aspectos como:

- conectividade da rede;
- quantidade de nós e arestas;
- grau dos vértices;
- densidade;
- componentes conexos;
- possíveis gargalos;
- distância entre pontos;
- tipos de vias;
- acessibilidade a estabelecimentos;
- caminhos de menor custo.

## Fonte dos Dados

Os dados utilizados são disponibilizados pelo **Instituto Brasileiro de Geografia e Estatística - IBGE**.

### Base de Faces de Logradouros do Brasil

Contém informações georreferenciadas da malha viária brasileira.

Os arquivos possuem geometrias do tipo `LineString`, representando trechos de vias.

Alguns dos principais atributos disponíveis são:

- `CD_SETOR` - código do setor censitário;
- `CD_QUADRA` - código da quadra;
- `CD_FACE` - código da face;
- `NM_TIP_LOG` - tipo do logradouro;
- `NM_TIT_LOG` - título do logradouro;
- `NM_LOG` - nome do logradouro;
- `TOT_RES` - total de endereços residenciais;
- `TOT_GERAL` - total geral de endereços.

Fonte:

https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/28971-base-de-faces-de-logradouros-do-brasil.html

### Cadastro Nacional de Endereços para Fins Estatísticos - CNEFE

O CNEFE poderá ser utilizado para identificar endereços, estabelecimentos comerciais e outros pontos de interesse dentro da área analisada.

Fonte:

https://www.ibge.gov.br/estatisticas/sociais/populacao/38734-cadastro-nacional-de-enderecos-para-fins-estatisticos.html

## Representação da Rede

A proposta inicial é transformar a malha viária em um grafo.

### Nós

Os nós poderão representar:

- cruzamentos;
- interseções;
- entradas da comunidade;
- pontos de interesse;
- estabelecimentos.

### Arestas

As arestas representam os segmentos viários existentes entre os nós.

Cada aresta poderá possuir atributos como:

- distância;
- tipo da via;
- nome do logradouro;
- quantidade de endereços;
- custo de deslocamento.

Posteriormente, poderá ser utilizado um peso associado ao tipo da via.

Exemplo:

```text
Rua        -> peso 1
Viela      -> peso 2
Escadaria  -> peso 4
```

Dessa forma, uma rota mais curta geograficamente não necessariamente será a rota de menor custo logístico.

## Tecnologias Utilizadas

O projeto está sendo desenvolvido em Python.

Principais bibliotecas:

- Pandas
- GeoPandas
- NumPy
- Matplotlib
- NetworkX
- Shapely
- Fiona
- OSMnx

## Ambiente Atual

O ambiente utilizado atualmente possui:

```text
Python 3.8
GeoPandas 0.13.2
Fiona 1.9.6
```

A versão do Fiona foi fixada em `1.9.6` para manter compatibilidade com o GeoPandas utilizado no Python 3.8.

## Instalação

Para instalar as principais dependências:

```bash
python -m pip install pandas numpy matplotlib networkx shapely osmnx jupyter
python -m pip install "geopandas==0.13.2"
python -m pip install "fiona==1.9.6"
```

## Estrutura Inicial do Projeto

```text
redes/
│
├── data/
│
├── notebooks/
│   ├── 01_exploracao_dados.ipynb
│   ├── 02_qualidade_dados.ipynb
│   ├── 03_construcao_rede.ipynb
│   └── 04_analise_rede.ipynb
│
│
└── README.md
```

## Hipótese Inicial

Uma hipótese a ser investigada é que a distância geográfica entre dois pontos não representa necessariamente o custo real de deslocamento.

Características como tipo de via, acessibilidade e conectividade podem fazer com que trajetos geograficamente curtos apresentem maior dificuldade logística.

## Etapas do Projeto

1. Coleta dos dados;
2. análise exploratória;
3. avaliação da qualidade dos dados;
4. definição do recorte espacial;
5. preparação dos dados;
6. construção da rede baseline;
7. análise estrutural da rede;
8. aplicação de métricas de Ciência de Redes;
9. análise de acessibilidade logística;
10. elaboração dos resultados para o artigo.

## Status

Projeto em fase de **Entendimento dos Dados**, correspondente à Fase 2 da metodologia CRISP-NET.

Atualmente estão sendo realizados:

- configuração do ambiente Python;
- leitura dos dados georreferenciados;
- inspeção inicial das bases;
- definição da comunidade que será utilizada como estudo de caso.
