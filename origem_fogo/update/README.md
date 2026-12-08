# update: rotinas para atualizar a Origem do fogo

Esta pasta reúne tudo que é preciso para **atualizar os dados da aba "Origem do fogo"** quando sai um mês novo, sem depender de quem montou o método. Termos: **focos de calor** (pontos de satélite) e **eventos de fogo** (1 evento = 1 origem, contado no mês em que começou). Contagens são sempre número de eventos ou de focos de calor.

## O que muda todo mês
1. A equipe que roda o pipeline de focos publica a tabela do mês: `.../FOGO/MONITORAMENTO/fire_origin_v1/fire_events/events_AAAA_MM` (pré-requisito, não é feito aqui).
2. Você exporta os 27 estados pelo Earth Engine, baixa, gera os arquivos (fishnet e tabelas) e confere os totais (`1_origin`).
3. Instala na página, abre o PR e faz o merge com revisão humana (`2_platform`).

Como o `CLUSTER_ID` vem do mês anterior e o R do mês corrente só se firma depois, a série é **regerada inteira** a cada rodada (a geração leva minutos; o envio ao Earth Engine é a parte longa, de horas). O último mês e os 6 anteriores são **provisórios**.

## Ordem das rotinas
| Pasta | O que faz | Saída |
|---|---|---|
| `1_origin/` | exportar do Earth Engine (mbsa), baixar, gerar eventos, fishnet e tabelas, conferir totais | pastas `fishnet_hex_v3_<TAG>_ano_<r0 ou r01>/` e `tabelas_v3_<TAG>_<r0 ou r01>/` na pasta de trabalho |
| `2_platform/` | instalar na página, PR, conferência | página atualizada |
| `3_hotspots/` | focos de calor (contagem de todos os focos): ainda sem rotina nova | ver README da pasta |

Atalho para o que é de `1_origin`: `python update_month.py --mes AAAA-MM` (dry-run por padrão; `--executar` para valer). Passo a passo e armadilhas: **RUNBOOK.md**.

## Antes de começar
1. `pip install -r requirements.txt` (o `mbsa` vem do wheel da plataforma Super Accounts).
2. Copie `config.example.json` para `config.json` e preencha (`workdir`, `ee_project`).
3. Earth Engine autenticado (`earthengine authenticate`) com leitura das tabelas de focos, dos ativos IBGE, da Coleção 11 do MapBiomas e do fundiário, e escrita na pasta de destino; `mbsa` logado com a mesma identidade.
4. Os scripts de `1_origin` ficam em `origem_fogo/update/1_origin/` e usam `origem_fogo/src/aggregate.py` do mesmo repositório (`aggregate_src` no config muda o caminho).

## Regras que valem sempre
- **Nunca apague nem sobrescreva dados existentes.** As saídas usam TAG nova e os scripts recusam pasta que já existe.
- Sem `--executar`, nada é enviado nem gerado.
- Tarefas só pelo seu usuário no mbsa e no Earth Engine; não use contas de outras pessoas.
