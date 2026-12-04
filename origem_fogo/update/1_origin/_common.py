"""Configuração comum das rotinas de 1_origin: lê config.json (ver config.example.json), define a pasta de trabalho e inicia o Earth Engine.

Nada aqui tem caminho fixo de máquina. Prioridade: variável de ambiente FOGO_UPDATE_CONFIG (caminho do config.json) > update/config.json.
"""
import json, os, sys

ORIGIN = os.path.dirname(os.path.abspath(__file__))          # update/1_origin
UPD = os.path.dirname(ORIGIN)                                 # update
DATA = os.path.join(ORIGIN, 'data')                           # centroides dos hexágonos (hexcent/, pa/), versionados com o código

DEFAULTS = {
    'workdir': os.path.join(UPD, '_work'),                    # onde ficam CSVs baixados, logs, ids de tarefas e as saídas (NÃO versionar)
    'ee_project': None,                                       # OBRIGATÓRIO: projeto Google Cloud com Earth Engine
    'ee_profile': None,                                       # opcional: perfil do helper ee_profiles (se vazio, usa credenciais padrão do `earthengine authenticate`)
    'ee_profiles_path': None,                                 # opcional: pasta do módulo ee_profiles.py (só se ee_profile for usado)
    'events_asset': 'projects/mapbiomas-workspace/FOGO/MONITORAMENTO/fire_origin_v1/fire_events/events_',   # prefixo das tabelas mensais events_AAAA_MM
    'dest_folder': 'projects/ee-ipam/assets/IPAM/FOGO/ORIGEM_BR_FIRE_V4',        # pasta de destino dos pacotes (precisa existir e ter escrita)
    'ibge_prefix': 'projects/ee-ipam/assets/ORIGINAIS/IBGE/',
    'aggregate_src': os.path.join(os.path.dirname(UPD), 'src'),  # origem_fogo/src (aggregate.py), vizinho de update/ dentro do repo
}


def cfg():
    p = os.environ.get('FOGO_UPDATE_CONFIG') or os.path.join(UPD, 'config.json')
    c = dict(DEFAULTS)
    if os.path.exists(p): c.update({k: v for k, v in json.load(open(p, encoding='utf-8')).items() if not k.startswith('_')})
    return c


C = cfg()
B = os.path.abspath(C['workdir'])
for d in ('br', 'logs', 'br_fire_first'): os.makedirs(os.path.join(B, d), exist_ok=True)


def init_ee():
    """Inicia o Earth Engine. Sem ee_profile usa a credencial padrão (earthengine authenticate)."""
    import ee
    if not C['ee_project']: sys.exit('config.json: defina "ee_project" (veja config.example.json).')
    if C['ee_profile']:
        sys.path.insert(0, C['ee_profiles_path']); from ee_profiles import init
        init(C['ee_profile'], project=C['ee_project'])
    else:
        ee.Initialize(project=C['ee_project'])
