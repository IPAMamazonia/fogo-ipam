# 1_origin: exportar, baixar e gerar os dados da Origem do fogo

Rotinas (chamadas por `../update_month.py`, mas cada uma roda sozinha):

| Script | O que faz |
|---|---|
| `submit_events.py` | envia pacotes por UF e período ao Earth Engine via mbsa (`dry` só conta; `max=N` limita; `uf=XX y=AAAA` piloto) |
| `status_events.py` | foto do estado das tarefas (`logs/status_v4_<data>.csv`) |
| `download_events.py` | baixa os CSVs concluídos para `br_fire_v4/` (loop; `ONCE=1` = uma passada; termina com `FIM`) |
| `build_events.py TAG` | 1 evento por linha (R=0 e R≤0,1): mês do evento, UF, bioma, hexágono 10 km |
| `build_fishnet.py TAG --out-tag TAG_ano` | fishnet por UF × ano (cobertura × fundiário cruzado, bioma) |
| `build_tabelas.py TAG --out-tag TAG` | `origin_tabelas.json` (UF, município, bioma, cruzados, por mês) |
| `events_lib.py`, `munilib2.py`, `fire_classes.py`, `ufinfo.json` | bibliotecas e tabela de UFs |
| `data/hexcent`, `data/pa` | centroides dos hexágonos de 10 km (insumo fixo) |
| `_common.py` | lê `config.json` e inicia o Earth Engine |

Saída final (na pasta de trabalho): `fishnet_hex_v3_<TAG>_ano_<r0|r01>/` e `tabelas_v3_<TAG>_<r0|r01>/`, mais `br_fire_first/fires_v3_<r0|r01>_<TAG>.csv`. Os nomes mantêm o prefixo `v3` porque é o que o instalador da página espera.

Entrada: `events_AAAA_MM` (campos `CLUSTER_ID`, `R_lapsetime`, `Latitude`, `Longitude`, `pais`...). Passo a passo e armadilhas: `../RUNBOOK.md`. Regras: sem `--executar` nada é enviado; nunca apague dados; saída sempre com TAG nova.

Observação: `munilib2.py` define os ativos de cobertura (Col. 11) e fundiário usados na amostragem; também traz referências antigas (`TRAJ`) que a rotina atual não usa.
