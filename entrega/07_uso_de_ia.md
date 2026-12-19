# Declaração de Uso de IA — RotaCerta API (v1.3.0)

**Autor:** Matheus Bastos · **Data:** 2026-12-18

Esta declaração segue a seção 3 de [REGRAS.md](../REGRAS.md). O uso de IA foi conduzido sob governança estrita: **uma sessão isolada por tarefa**, **dois checkpoints humanos obrigatórios** (antes de criar/editar arquivos e antes de `git commit`/`git push`), **política de oráculo independente** (leitura de `app/` bloqueada em T1–T3 e de `revisao_ia/` bloqueada até T6) e registro pessoal de continuidade mantido fora do repositório Git.

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| Google Antigravity (modelos Gemini) | T1–T3 (análise, plano e casos) | Estruturação da análise estática (`AMB-01`–`AMB-17`), matriz de riscos (`R-01`–`R-13`), cronograma de 10h, 50 casos `CT-01`–`CT-50` e matriz de rastreabilidade, mantendo `app/` e `revisao_ia/` fechados. |
| Google Antigravity (modelos Gemini) | T4 (automação e exploração) | Implementação de `tests/` (9 módulos, `conftest.py` e `helpers.py`), validação inicial sem `xfail`, diagnóstico de causas raiz em `app/`, aplicação cirúrgica de `@pytest.mark.xfail` e sondas exploratórias `CT-46` contra `uvicorn`. |
| Google Antigravity (modelos Gemini) | T5 (relatórios de defeitos) | Reprodução ao vivo dos 17 defeitos (`DEF-01`–`DEF-17`), redação estruturada de `entrega/04_defeitos.md`, cálculo/prova de casos matemáticos (`DEF-03`, `DEF-14`, `DEF-15`) e auditoria dos `34` *node IDs* `xfail`. |
| Google Antigravity (modelos Gemini) | T6 (revisão de testes de IA) | Inspeção crítica estilo *pull request* de `revisao_ia/test_gerado_por_ia.py`, coleta de evidências reais de falha de isolamento/oráculo, propostas de código corrigido e checagem sintática com `ast.parse`. |
| Google Antigravity (modelos Gemini) | T7 (CI e documentação) | Criação inicial de `.github/workflows/testes.yml`, script inline de resumo em `$GITHUB_STEP_SUMMARY` e reescrita do `README.md`; posterior correção manual após inspeção da execução real no GitHub Actions (`607d02f`). |
| Google Antigravity (modelos Gemini) | T8 (relatório final e uso de IA) | Síntese executiva de `entrega/06_relatorio_final.md` (≤ 2 páginas), consolidação deste documento (`entrega/07_uso_de_ia.md`), atualização pontual do `README.md` e conferência final da seção 6.3 de `INSTRUCOES.md`. |

## Principais pedidos (prompts)

1. **Governança e sequência inicial das tarefas:**
   Definiu a execução em etapas (`T1`–`T8`) com prioridade máxima em `P0`/`P1` e cobertura enxuta em `P2` para cumprir o prazo de 10h; estabeleceu o bloqueio de leitura de `app/` durante `T1`–`T3` e de `revisao_ia/` até `T6`; instituiu o modo didático com 2 checkpoints obrigatórios por tarefa, commits pequenos sem reescrever histórico e um arquivo pessoal de continuidade fora do repositório para registrar decisões e evidências entre sessões.

2. **Prompt da Tarefa T3:**

   ```text
   Vamos executar a Tarefa T3 (Projeto de casos de teste — entrega/03_casos_de_teste.md) do desafio de Engenharia de Testes da RotaCerta API (v1.3), em desafio-engenheiro-testes.

   Contexto concluído em origin/main:
   - Commit inicial (a389838): pacote original intacto.
   - T1 (a774dcc): entrega/01_analise_especificacao.md (AMB-01 a AMB-17).
   - T2 (b185ab1): entrega/02_plano_de_testes.md (riscos R-01 a R-13; P0: R-01..R-03; P1: R-04..R-08; P2: R-09..R-11; Monitorados: R-12..R-13; pytest-cov apenas diagnóstico; sessão exploratória de ~20 min em T4; cronograma enxuto de 10h).

   Restrições obrigatórias:
   - NÃO abrir, ler ou alterar nada em app/ nem em revisao_ia/ durante a T3 (preservar o oráculo baseado exclusivamente na especificação).
   - Prazo final às 00h00: foco máximo em P0 e P1 (evitar redundância em P2).
   - Explicações didáticas concisas (ponto de vista de entrevista técnica) sobre o porquê de cada técnica e escolha.
   - Commits pequenos por marco dentro da task + push apenas no fim da task (sem --force nem squash).

   Modelo obrigatório de 2 checkpoints:

   1) Checkpoint 1 — Decisões (SEM criar ou editar arquivos ainda):
      - Leia INSTRUCOES.md (seção T3), docs/ESPECIFICACAO.md, docs/templates/ (se existir modelo para T3), entrega/01_analise_especificacao.md e entrega/02_plano_de_testes.md.
      - Apresente uma proposta concisa com:
        * Arquitetura dos grupos de casos por técnica explícita: Partição de Equivalência (PE), Análise de Valor-Limite (AVL — on-point/off-point), Tabela de Decisão (TD), Transição de Estados (TE — matriz 4x4) e Error Guessing.
        * Priorização P0/P1 -> P2 e estimativa de quantidade de casos (enxuta e forte).
        * Convenção de IDs (CT-xx) e nomes planejados de funções pytest (test_*).
        * Prévia dos cálculos financeiros escolhidos (frete mínimo, pedágio e valor total com Decimal ROUND_HALF_UP, incluindo casos .xx5 e bordas 999.9 / 1000 / 1000.1).
      - Aguarde meu OK explícito antes de escrever qualquer arquivo.

   2) Execução (após meu OK):
      - Gere entrega/03_casos_de_teste.md contendo, para cada caso: identificador (CT-xx), regra coberta (RF/RN), prioridade/risco/AMB, técnica aplicada, pré-condições, entrada, resultado esperado calculado a partir da especificação e se será automatizado (nome previsto test_*).
      - Inclua matriz de rastreabilidade simples entre RF01–RF06, RN01–RN11 e os casos CT-xx.
      - Valide os cálculos financeiros esperados de forma determinística via script Python pontual (Decimal com ROUND_HALF_UP), sem importar ou tocar em app/.
      - Atualize a coluna "Testes afetados" em entrega/01_analise_especificacao.md com os CT-xx correspondentes (sem alterar premissas nem texto aprovado de T1).

   3) Checkpoint 2 — Auditoria e Commit/Push:
      - Mostre o resumo das verificações (100% de RF01–RF06 e RN01–RN11 rastreados, cálculos conferidos, git status limpo em app/ e revisao_ia/).
      - Aguarde meu OK para fazer commits pequenos por marco + git push origin main.
      - Entregue também um registro breve (2–3 bullets) da T3 para compor entrega/07_uso_de_ia.md e, após o push, prepare a nova conversa para a T4.
   ```

3. **Prompt da Tarefa T8:**

   ```text
   Leia primeiro HANDOFF_DESAFIO.md para seguir a governança geral (Modo Didático com 2 checkpoints obrigatórios, não alterar app/ nem revisao_ia/, atualizar seções 4–6 ao finalizar) e execute a Tarefa T8 (entrega/06_relatorio_final.md em até 2 páginas + entrega/07_uso_de_ia.md + conferência final da seção 6.3 de INSTRUCOES.md + tag entrega-final) em desafio-engenheiro-testes. Pare obrigatoriamente no Checkpoint 1 antes de criar ou editar qualquer arquivo.
   ```

4. **Atualização pós-T7 (revisão da CI no GitHub Actions):**

   ```text
   Atualização pós-T7: houve um novo commit em main (607d02f — ci(t7): fixa actions oficiais por commit SHA em Node 24), já registrado em HANDOFF_DESAFIO.md (seções 4 e 6). Releia essas seções antes de gerar entrega/07_uso_de_ia.md para incluir esse achado de revisão humana.
   ```

## O que conferi, corrigi ou descartei

- **Oráculo independente (T1–T3):** mantive `app/` e `revisao_ia/` explicitamente bloqueados para leitura durante análise, plano e projeto de casos, impedindo viés de implementação.
- **T1 (`a774dcc`, `2748e04`):** revisei e auditei as `17` ambiguidades (`AMB-01`–`AMB-17`), separando violações objetivas da especificação de riscos de produto/operação; após T3, os vínculos `CT-xx` foram retroalimentados sem alterar as premissas aprovadas.
- **T2 (`b185ab1`):** validei o ranking `R-01`–`R-13`, decidi embutir a sessão exploratória de ~20 min em T4 e **reajustei o cronograma de 10h** para reservar **45 min explícitos de folga** (após identificar que os tempos de referência somavam 10h sem margem). Descartei meta percentual rígida de cobertura, adotando `pytest-cov` apenas como métrica diagnóstica. A checagem automática detectou ausência de referência literal a `RF03` no rascunho inicial, corrigida antes do commit.
- **T3 (`ad44841`):** conferi os `50` casos (`CT-01`–`CT-50`), validei os cálculos financeiros de forma independente via script Python com `Decimal` (`ROUND_HALF_UP`) sem importar `app/` e confirmei `100%` de rastreabilidade entre `RF01`–`RF06`, `RN01`–`RN11` e `CT-xx`.
- **T4 (`c83248c`, `d9defb8`, `cb1b6d0`, `b89caa4`, `9d45b85`):** aprovei a troca de `repositorio.limpar()` por `POST /api/v1/_teste/reset`, a *fixture* `autouse` congelando `app.relogio.agora_utc()`, a separação de `tests/helpers.py` e a remoção de `tests/test_exemplo.py`. A suíte foi executada **primeiro sem `xfail`** (`33` falhas reais contra a especificação) antes de aplicar `xfail` cirúrgico para `17` defeitos distintos (`DEF-01`–`DEF-17`). Separei `DEF-04` (`BITREM` 6 vs 7 eixos), `DEF-16` e `DEF-17` e troquei `CPFS_VALIDOS[2]` na massa para impedir que `DEF-15` mascarasse falhas de listagem/paginação. A sessão exploratória `CT-46` foi executada ao vivo contra `uvicorn`, preservando `app/` intacto e `revisao_ia/` fechado.
- **T5 (`636dea1`):** **corrigi a classificação inicial no Checkpoint 1** — elevei `DEF-08` (`HTTP 500 KeyError` em `PATCH /status`) para **Crítica / Alta** e `DEF-13` (`normalizar_placa` sem `.upper()`) para **Alta / Média**. Todos os `17` defeitos foram reproduzidos ao vivo contra `uvicorn` (e `DEF-12` de forma determinística via `TestClient` congelando `app.relogio.agora_utc()`), com prova matemática para `DEF-03`, `DEF-14` e `DEF-15`, separação de `AMB-01`–`AMB-17` na Seção 4 para não inflar falsos defeitos e auditoria exata dos `34/34` *node IDs* `xfail`.
- **T6 (`5d404dd`):** aprovei o placar **`1 Aceitar (c/ ressalvas) / 5 Alterar / 2 Remover`** e **decidi não alterar `tests/`** (preservando `134 passed, 34 xfailed` já auditados). Confirmei em execução real as falhas de isolamento (`assert 0 == 1` isolado), falsos verdes (`DEF-01` e `DEF-07`), uso de `mock` com CPF inválido e `except AssertionError: pass`, além de validar sintaticamente com `ast.parse` os `18` blocos Python propostos.
- **T7 (`9c4ffab`, `5105381`, `607d02f`):** aprovei job único em Python `3.13`, `set -o pipefail` (evitando falso verde com `tee`), cobertura diagnóstica sem `--cov-fail-under`, script Python publicando `$GITHUB_STEP_SUMMARY` (separando `pytest.xfail` de `skipped` reais) e `.gitignore` intacto. **Correção pós-push (`607d02f`):** a IA sugeriu inicialmente tags mutáveis em Node.js 20 (`actions/checkout@v4`, `actions/setup-python@v5`, `actions/upload-artifact@v4`). Ao inspecionar as *Annotations* no GitHub Actions, identifiquei o aviso de depreciação do Node.js 20 e atualizei todas para Node.js 24 nativo com *commit SHA pinning* verificado via `git ls-remote` (`v6.1.0`, `v6.3.0`, `v7.0.2`), mitigando risco de *supply chain*.
- **T8:** defini o corte executivo de até 2 páginas para `06_relatorio_final.md`, sanitizei diretórios locais nos *prompts* registrados aqui, atualizei o `README.md` para remover o status pendente da T8 e adotei tag leve `entrega-final` para que `git rev-parse entrega-final` retorne diretamente o hash do commit.

## Reflexão: onde a IA ajudou e onde atrapalhou

- **Onde ajudou:** acelerou fortemente a organização de tabelas, rastreabilidade, parametrização de testes em `pytest`, redação executiva e criação de scripts pontuais de auditoria (cruzamento de `node IDs`, `ast.parse`, PyYAML, checagem de links e execução simulada do resumo de CI), viabilizando profundidade técnica dentro de 10h.
- **Onde atrapalhou / exigiu intervenção crítica:**
  - *Defasagem em versões de CI e tags mutáveis:* sugeriu *actions* antigas em Node.js 20 (`@v4`/`@v5`), problema só detectado rodando o workflow de verdade no GitHub Actions e corrigido em `607d02f`.
  - *Subestimação de severidade:* propôs inicialmente classificação mais branda para `DEF-08` (`HTTP 500`) e `DEF-13` (normalização de placa), exigindo ajuste humano de impacto na T5.
  - *Risco de viés de confirmação e falsos verdes:* como a própria T6 evidenciou em `revisao_ia/test_gerado_por_ia.py` (`7/8` testes com problemas de oráculo e asserções, validando `DEF-01` e `DEF-07`), aceitar código de teste gerado por IA sem oráculo independente e revisão linha a linha gera falsa confiança.
  - *Erros sutis de cobertura e massa:* omissão pontual (`RF03` em T2) e interferência entre defeitos na massa de testes (`DEF-15` em T4) mostraram que toda saída da ferramenta precisa ser executada e auditada antes do commit.
