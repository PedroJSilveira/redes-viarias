import json
import os

RAIZ = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(RAIZ, "data")
OUT = os.path.join(RAIZ, "outputs")
DATASET = os.environ.get("DATASET_GPKG", os.path.join(RAIZ, "dataset", "serra_integrado.gpkg"))
DATASET_MDE = os.environ.get("DATASET_MDE", os.path.join(RAIZ, "dataset", "mde_serra_5m.tif"))

NOME_FAVELA_FILTRO = "Serra"
MUNICIPIO_IBGE = 3106200
BUFFER_ENTORNO_M = 500
BUFFER_CANDIDATOS_M = 100
MARGEM_FACES_M = 50
CD_FCU_SERRA = [31062000204, 31062000266, 31062000336, 31062000166, 31062000337, 31062000063, 31062000051, 31062000072, 31062000045]
DIST_MAX_PARTE_M = 500
CRS_METRICO_MDE = 31983
MDE_RESOLUCAO_M = 5
MDE_SUAVIZACAO_CELULAS = 3
MDE_MARGEM_M = 800

DIST_MAX_M = 20
ANG_MAX = 30
PADRAO_VAGO = r"VAGO|VAGA|VAZI|FECHAD|DESATIVAD|DEMOLID"

HIGHWAY_VEICULAR = {
    "motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
    "residential", "living_street", "service",
    "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link",
}

GRADE_CLIP = 0.5

N_REPLICAS_MODELOS = 20
N_REPLICAS_SENS = 8
WS_K, WS_P = 4, 0.1
WS_P_GRID = [0.0, 0.001, 0.005, 0.01, 0.05, 0.1, 0.3, 0.5, 1.0]
BA_M_GRID = [1, 2, 3, 4, 6, 8]
SIGMA_OMEGA_NRAND = 10
SIGMA_OMEGA_NITER = 5

N_REPLICAS_ROBUSTEZ = 30
LIMIAR_FC = 0.05
LIMIAR_EFIC = 0.5
K_BETWEENNESS_APROX = 300
N_FONTES_EFIC_CURVA = 40
N_FONTES_EFIC_TOP = 200
TOP_CRITICOS = 15
N_PASSOS_CURVA = 150

P_GRID = list(range(1, 11))
P_MILP_VALIDACAO = [1, 2, 3, 5]
D_COBERTURA_M = [300, 400, 500]
D_ESCOLHA_P_M = 400
COBERTURA_ALVO = 0.90
GANHO_MARGINAL_MIN = 0.02
N_CENARIOS_OTIM = 30
N_CENARIOS_AVAL = 30
FRAC_REMOCAO_CEN = 0.10
PENALIDADE_M = 2000
FRAC_REMOCAO_INTER = [0.05, 0.10]
N_RODADAS_ALEATORIO = 30
MILP_TIME_LIMIT_S = 600

Z_CRITICO = 1.96
ALFA = 0.05

SEEDS = json.load(open(os.path.join(RAIZ, "config", "seeds.json")))["seeds"]


def seeds(ini, n):
    return SEEDS[ini:ini + n]
