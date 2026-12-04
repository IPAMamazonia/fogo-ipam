# 2_platform: colocar os dados novos na página

Esta etapa pega as pastas geradas pela etapa `1_origin` e as instala na página da Origem do fogo (`origem_fogo/app/`). Termina com a página publicada conferida. Foi escrita para quem não tem o contexto do projeto: siga na ordem.

## O que entra e o que sai

**Entrada** (definida pela `1_origin`, que informa o *TAG*, por exemplo `v3c2`). Em uma pasta raiz, para cada recorte `r0` e `r01`:

| Pasta | Conteúdo |
|---|---|
| `tabelas_v3_<TAG>_<recorte>/` | `origin_tabelas.json` (tabelas por estado, município, bioma × mês) |
| `fishnet_hex_v3_<TAG>_ano_<recorte>/` | 216 arquivos `fishnet_<UF>_<ano>.json` (27 UFs × 8 anos) e `tamanho_por_uf_ano.csv` |

Os nomes das pastas e o TAG vêm da `1_origin`. Se faltar alguma pasta, pare e volte à `1_origin`.

**Saída**: `origem_fogo/app/data/v3_r0/` e `v3_r01/` atualizados, `app/data/cuts.json` com os meses novos, textos "dados até" da Metodologia atualizados, um PR mesclado e a página publicada conferida.

Os dois recortes: `r0` (só o início do evento, 0%) e `r01` (primeiros 10%). **Instale sempre os dois.**

## Antes de começar

- Python 3 (se o instalador reclamar de um módulo ausente, como `pandas`, instale-o com `pip install pandas`).
- `git` e `gh` (GitHub CLI) autenticado no repositório `IPAMamazonia/fogo-ipam`.
- Trabalhe numa branch nova a partir do `main` atualizado:

```powershell
git fetch origin
git checkout -b claude/dados-<TAG> origin/main
```

## Passo a passo

### 1. Simular a instalação (não escreve nada)

Dentro de `origem_fogo/`:

```powershell
python tools/install_delivery.py --recorte r0  --v3 --tag <TAG> --root <PASTA_RAIZ>
python tools/install_delivery.py --recorte r01 --v3 --tag <TAG> --root <PASTA_RAIZ>
```

`--root` é a pasta que contém `tabelas_v3_...` e `fishnet_hex_v3_...`. Se omitir, o instalador usa `C:/Users/wallace.silva/Documents/fire_origin_preliminar`, que só existe no computador do Wallace.

Confira na saída:

- `tabelas: N eventos, AAAA_MM..AAAA_MM (K meses)`: o número de eventos e o intervalo de meses devem bater com o que a `1_origin` informou.
- `fishnet x tabela de estados (UF-mês): OK`: a soma das células do fishnet bate com a tabela de estados em todos os UF-mês. **Se não disser OK, não instale**: devolva à `1_origin`.
- `218 arquivos; mudam: ...`: 216 de fishnet, `origin_data.json` e `muni_bioma.json`.

### 2. Instalar os dois recortes, com `--complete`

```powershell
python tools/install_delivery.py --recorte r01 --v3 --tag <TAG> --root <PASTA_RAIZ> --write --complete
python tools/install_delivery.py --recorte r0  --v3 --tag <TAG> --root <PASTA_RAIZ> --write --complete
```

Duas regras, que já deram problema:

- **Sempre use `--complete`.** Sem ele, o instalador regrava o recorte com `status: processing`, e a página mostraria "processando" (a marca foi removida da interface, mas o `cuts.json` ficaria inconsistente).
- **Rode o `r0` por último.** O `--complete` grava como padrão o recorte da última execução. O padrão da página tem de ser `v3_r0`. Confira em `app/data/cuts.json`: `"default":"v3_r0"`.

O instalador só regrava os arquivos cujo conteúdo mudou e apaga os antigos do recorte que não existem mais na entrega.

### 3. Atualizar os textos "dados até"

Os meses e as contagens aparecem em texto fixo no `app/index.html`, na seção para desenvolvedores da aba Metodologia, nos **três idiomas** (pt, en, es). Procure por `nov/2026`, `Nov/2026` e pelos totais de eventos (por exemplo `2.330.290`):

```powershell
Select-String -Path app/index.html -Pattern 'nov/2026|Nov/2026|2\.330\.|2,330,'
```

Atualize:

- a linha da pasta `app/data/v3_r0/ e v3_r01/` (intervalo de meses, número de eventos de cada recorte, tamanho);
- a linha dos focos de calor, só se a etapa `3_hotspots` tiver atualizado os focos;
- o item "Meses provisórios" (os últimos 6 meses de origem podem mudar).

O aviso no topo da página ("Dados de ... a ...") e os seletores de ano e mês vêm do `origin_data.json` e se atualizam sozinhos; **não** edite esses.

### 4. Conferir localmente

Do diretório `origem_fogo/app/`:

```powershell
python -m http.server 8120
```

Abra `http://localhost:8120/index.html` (se o navegador mostrar dados antigos, recarregue com **Ctrl+F5**). Confira:

1. **Totais**: na aba Focos de origem, o total do ano mais recente (e de um ano antigo) é igual à soma que a `1_origin` informou.
2. **Último mês**: o último mês da série aparece nos filtros de mês, e os gráficos vão até ele.
3. **Troca de janela** (só o início / primeiros 10%): os dois recortes carregam.
4. **Aba Fishnet**: o mapa desenha células no último mês.
5. **Console do navegador** (F12): sem erros.
6. **Celular**: largura de 375 px (modo responsivo do navegador), sem rolagem horizontal nas quatro abas.
7. **Tema escuro** (botão no topo): as abas continuam legíveis.

Se algo falhar, não abra o PR. Descreva o que viu e devolva à `1_origin` ou corrija a página.

### 5. Commit, PR e merge

```powershell
git add app/data app/index.html
git commit -m "origem_fogo: dados <TAG> (meses AAAA_MM a AAAA_MM)"
git push -u origin claude/dados-<TAG>
gh pr create --repo IPAMamazonia/fogo-ipam --base main --head claude/dados-<TAG> --title "origem_fogo: dados <TAG>" --body-file corpo.md
```

No corpo do PR registre: o TAG, o intervalo de meses, o número de eventos por recorte, os totais por ano, o tamanho que entra (cerca de 57 MB por recorte em 2026) e qualquer ponto de atenção da `1_origin`.

Antes do merge confira `gh pr view <N> --json mergeStateStatus` (deve ser `CLEAN`). **O merge só acontece com o OK de quem coordena o projeto**; use merge commit (`gh pr merge <N> --merge`).

### 6. Conferir a página publicada

O merge dispara a publicação no GitHub Pages (ação *Publish GitHub Pages*). Com muitos arquivos alterados, a publicação **demora** (3 a 4 minutos quando 436 arquivos mudaram, 1 minuto quando só alguns mudam). A página só muda quando a ação termina com sucesso:

```powershell
gh run list --repo IPAMamazonia/fogo-ipam --limit 1
```

Quando aparecer `completed success`, confira, **com um parâmetro novo na URL para escapar do cache**:

```powershell
$b = 'https://ipamamazonia.github.io/fogo-ipam/origem_fogo/'
(Invoke-WebRequest "$($b)data/cuts.json?x=$(Get-Random)" -UseBasicParsing).Content
```

O `cuts.json` publicado deve ter `v3_r0` e `v3_r01` com `status: ready` e o `last` novo, e `"default":"v3_r0"`. Depois abra a página no navegador e recarregue com **Ctrl+F5**: o navegador guarda arquivos de dados em cache, e é a causa mais comum de "a página não mudou".

## Armadilhas já vividas

- **Cache do navegador**: Ctrl+F5, ou `?v=<qualquer coisa>` na URL. O mesmo vale para o `cuts.json`: o servidor local e o navegador podem servir a versão antiga.
- **Publicação demorada**: o link continua mostrando a versão antiga até a ação terminar. Não conclua que falhou antes de ver `completed success`.
- **`--complete` e a ordem dos recortes** (passo 2).
- **`--root` com caminho do computador de outra pessoa**: sempre passe `--root`.
- **Tamanho**: o GitHub recusa arquivos acima de 100 MB; hoje o maior arquivo da página tem cerca de 58 MB (`origin_data.json` e `muni_bioma.json` somam ~56 MB por recorte). Se um arquivo se aproximar disso, avise antes de abrir o PR.
- **Bioma "Sem bioma" (ND)**: poucos eventos (dezenas) caem fora dos polígonos de bioma. Entram nos totais, mas **não** aparecem como opção do filtro de bioma. É conhecido e aceito; não é erro da entrega.
- **Servidor local fora do ar**: `python -m http.server 8120` precisa rodar dentro de `origem_fogo/app/`. Se a página não carregar, reinicie.
- **Totais de meses recentes mudam**: os últimos 6 meses são provisórios. Uma atualização pode alterar números de meses já publicados; isso é esperado.
- **Salto estranho em meses novos**: se um mês novo tiver cerca de o dobro do mesmo mês do ano anterior, **pare**. Já aconteceu: as tabelas de set–nov/2026 vieram de outra rodada do pipeline (outra série de `CLUSTER_ID`). A causa é da `1_origin`, e o dado errado não deve ir para a página.

## Desfazer

Se um PR já mesclado trouxe dado errado: `git revert -m 1 <commit do merge>` numa branch nova, PR e merge. A publicação leva alguns minutos para voltar.
