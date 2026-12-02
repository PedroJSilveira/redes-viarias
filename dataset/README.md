# Dataset integrado do Aglomerado da Serra (Belo Horizonte)

## O que é

União de quatro bases brutas (Faces de Logradouros e CNEFE do IBGE 2022, Favelas e Comunidades Urbanas do IBGE 2022 e curvas de nível da PBH 2015) em um GeoPackage, `serra_integrado.gpkg`, mais a superfície de elevação `mde_serra_5m.tif`. É a entrada do notebook `area_e_grafo_serra`, que lhe acrescenta a rede do OpenStreetMap.

## Números gerais

| Medida | Valor |
|---|---|
| Faces | 3368 |
| Faces no núcleo | 1953 |
| Domicílios nas faces do núcleo | 13113 |
| Endereços nas faces do núcleo | 14793 |
| Comércios nas faces do núcleo | 1226 |
| Vilas (partes mantidas) | 9 |
| Área do núcleo (km²) | 1.754 |

## Dicionário de dados

### Camada `faces` (tabela principal)

Uma linha por face de logradouro do IBGE no recorte da área da rede. CRS: EPSG:4326. Valores ausentes: `tot_res` e `tot_geral` vazios são faces sem informação no IBGE (diferente de zero).

| Campo | Tipo | Unidade | Base | Como é obtido |
|---|---|---|---|---|
| `chave_face` | texto ou vazio | — | Faces | `cd_setor` + `_` + `cd_quadra` + `_` + `cd_face`; única entre as preenchidas. Vazio = face sem quadra ou sem face no IBGE (sem vínculo com o CNEFE) |
| `cd_setor`, `cd_quadra`, `cd_face` | texto | — | Faces | direto, com zeros à esquerda |
| `tot_res` | inteiro | domicílios | Faces | `TOT_RES` |
| `tot_geral` | inteiro | endereços | Faces | `TOT_GERAL` |
| `n_comercios` | inteiro | estabelecimentos | CNEFE | linhas com `COD_ESPECIE = 6`, estabelecimento preenchido e sem vago/fechado, pela chave da face; sem comércio = 0 |
| `n_enderecos_cnefe` | inteiro | endereços | CNEFE | total de linhas do CNEFE com a chave da face; serve para conferir `tot_geral` |
| `cd_fcu`, `nm_fcu` | texto ou vazio | — | FCU | vila cujo polígono contém o ponto médio da face; vazio = fora das vilas |
| `em_nucleo` | booleano | — | FCU | ponto médio da face dentro do núcleo |
| `z_ini`, `z_fim` | decimal | m | Curvas | altitude no primeiro e no último vértice, amostrada no MDE |
| `declividade_abs` | decimal | m/m | Curvas | `abs(z_fim - z_ini) / comprimento_m` |
| `comprimento_m` | decimal | m | Faces | comprimento no CRS métrico |
| `geometry` | LineString | EPSG:4326 | Faces | direto |

### Camada `vilas`

Uma linha por parte de polígono FCU mantida: `cd_fcu`, `nm_fcu`, `area_km2`, `parte_principal` (maior polígono da vila) e `geometry` (Polygon, EPSG:4326). As partes descartadas ficam em `metadados`.

### Camada `area_estudo`

Três linhas com os buffers já aplicados: `nucleo` (união das vilas), `candidatos` (núcleo + 100 m) e `rede` (núcleo + 500 m, polígono do download do OSM).

### Tabela `parametros_osm`

Argumentos de `ox.graph_from_polygon` (`argumento`, `valor`, `tipo`), com os padrões do OSMnx escritos explicitamente. `polygon = area_estudo:rede` aponta para a região `rede`.

### Tabela `metadados`

Pares `chave` / `valor`: fontes, parâmetros, CRS, partes descartadas, taxas de vinculação, versão e data.

## Como as bases foram unidas

- **Faces × CNEFE:** chave setor/quadra/face (`COD_SETOR` + `NUM_QUADRA` + `NUM_FACE`, com zeros à esquerda).
- **Faces × FCU:** ponto médio da face dentro do polígono da vila.
- **Faces × Curvas de nível:** as curvas viram um raster de 5 m (interpolação linear e suavização) e a altitude é amostrada nos vértices extremos da face.
- **OSM:** não entra no dataset; é baixado na construção do grafo com os argumentos de `parametros_osm`. A reprodução exata do artigo usa o `grafo_serra_bruto` salvo em `outputs/`.

## Taxas de vinculação

| Taxa | Valor |
|---|---|
| `n_faces` | 3368 |
| `n_faces_nucleo` | 1953 |
| `comercios_cnefe_na_area` | 3283 |
| `enderecos_cnefe_na_area` | 43673 |
| `enderecos_tot_geral_na_area` | 43216 |
| `pct_enderecos_cnefe_sobre_tot_geral` | 101.1 |
| `pct_faces_cnefe_igual_tot_geral` | 89.6 |
| `pct_faces_com_cnefe` | 85.0 |
| `pct_faces_em_vila` | 58.0 |
| `pct_faces_com_elevacao` | 100.0 |

## Limitações

- Faces sem endereço no CNEFE e faces sem `tot_geral` no IBGE.
- O MDE é interpolado de curvas de nível; a declividade de faces muito curtas é pouco confiável.
- Bases de anos diferentes (IBGE 2022, curvas de nível 2015).
- O OSM muda com o tempo; baixar de novo pode trazer uma rede um pouco diferente.

## Como montar um dataset com outros dados

1. Rode o `integracao_bases` trocando caminhos e parâmetros (código do município, códigos das vilas), ou monte um `.gpkg` à mão com as camadas acima, usando `exemplo_minimo.gpkg` como molde.
2. Forneça um GeoTIFF de elevação que cubra a região `rede`.
3. Valide: `from integracao import ler_dataset; ler_dataset("meu.gpkg")` lista todos os problemas.
4. Rode o `area_e_grafo_serra` e as análises com `DATASET_GPKG=meu.gpkg DATASET_MDE=meu_mde.tif`.

## Licenças e citação

Dados do IBGE (Faces de Logradouros 2022, CNEFE 2022, Favelas e Comunidades Urbanas 2022), da Prefeitura de Belo Horizonte (curvas de nível mestras 2015) e do OpenStreetMap (ODbL 1.0, © colaboradores do OpenStreetMap), usado na construção do grafo. Versão 1.0.0, gerada em 2026-12-02.
