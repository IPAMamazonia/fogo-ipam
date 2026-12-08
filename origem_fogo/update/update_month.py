"""Atualiza a Origem do fogo (parte 1_origin) para meses novos, encadeando as rotinas de 1_origin/. Sem IA. Veja RUNBOOK.md.

  python update_month.py --mes 2026-12                 # DRY-RUN (padrão): só confere e mostra o que faria
  python update_month.py --mes 2026-12 --executar      # executa, perguntando antes de cada etapa que envia/gera
  python update_month.py --mes 2026-12 --etapa 3 --tag mes202612 [--executar]

Etapas: 0 checar a tabela de focos do mês (events_AAAA_MM) | 1 enviar tarefas (mbsa) | 2 baixar CSVs | 3 gerar eventos + fishnet + tabelas
        4 instalar na página/PR (NÃO é daqui: ver 2_platform/) | 5 conferir totais (fishnet = tabelas = eventos)
Nada é apagado nem sobrescrito (as saídas usam TAG nova; os scripts recusam pasta existente). Log em <workdir>/logs/update_month_<data>.log.
Configuração: config.json (copie de config.example.json). Use o mesmo Python em que estão earthengine-api, mbsa, pandas, numpy, scipy."""
import argparse, glob, json, os, subprocess, sys, time
UPD = os.path.dirname(os.path.abspath(__file__)); H = os.path.join(UPD, '1_origin'); sys.path.insert(0, H)
from _common import B, C, init_ee            # B = pasta de trabalho definida em config.json
PY = sys.executable
LOGF = open(f'{B}/logs/update_month_{time.strftime("%Y%m%d")}.log', 'a', encoding='utf-8')
ap = argparse.ArgumentParser(); ap.add_argument('--mes', required=True, help='AAAA-MM, o mês NOVO que se quer ter na página')
ap.add_argument('--etapa', type=int, help='roda só esta etapa (0-5)'); ap.add_argument('--tag', help='TAG da saída (padrão mes<AAAAMM>)')
ap.add_argument('--fish', help='nome da pasta fishnet sem prefixo (padrão <TAG>_ano)'); ap.add_argument('--tab', help='nome da pasta tabelas sem prefixo (padrão TAG)')
ap.add_argument('--executar', action='store_true', help='sem esta flag nada é enviado nem gerado (dry-run)'); ap.add_argument('--sim', action='store_true', help='não perguntar (só para etapas locais)')
o = ap.parse_args()

Y, M = int(o.mes[:4]), int(o.mes[5:7]); YM = f'{Y}_{M:02d}'; TAG = o.tag or f'mes{Y}{M:02d}'
FISH = o.fish or TAG + '_ano'; TAB = o.tab or TAG


def log(*a):
    s = time.strftime('%H:%M:%S ') + ' '.join(map(str, a)); print(s, flush=True); LOGF.write(s + '\n'); LOGF.flush()


def ask(q):
    if o.sim: return True
    return input(f'  >> {q} [s/N] ').strip().lower() in ('s', 'sim', 'y')


def run(args, env=None):
    log('$', os.path.basename(PY), *args)
    r = subprocess.run([PY, '-I', '-W', 'ignore', os.path.join(H, args[0]), *args[1:]], cwd=H, env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **(env or {})}, capture_output=True, text=True, encoding='utf-8', errors='replace')
    for l in (r.stdout or '').strip().splitlines()[-25:]: log('   ', l)
    if r.returncode: log('    ERRO (exit', r.returncode, ')', (r.stderr or '').strip()[-600:])
    return r.returncode


def etapa0():
    log('ETAPA 0: existe a tabela de focos agrupados do mês', YM, '?')
    import ee
    init_ee(); pref = C['events_asset']; pasta, nome = pref.rsplit('/', 1)
    ms = sorted(a['id'].split(nome)[-1] for a in ee.data.listAssets({'parent': pasta, 'pageSize': 1000})['assets'] if nome in a['id'])
    log('   ', pasta, ':', ms[0], '..', ms[-1], f'({len(ms)} meses)')
    if YM not in ms: log(f'   FALTA {nome}{YM}: as tabelas vão até {ms[-1]}. PARE. Peça a quem roda o pipeline de focos (ST-DBSCAN / fire_origin_v1) para gerar o mês.'); return False
    n = ee.FeatureCollection(f'{pref}{YM}').size().getInfo(); log('   OK: o mês existe,', n, 'focos de calor (América do Sul)'); return True


def etapa1():
    log('ETAPA 1: enviar tarefas do mês (pacotes por UF; o script pula o que já foi enviado e respeita 495 abertas)')
    if run(['submit_events.py', 'dry']): return False
    if not o.executar: log('   (dry-run: nada enviado)'); return True
    if not ask('ENVIAR essas tarefas ao mbsa agora?'): return False
    return run(['submit_events.py']) == 0


def etapa2():
    log('ETAPA 2: baixar CSVs dos pacotes concluídos (uma passada; repita até "baixados N de N")')
    if not o.executar: log('   (dry-run: só leria o mbsa/EE; execute com --executar)'); return True
    return run(['download_events.py'], env={'ONCE': '1'}) == 0


def etapa3():
    log('ETAPA 3: eventos + fishnet hex 10 km (r0/r01, bioma, cruzado) + tabelas. TAG =', TAG)
    cmds = [['status_events.py'], ['build_events.py', TAG], ['build_fishnet.py', TAG, '--out-tag', TAG + '_ano'], ['build_tabelas.py', TAG, '--out-tag', TAG]]
    if not o.executar:
        for c in cmds: log('   faria:', ' '.join(c))
        return True
    if not ask(f'GERAR arquivos novos com a TAG {TAG} (demora alguns minutos; não sobrescreve nada)?'): return False
    return all(run(c) == 0 for c in cmds)


def etapa4():
    log('ETAPA 4: instalar na página, PR e merge NÃO são feitos aqui. Siga 2_platform/ (README) com as pastas', f'fishnet_hex_v3_{FISH}_<r0|r01> e tabelas_v3_{TAB}_<r0|r01> em {B}.')
    return True


def tot(p): return sum(1 for _ in open(p, encoding='utf-8')) - 1


def etapa5():
    import pandas as pd
    log('ETAPA 5: conferência de totais, TAG', TAG, '(fishnet = tabelas = eventos)'); ok = True
    for cut in ('r0', 'r01'):
        ev = tot(f'{B}/br_fire_first/fires_v3_{cut}_{TAG}.csv') if os.path.exists(f'{B}/br_fire_first/fires_v3_{cut}_{TAG}.csv') else None
        fn = f'{B}/fishnet_hex_v3_{FISH}_{cut}/tamanho_por_uf_ano.csv'; tb = f'{B}/tabelas_v3_{TAB}_{cut}/origin_tabelas.json'
        if ev is None or not os.path.exists(fn) or not os.path.exists(tb): log(f'   {cut}: arquivos da TAG {TAG} não encontrados (rode a etapa 3)'); ok = False; continue
        fe = int(pd.read_csv(fn).eventos.sum()); te = json.load(open(tb, encoding='utf-8'))['meta']['eventos']
        s = 0                                              # soma dos n do fishnet (todas as células) = eventos
        for p in glob.glob(f'{B}/fishnet_hex_v3_{FISH}_{cut}/fishnet_*_*.json'):
            for c in json.load(open(p, encoding='utf-8'))['cells']: s += sum(n for per in c[4].values() for n in per.values())
        good = ev == fe == te == s; ok &= good
        log(f'   {cut}: eventos(csv)={ev} fishnet(tamanho)={fe} fishnet(soma células)={s} tabelas={te} ->', 'OK' if good else 'DIVERGE: NÃO instalar')
    return ok


ETAPAS = {0: etapa0, 1: etapa1, 2: etapa2, 3: etapa3, 4: etapa4, 5: etapa5}
log('=' * 20, 'update_month', o.mes, 'executar' if o.executar else 'DRY-RUN', 'tag', TAG)
for n in ([o.etapa] if o.etapa is not None else range(6)):
    if not ETAPAS[n]():
        log(f'PAROU na etapa {n} (ver mensagem acima e o RUNBOOK.md).'); sys.exit(1)
log('FIM (' + ('executado' if o.executar else 'dry-run, nada enviado nem gerado') + ')')
