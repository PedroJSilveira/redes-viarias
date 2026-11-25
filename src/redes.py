import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ_RESULTADOS = os.path.join(RAIZ, "outputs", "resultados.json")


def _nativo(o):
    import numpy as np
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    return str(o)


def carregar_resultados():
    if os.path.exists(ARQ_RESULTADOS):
        with open(ARQ_RESULTADOS, encoding="utf-8") as f:
            return json.load(f)
    return {}


def gravar(secao, valores):
    res = carregar_resultados()
    atual = res.get(secao, {})
    if isinstance(valores, dict) and isinstance(atual, dict):
        atual.update(valores)
        res[secao] = atual
    else:
        res[secao] = valores
    os.makedirs(os.path.dirname(ARQ_RESULTADOS), exist_ok=True)
    with open(ARQ_RESULTADOS, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False, default=_nativo)
    return res


import ast
import glob
import numpy as np
import networkx as nx
import pandas as pd
import geopandas as gpd
from shapely import wkt
from shapely.geometry import LineString, MultiPoint, base as shapely_base

import config

trap = getattr(np, "trapezoid", None) or np.trapz


def grafo_simples(G_multi, peso="length"):
    G = nx.Graph()
    G.add_nodes_from(G_multi.nodes(data=True))
    for u, v, d in G_multi.edges(data=True):
        if u != v and (not G.has_edge(u, v) or d[peso] < G[u][v][peso]):
            G.add_edge(u, v, **d)
    return G


def grafo_faces(extremidades, comprimentos):
    G = nx.Graph()
    for pos, ((a, b), comp) in enumerate(zip(extremidades, comprimentos)):
        if a != b and (not G.has_edge(a, b) or comp < G[a][b]["length"]):
            G.add_edge(a, b, length=comp, face=pos)
    return G


def resumo_rede(G):
    maior = max(nx.connected_components(G), key=len)
    return {
        "nos": G.number_of_nodes(),
        "arestas": G.number_of_edges(),
        "extensao_km": sum(d["length"] for _, _, d in G.edges(data=True)) / 1000,
        "componentes": nx.number_connected_components(G),
        "nos_maior_componente": len(maior),
        "pct_maior_componente": len(maior) / G.number_of_nodes() * 100,
        "grau_medio": 2 * G.number_of_edges() / G.number_of_nodes(),
        "agrupamento_medio": nx.average_clustering(G),
    }


def classes_highway(h):
    if isinstance(h, str) and h.startswith("["):
        h = ast.literal_eval(h)
    return list(h) if isinstance(h, (list, tuple)) else [h]


def modo_aresta(hw):
    classes = classes_highway(hw)
    return "veicular" if all(c in config.HIGHWAY_VEICULAR for c in classes) else "pedestre"


def direcao(linha, pos, passo=5):
    a = linha.interpolate(max(pos - passo, 0))
    b = linha.interpolate(min(pos + passo, linha.length))
    return np.degrees(np.arctan2(b.y - a.y, b.x - a.x)) % 180


def integrar_ibge(G, faces):
    DIST_MAX_M = config.DIST_MAX_M
    ANG_MAX = config.ANG_MAX
    xy = {n: (d["x"], d["y"]) for n, d in G.nodes(data=True)}
    arestas = gpd.GeoDataFrame(
        {"u": [u for u, _ in G.edges()], "v": [v for _, v in G.edges()]},
        geometry=[d.get("geometry", LineString([xy[u], xy[v]])) for u, v, d in G.edges(data=True)],
        crs="EPSG:4326",
    ).to_crs(faces.crs)

    nos_m = gpd.GeoSeries(gpd.points_from_xy(*zip(*xy.values())), crs="EPSG:4326").to_crs(faces.crs)
    meio = faces.geometry.interpolate(0.5, normalized=True)
    faces = faces[meio.within(MultiPoint(list(nos_m)).convex_hull)]

    meios = gpd.GeoDataFrame(
        faces[["CHAVE_FACE", "TOT_RES", "TOT_GERAL", "N_COMERCIOS"]].assign(
            ang_face=[direcao(g, g.length / 2) for g in faces.geometry]),
        geometry=meio.loc[faces.index], crs=faces.crs,
    )
    cand = gpd.sjoin(meios.set_geometry(meios.buffer(DIST_MAX_M)), arestas[["geometry"]], predicate="intersects")
    ponto = meios.geometry.loc[cand.index].values
    linha = arestas.geometry.loc[cand["index_right"]].values
    cand["dist"] = [p.distance(l) for p, l in zip(ponto, linha)]
    dif = np.abs(cand["ang_face"].values - np.array([direcao(l, l.project(p)) for p, l in zip(ponto, linha)]))
    cand["paralela"] = np.minimum(dif, 180 - dif) <= ANG_MAX
    vinculo = cand.sort_values(["paralela", "dist"], ascending=[False, True])
    vinculo = vinculo[~vinculo.index.duplicated()]

    arestas = arestas.join(vinculo.groupby("index_right")[["TOT_RES", "TOT_GERAL", "N_COMERCIOS"]].sum())
    for col, attr in [("TOT_RES", "tot_res"), ("TOT_GERAL", "tot_geral"), ("N_COMERCIOS", "n_comercios")]:
        nx.set_edge_attributes(G, {(u, v): x for u, v, x in zip(arestas["u"], arestas["v"], arestas[col])}, attr)

    com_dado = arestas["TOT_GERAL"].notna()
    print(f"Faces na área da rede: {len(faces)} | vinculadas: {len(vinculo)} ({len(vinculo) / len(faces):.1%}), "
          f"das quais {vinculo['paralela'].mean():.1%} a uma aresta paralela")
    print(f"Arestas com dado do IBGE: {com_dado.sum()} de {len(arestas)} ({com_dado.mean():.1%}), "
          f"cobrindo {arestas.length[com_dado].sum() / arestas.length.sum():.1%} da extensão")
    print(f"Endereços vinculados: {arestas['TOT_GERAL'].sum():.0f} de {faces['TOT_GERAL'].sum():.0f} | "
          f"domicílios: {arestas['TOT_RES'].sum():.0f} de {faces['TOT_RES'].sum():.0f} | "
          f"comércios: {arestas['N_COMERCIOS'].sum():.0f} de {faces['N_COMERCIOS'].sum():.0f}")
    return arestas, faces, vinculo


def v_tobler_kmh(s):
    return 6.0 * np.exp(-3.5 * abs(s + 0.05))


def _serializar(v):
    if isinstance(v, shapely_base.BaseGeometry):
        return v.wkt
    if isinstance(v, (list, tuple, dict, set)):
        return repr(list(v) if isinstance(v, (tuple, set)) else v)
    return v


def salvar_grafo(G, caminho):
    H = nx.Graph() if not G.is_multigraph() else nx.MultiGraph()
    H.graph.update({k: str(v) for k, v in G.graph.items()})
    for n, d in G.nodes(data=True):
        H.add_node(n, **{k: _serializar(v) for k, v in d.items() if v is not None})
    for u, v, d in G.edges(data=True):
        H.add_edge(u, v, **{k: _serializar(x) for k, x in d.items() if x is not None})
    nx.write_graphml(H, caminho)


def carregar_grafo(caminho):
    G = nx.read_graphml(caminho, node_type=int)
    for _, d in G.nodes(data=True):
        if "osmid" in d and isinstance(d["osmid"], str) and d["osmid"].startswith("["):
            d["osmid"] = ast.literal_eval(d["osmid"])
    for _, _, d in G.edges(data=True):
        for k in ("highway", "osmid"):
            if k in d and isinstance(d[k], str) and d[k].startswith("["):
                d[k] = ast.literal_eval(d[k])
        if "geometry" in d and isinstance(d["geometry"], str):
            d["geometry"] = wkt.loads(d["geometry"])
    return G


def ultimo_grafo(prefixo):
    arqs = sorted(glob.glob(os.path.join(config.OUT, f"{prefixo}_[0-9][0-9][0-9][0-9]-*.graphml")))
    return arqs[-1] if arqs else None


def gini(x):
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return 0.0 if x.sum() == 0 else float((2 * np.arange(1, n + 1) - n - 1) @ x / (n * x.sum()))


def componente_gigante(G):
    return max(nx.connected_components(G), key=len) if G.number_of_nodes() else set()


def posicoes_metricas(G, crs_m):
    from pyproj import Transformer
    t = Transformer.from_crs(4326, crs_m, always_xy=True)
    return {n: t.transform(d["x"], d["y"]) for n, d in G.nodes(data=True)}


def ordem_grau_adaptativa(G, candidatos=None):
    H = G.copy()
    alvo = set(H.nodes()) if candidatos is None else set(candidatos)
    ordem = []
    while alvo:
        n = max(alvo, key=lambda x: (H.degree(x), -x))
        ordem.append(n)
        H.remove_node(n)
        alvo.discard(n)
    return ordem


def curva_S(G, ordem, passo, n_ref=None, total=None):
    n_ref = G.number_of_nodes() if n_ref is None else n_ref
    total = len(ordem) if total is None else total
    Gc = G.copy()
    f, S = [0.0], [len(componente_gigante(Gc)) / n_ref]
    for i, no in enumerate(ordem, start=1):
        Gc.remove_node(no)
        if i % passo == 0 or i == len(ordem):
            f.append(i / total)
            S.append(len(componente_gigante(Gc)) / n_ref)
    return np.array(f), np.array(S)


def fc_empirico(f, S, limiar=None):
    limiar = config.LIMIAR_FC if limiar is None else limiar
    idx = np.where(np.asarray(S) < limiar)[0]
    return float(f[idx[0]]) if len(idx) else float("nan")


def ordem_betweenness_adaptativa(G, candidatos, bloco, k=None, seed=None, peso="length"):
    k = config.K_BETWEENNESS_APROX if k is None else k
    H = G.copy()
    alvo = set(candidatos)
    ordem = []
    while alvo:
        b = nx.betweenness_centrality(H, k=min(k, H.number_of_nodes()), weight=peso, seed=seed)
        escolhidos = sorted(alvo, key=lambda n: (-b[n], n))[:bloco]
        ordem.extend(escolhidos)
        H.remove_nodes_from(escolhidos)
        alvo -= set(escolhidos)
    return ordem


def nomes_arestas_no(G, n):
    nomes = set()
    for _, _, d in G.edges(n, data=True):
        nomes.update(nome_via(d))
    return ", ".join(sorted(nomes)) or "(sem nome)"


def nome_via(d):
    nome = d.get("name")
    if isinstance(nome, str) and nome.startswith("["):
        nome = ast.literal_eval(nome)
    if isinstance(nome, (list, tuple)):
        return [str(x) for x in nome]
    return [str(nome)] if nome and not (isinstance(nome, float) and np.isnan(nome)) else []


def carregar_nucleo():
    return gpd.read_file(os.path.join(config.OUT, "nucleo_serra.geojson"))
