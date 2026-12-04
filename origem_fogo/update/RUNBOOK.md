# RUNBOOK: atualizar a Origem do fogo (1_origin), passo a passo

Pasta de trabalho = `workdir` do `config.json`. Rode os comandos dentro de `update/`. Sempre comece pelo dry-run.

```
python update_month.py --mes 2026-12                # DRY-RUN: confere e mostra o que faria
python update_month.py --mes 2026-12 --executar     # executa, perguntando antes de enviar/gerar
```
Use o Python do ambiente onde estão `ee`, `mbsa`, `pandas`, `numpy`, `scipy`. Log em `<workdir>/logs/update_month_<data>.log`. Uma etapa só: `--etapa N`.

## Método em uma frase
Base: tabelas mensais de focos de calor agrupados (`events_AAAA_MM`). **Evento = `CLUSTER_ID`; origem R=0 = focos com `R_lapsetime = 0`; origem R≤0,1 = focos com `R_lapsetime ≤ 0,1`**, como vêm das tabelas (sem regra própria, sem filtro por número de focos, sem área queimada). O raster entra só para cobertura MapBiomas Col. 11 (nível 1.1) e fundiário (7 classes), amostrados no ponto de cada foco. UF, município e bioma vêm do vetor IBGE pela coordenada do foco. O **mês do evento** é o primeiro mês em que o `CLUSTER_ID` tem foco R=0.

## Etapa 0. A tabela do mês existe? (PRÉ-REQUISITO)
`python update_month.py --mes AAAA-MM --etapa 0`. "OK: o mês existe, N focos" segue. "FALTA events_AAAA_MM": **pare** e peça à equipe do pipeline de focos para gerar o mês. Não tente contornar.

## Etapa 1. Enviar as tarefas (27 estados) pelo mbsa
`--etapa 1` (dry mostra "pacotes N meses M vaga V"); `--etapa 1 --executar` pergunta e envia. Pacotes por UF e período (trimestre: PA MA MT TO AM AC RO RR; semestre: PI BA GO MS MG CE; ano: demais). Pula o que já está em `br/task_ids_fire_v4.csv`; respeita 495 tarefas abertas (limite 500). Piloto de uma UF: `python 1_origin/submit_events.py uf=MA y=2026`.
`python 1_origin/status_events.py` dá o estado de todos (QUEUED, DISPATCHED, RUNNING, SUCCEEDED, FAILED).

## Etapa 2. Baixar os CSVs
`--etapa 2 --executar` faz uma passada. Para acompanhar até o fim, rode **uma única instância** de `python 1_origin/download_events.py` (a cada 5 min; termina com `FIM` em `logs/dl_v4.log`). Ele lê os ids só na partida: se enviar mais pacotes depois, reinicie-o (nunca dois ao mesmo tempo).
"Table is empty" = UF sem foco no período (normal). Qualquer outro erro é falha real: avise o responsável.

## Etapa 3. Gerar eventos, fishnet e tabelas
`--etapa 3 --executar --tag mes202612` roda `status_events.py`, `build_events.py`, `build_fishnet.py` e `build_tabelas.py`. Saídas na pasta de trabalho: `br_fire_first/fires_v3_<r0|r01>_<TAG>.csv`, `fishnet_hex_v3_<TAG>_ano_<r0|r01>/fishnet_<UF>_<AAAA>.json` (bioma e cobertura × fundiário cruzado) e `tabelas_v3_<TAG>_<r0|r01>/origin_tabelas.json`. Relê a série inteira (alguns minutos). Eventos sem bioma saem como `ND`.
**Regra de contexto:** um mês só entra se ele e o anterior estiverem baixados nas 27 UFs; 2019_01 não entra (eventos que podem ter começado em dez/2018). O script imprime "meses confiáveis A..B".

## Etapa 4. Instalar na página
Não é daqui. Siga `2_platform/` com as pastas geradas.

## Etapa 5. Conferir totais
`--etapa 5 --tag mes202612`. Compara, em r0 e r01, eventos do CSV = fishnet (tamanho e soma das células) = tabelas. "OK" libera a instalação; "DIVERGE: NÃO instalar" pede refazer a etapa 3 com TAG nova.

## Armadilhas já vividas
- **mbsa**: tarefas só pela Super Accounts e pela sua conta; ritmo de ~495 abertas. Não cancele, reenvie nem apague tarefas sem decidir com o responsável. Pacote vazio ("Table is empty") não é falha.
- **Um único download**: dois `download_events.py` ao mesmo tempo corrompem o controle. Antes de subir um, confira que não há outro Python rodando.
- **PC reiniciando**: o loop de download morre sem aviso. Se o log parou, confira processos e relance (ele retoma de onde parou).
- **Tabelas de focos de outra rodada**: já houve rodada do pipeline com `CLUSTER_ID` de outra série e clusters dobrados (set–nov/2026 nas tabelas ST-DBSCAN antigas) e uma tabela com focos duplicados (`DBSCAN_2019_01`). Sintoma: a contagem mensal de eventos salta ~2× de um mês para outro e os ids mudam de faixa. Antes de instalar, compare eventos por mês com o histórico; se saltar, não instale e avise quem roda o pipeline.
- **Timeouts**: exportar estados inteiros de forma síncrona estoura tempo; use só os pacotes do mbsa.
- **Nunca apague dados**: V1, V2 e rodadas anteriores ficam. Cada rodada usa TAG nova e pasta de destino nova no Earth Engine (`dest_folder`, que precisa existir antes do envio).
