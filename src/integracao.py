import json
import os

import fiona
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio

TIPOS_OSM = {"polygon": "camada", "network_type": "texto", "simplify": "booleano", "retain_all": "booleano",
             "truncate_by_edge": "booleano", "custom_filter": "texto", "osmnx_versao": "texto"}

COLUNAS = {
    "faces": ["chave_face", "cd_setor", "cd_quadra", "cd_face", "tot_res", "tot_geral", "n_comercios", "n_enderecos_cnefe",
              "cd_fcu", "nm_fcu", "em_nucleo", "z_ini", "z_fim", "declividade_abs", "comprimento_m", "geometry"],
    "vilas": ["cd_fcu", "nm_fcu", "area_km2", "parte_principal", "geometry"],
    "area_estudo": ["regiao", "geometry"],
    "parametros_osm": ["argumento", "valor", "tipo"],
    "metadados": ["chave", "valor"],
}


def ler_vilas(shp_fcu, cd_mun, codigos, dist_max_parte_m):
    fcu = gpd.read_file(shp_fcu)
    bh = fcu[fcu["cd_mun"].astype(int) == cd_mun]
    escolhidos = bh[bh["cd_fcu"].astype(int).isin(codigos)]
    assert len(escolhidos) == len(codigos)
    partes = escolhidos.to_crs(4326).explode(index_parts=False).reset_index(drop=True)
    crs_m = partes.estimate_utm_crs()
    partes_m = partes.to_crs(crs_m)
    partes_m["area_m2"] = partes_m.area
    eh_principal = partes_m.groupby("cd_fcu")["area_m2"].transform("max") == partes_m["area_m2"]
    corpo = partes_m.loc[eh_principal, "geometry"].unary_union
    manter = eh_principal | (partes_m.geometry.distance(corpo) <= dist_max_parte_m)
    vilas = gpd.GeoDataFrame({
        "cd_fcu": partes.loc[manter, "cd_fcu"].astype(int).astype(str).values,
        "nm_fcu": partes.loc[manter, "nm_fcu"].values,
        "area_km2": (partes_m.loc[manter, "area_m2"] / 1e6).values,
        "parte_principal": eh_principal[manter].values,
    }, geometry=partes.loc[manter, "geometry"].values, crs=4326)
    descartadas = partes[~manter]
    descartadas = [{"nm_fcu": n, "km2": float(a)} for n, a in zip(descartadas["nm_fcu"], descartadas.to_crs(crs_m).area / 1e6)]
    return vilas, descartadas, crs_m


def areas_de_estudo(vilas, crs_m, buffer_candidatos_m, buffer_entorno_m):
    nucleo = vilas.unary_union
    nucleo_m = gpd.GeoSeries([nucleo], crs=4326).to_crs(crs_m).iloc[0]
    candidatos = gpd.GeoSeries([nucleo_m.buffer(buffer_candidatos_m)], crs=crs_m).to_crs(4326).iloc[0]
    rede = gpd.GeoSeries([nucleo_m.buffer(buffer_entorno_m)], crs=crs_m).to_crs(4326).iloc[0]
    return gpd.GeoDataFrame({"regiao": ["nucleo", "candidatos", "rede"]}, geometry=[nucleo, candidatos, rede], crs=4326)


def ler_faces(json_faces, bbox):
    faces = gpd.read_file(json_faces, bbox=bbox)
    for col in ["TOT_RES", "TOT_GERAL"]:
        faces[col] = pd.to_numeric(faces[col], errors="coerce").astype("Int64")
    faces["chave_face"] = (faces["CD_SETOR"].astype(str) + "_" + faces["CD_QUADRA"].astype(str).str.zfill(3)
                           + "_" + faces["CD_FACE"].astype(str).str.zfill(3))
    faces["cd_quadra"] = faces["CD_QUADRA"].astype(str).str.zfill(3)
    faces["cd_face"] = faces["CD_FACE"].astype(str).str.zfill(3)
    sem_chave = faces["CD_QUADRA"].isna() | faces["CD_FACE"].isna()
    faces.loc[sem_chave, ["chave_face", "cd_quadra", "cd_face"]] = None
    return faces.rename(columns={"CD_SETOR": "cd_setor", "TOT_RES": "tot_res", "TOT_GERAL": "tot_geral"})[
        ["chave_face", "cd_setor", "cd_quadra", "cd_face", "tot_res", "tot_geral", "geometry"]]


def contar_cnefe(csv_cnefe, padrao_vago):
    enderecos = pd.read_csv(csv_cnefe, sep=";", dtype=str,
                            usecols=["COD_SETOR", "NUM_QUADRA", "NUM_FACE", "COD_ESPECIE", "DSC_ESTABELECIMENTO"])
    chave = enderecos["COD_SETOR"] + "_" + enderecos["NUM_QUADRA"].str.zfill(3) + "_" + enderecos["NUM_FACE"].str.zfill(3)
    comercios = enderecos[(enderecos["COD_ESPECIE"] == "6") & enderecos["DSC_ESTABELECIMENTO"].notna()]
    comercios = comercios[~comercios["DSC_ESTABELECIMENTO"].str.contains(padrao_vago, na=False)]
    return chave[comercios.index].value_counts(), chave.value_counts()


def gerar_mde(shp_curvas, bounds_m, crs_m, saida_tif, resolucao, suavizacao):
    from mde import raster_de_curvas
    raster_de_curvas(shp_curvas, bounds_m, crs_m, saida_tif, resolucao, suavizacao)
    tmp = saida_tif.replace(".tif", "_utm.tif")
    if os.path.exists(tmp):
        os.remove(tmp)


def integrar(faces, comercios, enderecos, vilas, nucleo, arq_mde, crs_m):
    faces = faces.copy()
    faces["n_comercios"] = faces["chave_face"].map(comercios).fillna(0).astype(int)
    faces["n_enderecos_cnefe"] = faces["chave_face"].map(enderecos).fillna(0).astype(int)

    faces_m = faces.to_crs(crs_m)
    meio = gpd.GeoDataFrame(geometry=faces_m.geometry.interpolate(0.5, normalized=True), crs=crs_m)
    vilas_m = vilas[["cd_fcu", "nm_fcu", "geometry"]].to_crs(crs_m)
    dentro = gpd.sjoin(meio, vilas_m, predicate="within", how="left")
    dentro = dentro[~dentro.index.duplicated()]
    faces["cd_fcu"] = dentro["cd_fcu"].reindex(faces.index).values
    faces["nm_fcu"] = dentro["nm_fcu"].reindex(faces.index).values
    nucleo_m = gpd.GeoSeries([nucleo], crs=4326).to_crs(crs_m).iloc[0]
    faces["em_nucleo"] = meio.within(nucleo_m).values

    ini = [g.coords[0] for g in faces.geometry]
    fim = [g.coords[-1] for g in faces.geometry]
    with rasterio.open(arq_mde) as r:
        faces["z_ini"] = [float(v[0]) for v in r.sample(ini)]
        faces["z_fim"] = [float(v[0]) for v in r.sample(fim)]
    faces["comprimento_m"] = faces_m.length.values
    faces["declividade_abs"] = (faces["z_fim"] - faces["z_ini"]).abs() / faces["comprimento_m"]

    ambos = faces[faces["n_enderecos_cnefe"] > 0]
    taxas = {
        "n_faces": int(len(faces)),
        "n_faces_nucleo": int(faces["em_nucleo"].sum()),
        "comercios_cnefe_na_area": int(faces["n_comercios"].sum()),
        "enderecos_cnefe_na_area": int(faces["n_enderecos_cnefe"].sum()),
        "enderecos_tot_geral_na_area": int(faces["tot_geral"].sum()),
        "pct_enderecos_cnefe_sobre_tot_geral": 100 * float(faces["n_enderecos_cnefe"].sum() / faces["tot_geral"].sum()),
        "pct_faces_cnefe_igual_tot_geral": 100 * float((ambos["n_enderecos_cnefe"] == ambos["tot_geral"]).mean()),
        "pct_faces_com_cnefe": 100 * float((faces["n_enderecos_cnefe"] > 0).mean()),
        "pct_faces_em_vila": 100 * float(faces["cd_fcu"].notna().mean()),
        "pct_faces_com_elevacao": 100 * float(faces[["z_ini", "z_fim"]].notna().all(axis=1).mean()),
    }
    return faces[[c for c in COLUNAS["faces"]]], taxas


def parametros_osm(network_type, simplify, versao_osmnx):
    linhas = [("polygon", "area_estudo:rede"), ("network_type", network_type), ("simplify", str(bool(simplify)).lower()),
              ("retain_all", "false"), ("truncate_by_edge", "false"), ("custom_filter", ""), ("osmnx_versao", versao_osmnx)]
    return pd.DataFrame([{"argumento": a, "valor": v, "tipo": TIPOS_OSM[a]} for a, v in linhas])


def _gravar_tabela(arq, camada, tabela):
    esquema = {"geometry": None, "properties": {c: "str" for c in tabela.columns}}
    with fiona.open(arq, "w", driver="GPKG", layer=camada, schema=esquema) as dst:
        dst.writerecords([{"geometry": None, "properties": {c: str(v) for c, v in r.items()}}
                          for r in tabela.to_dict("records")])


def gravar_dataset(arq_gpkg, faces, vilas, area_estudo, tab_osm, metadados):
    if os.path.exists(arq_gpkg):
        os.remove(arq_gpkg)
    os.makedirs(os.path.dirname(arq_gpkg), exist_ok=True)
    faces.to_file(arq_gpkg, layer="faces", driver="GPKG")
    vilas.to_file(arq_gpkg, layer="vilas", driver="GPKG")
    area_estudo.to_file(arq_gpkg, layer="area_estudo", driver="GPKG")
    _gravar_tabela(arq_gpkg, "parametros_osm", tab_osm)
    tab_meta = pd.DataFrame([{"chave": k, "valor": v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)}
                             for k, v in metadados.items()])
    _gravar_tabela(arq_gpkg, "metadados", tab_meta)


def _tabela(arq, camada):
    return pd.DataFrame(gpd.read_file(arq, layer=camada, ignore_geometry=True))


def ler_dataset(arq_gpkg):
    if not os.path.exists(arq_gpkg):
        raise ValueError(f"Dataset não encontrado: {arq_gpkg}")
    erros = []
    presentes = set(fiona.listlayers(arq_gpkg))
    ds = {}
    for camada, colunas in COLUNAS.items():
        if camada not in presentes:
            erros.append(f"camada '{camada}' ausente")
            continue
        tabela = gpd.read_file(arq_gpkg, layer=camada) if "geometry" in colunas else _tabela(arq_gpkg, camada)
        faltam = [c for c in colunas if c not in tabela.columns]
        if faltam:
            erros.append(f"camada '{camada}': faltam as colunas {faltam}")
        ds[camada] = tabela
    if erros:
        raise ValueError("Dataset inválido:\n- " + "\n- ".join(erros))

    f = ds["faces"]
    chaves = f["chave_face"].dropna()
    dup = chaves[chaves.duplicated()].unique()
    if len(dup):
        erros.append(f"faces: {len(dup)} chave_face repetidas (ex.: {list(dup[:5])})")
    for col in ("tot_res", "tot_geral", "n_comercios", "n_enderecos_cnefe"):
        n = int((f[col] < 0).sum())
        if n:
            erros.append(f"faces: {n} linhas com {col} negativo")
    for col in ("z_ini", "z_fim"):
        n = int(f[col].isna().sum())
        if n:
            erros.append(f"faces: {n} linhas sem {col} (o MDE deve cobrir todo o recorte)")
    fora = set(f["cd_fcu"].dropna()) - set(ds["vilas"]["cd_fcu"])
    if fora:
        erros.append(f"faces: cd_fcu fora da camada vilas: {sorted(fora)[:5]}")
    regioes = set(ds["area_estudo"]["regiao"])
    if regioes != {"nucleo", "candidatos", "rede"}:
        erros.append(f"area_estudo: regiões esperadas nucleo, candidatos e rede; encontradas {sorted(regioes)}")
    if len(f) == 0:
        erros.append("faces: camada vazia")
    elif not f["em_nucleo"].astype(bool).any():
        erros.append("faces: nenhuma face com em_nucleo = true")
    osm = ds["parametros_osm"]
    for arg in ("polygon", "network_type", "simplify"):
        if arg not in set(osm["argumento"]):
            erros.append(f"parametros_osm: argumento obrigatório '{arg}' ausente")
    meta = ds["metadados"]
    if "crs_metrico" not in set(meta["chave"]):
        erros.append("metadados: chave 'crs_metrico' ausente")
    if erros:
        raise ValueError(f"Dataset inválido ({len(erros)} problemas):\n- " + "\n- ".join(erros))
    ds["metadados"] = dict(zip(meta["chave"], meta["valor"]))
    return ds


def baixar_osm(ds):
    import osmnx as ox
    tab = ds["parametros_osm"]
    args = {}
    for a, v, t in zip(tab["argumento"], tab["valor"], tab["tipo"]):
        if a == "osmnx_versao":
            if v != ox.__version__:
                print(f"AVISO: dataset gerado com osmnx {v}; instalado {ox.__version__}")
            continue
        if t == "camada":
            camada, regiao = v.split(":")
            geo = ds[camada]
            v = geo.loc[geo["regiao"] == regiao, "geometry"].iloc[0]
        elif t == "booleano":
            v = v.strip().lower() == "true"
        elif v == "":
            v = None
        args[a] = v
    return ox.graph_from_polygon(**args)


DICIONARIO = """### Camada `faces` (tabela principal)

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

Três linhas com os buffers já aplicados: `nucleo` (união das vilas), `candidatos` (núcleo + {candidatos} m) e `rede` (núcleo + {entorno} m, polígono do download do OSM).

### Tabela `parametros_osm`

Argumentos de `ox.graph_from_polygon` (`argumento`, `valor`, `tipo`), com os padrões do OSMnx escritos explicitamente. `polygon = area_estudo:rede` aponta para a região `rede`.

### Tabela `metadados`

Pares `chave` / `valor`: fontes, parâmetros, CRS, partes descartadas, taxas de vinculação, versão e data.
"""


def escrever_ficha(pasta, ds, taxas):
    meta = ds["metadados"]
    f = ds["faces"]
    nuc = f[f["em_nucleo"].astype(bool)]
    area = ds["area_estudo"]
    crs_m = meta["crs_metrico"]
    nucleo_km2 = area.loc[area["regiao"] == "nucleo", "geometry"].to_crs(crs_m).area.iloc[0] / 1e6
    p = json.loads(meta["parametros"])
    linhas_taxas = "\n".join(f"| `{k}` | {v:.1f}{'' if k.startswith('pct') else ''} |" if isinstance(v, float)
                             else f"| `{k}` | {v} |" for k, v in taxas.items())
    texto = f"""# Dataset integrado do Aglomerado da Serra (Belo Horizonte)

## O que é

União de quatro bases brutas (Faces de Logradouros e CNEFE do IBGE 2022, Favelas e Comunidades Urbanas do IBGE 2022 e curvas de nível da PBH 2015) em um GeoPackage, `serra_integrado.gpkg`, mais a superfície de elevação `mde_serra_5m.tif`. É a entrada do notebook `area_e_grafo_serra`, que lhe acrescenta a rede do OpenStreetMap.

## Números gerais

| Medida | Valor |
|---|---|
| Faces | {len(f)} |
| Faces no núcleo | {len(nuc)} |
| Domicílios nas faces do núcleo | {nuc["tot_res"].sum():.0f} |
| Endereços nas faces do núcleo | {nuc["tot_geral"].sum():.0f} |
| Comércios nas faces do núcleo | {nuc["n_comercios"].sum():.0f} |
| Vilas (partes mantidas) | {len(ds["vilas"])} |
| Área do núcleo (km²) | {nucleo_km2:.3f} |

## Dicionário de dados

{DICIONARIO.format(candidatos=p["BUFFER_CANDIDATOS_M"], entorno=p["BUFFER_ENTORNO_M"])}
## Como as bases foram unidas

- **Faces × CNEFE:** chave setor/quadra/face (`COD_SETOR` + `NUM_QUADRA` + `NUM_FACE`, com zeros à esquerda).
- **Faces × FCU:** ponto médio da face dentro do polígono da vila.
- **Faces × Curvas de nível:** as curvas viram um raster de 5 m (interpolação linear e suavização) e a altitude é amostrada nos vértices extremos da face.
- **OSM:** não entra no dataset; é baixado na construção do grafo com os argumentos de `parametros_osm`. A reprodução exata do artigo usa o `grafo_serra_bruto` salvo em `outputs/`.

## Taxas de vinculação

| Taxa | Valor |
|---|---|
{linhas_taxas}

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

Dados do IBGE (Faces de Logradouros 2022, CNEFE 2022, Favelas e Comunidades Urbanas 2022), da Prefeitura de Belo Horizonte (curvas de nível mestras 2015) e do OpenStreetMap (ODbL 1.0, © colaboradores do OpenStreetMap), usado na construção do grafo. Versão {meta["versao"]}, gerada em {meta["data_geracao"]}.
"""
    with open(os.path.join(pasta, "README.md"), "w", encoding="utf-8") as arq:
        arq.write(texto)
