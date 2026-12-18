# Plano de testes — RotaCerta v1.3

> Documento elaborado com base exclusivamente em `docs/ESPECIFICACAO.md` e `entrega/01_analise_especificacao.md` (`AMB-01` a `AMB-17`), **antes** da inspeção de `app/` e `revisao_ia/`, preservando o oráculo independente baseado na especificação durante T2 e T3.

## 1. Objetivo e escopo

O objetivo deste plano é estruturar a avaliação de qualidade da **RotaCerta API v1.3** dentro de um orçamento realista de **10 horas**, priorizando os riscos de maior impacto financeiro, legal, operacional e de contrato para entregar evidências confiáveis, suíte automatizada executável contra a versão atual e corrigida e uma recomendação fundamentada de liberação (*go/no-go*).

### 1.1 Dentro do escopo

- **Regras funcionais e de negócio:** `RF01` a `RF06` e `RN01` a `RN11`, cobrindo cotação, agendamento, consulta, listagem/filtros/paginação, transição de status, disponibilidade do motorista, cálculos financeiros, validações e normalizações.
- **Contrato HTTP/JSON e tratamento de erros:** códigos `200`, `201`, `204`, `404`, `409` e `422`, envelope padrão `{"erros": [{"campo", "mensagem"}]}`, obrigatoriedade, tipagem, agregação de violações independentes e consistência entre endpoints (`AMB-03`, `AMB-06`, `AMB-08`, `AMB-16`, `AMB-17`).
- **Regras temporais e fuso horário:** cálculo de "hoje" no fuso `America/Recife` (UTC-3) via `app.relogio.agora_utc()` (`RN08`, `AMB-12`).
- **Rotas de apoio:** validação funcional de `GET /health` e `POST /api/v1/_teste/reset` e registro do risco operacional de exposição de rota destrutiva em produção (`AMB-01`).
- **Revisão crítica da suíte gerada por IA (T6):** análise estática estilo *pull request* de `revisao_ia/test_gerado_por_ia.py` (oráculo, isolamento, determinismo e asserções).
- **Integração contínua e reprodutibilidade (T7):** pipeline no GitHub Actions executando `pytest` com relatório diagnóstico de cobertura do pacote `app` e instruções de execução local no `README.md`.
- **Sessão exploratória manual (~20 min embutida em T4):** verificação direcionada via `curl`/Swagger `/docs` para comportamentos fora do caminho feliz e confirmação das evidências reproduzíveis de T5.

### 1.2 Fora do escopo (e por quê)

| Item fora do escopo | Motivo objetivo |
|---|---|
| **Performance, carga e estresse** | A especificação não define SLAs de latência ou vazão e testes de carga não cabem em 10h sem sacrificar profundidade funcional. Fica como recomendação de evolução. |
| **Segurança ofensiva completa (OWASP, *fuzzing* pesado)** | Não há autenticação, autorização ou requisitos de segurança de rede detalhados na spec. Cobrimos apenas o risco evidente de contrato/operação identificado (`POST /api/v1/_teste/reset`). |
| **Concorrência e *race conditions* em banco de dados** | O sistema armazena dados em memória (Seção 1) sem requisito de isolamento transacional. Registrado como risco arquitetural para produção em T8. |
| **Persistência entre reinicializações** | Explicitamente descartada pela Seção 1 ("reiniciar o servidor apaga tudo"). |
| **Testes unitários internos de funções em `app/`** | A banca executa a suíte contra a versão atual e contra a versão corrigida. Testar internals acoplaria os testes à implementação e violaria o oráculo caixa-preta baseado na spec. |
| **Frontend, UI e compatibilidade de navegadores** | O produto avaliado é exclusivamente uma API REST. |
| **Asserções rígidas sobre pontos abertos em `AMB-01`–`AMB-17`** | Premissas explicitamente marcadas em T1 como "sem asserção obrigatória" não geram defeito até confirmação do time, evitando falsos positivos contra a versão corrigida. |

## 2. Análise de riscos

A priorização utiliza uma matriz **Probabilidade × Impacto** em 3 níveis (**Baixa**, **Média**, **Alta**), distinguindo:

- **Riscos de defeito contra a especificação (`Spec`):** violações objetivas que originam defeitos em T5 (`DEF-XX`) e marcação `@pytest.mark.xfail` em T4.
- **Riscos de processo (`Processo`):** falhas na confiabilidade dos próprios testes (ex.: falsos verdes na suíte gerada por IA).
- **Riscos de negócio, operação ou arquitetura (`Negócio`, `Operação`, `Arquitetura`):** lacunas não especificadas ou limitações de arquitetura que **não** viram falso defeito na automação, mas fundamentam recomendações e o *go/no-go* em T8.

Todos os 17 itens da análise estática (`AMB-01` a `AMB-17`) estão rastreados na matriz abaixo:

| ID | Risco | Natureza | Probabilidade | Impacto | Prioridade | AMBs | Como será tratado |
|---|---|---|---|---|---|---|---|
| **R-01** | **Cálculo incorreto de frete mínimo e pedágio** (`RF01`, `RF02`, `RN06`, `RN07`): acréscimo de 20% aplicado sobre frete total em vez de apenas distância; desconto de 10% (`>= 1000 km`) errado na borda ou base; `round()` bancário em vez de meio para cima (`0,005 → 0,01`) ou imprecisão de `float`; arredondamento intermediário; eixos omitidos no pedágio; divergência entre cotação e agendamento. | Spec | Alta | Alta | **P0** | `AMB-15` | Oráculo manual exato (em `Decimal`, `ROUND_HALF_UP`); AVL nas fronteiras (`999.9`, `1000`, `1000.1`, valores que fecham `.xx5`); TD `carga_perigosa × distância >= 1000`; teste de paridade `RF01` × `RF02`. |
| **R-02** | **Capacidade dos veículos e compliance de carga perigosa** (`RN04`, `RN11`): aceitar peso `<= 0` ou acima da carga máxima; aceitar `carga_perigosa = true` sem `motorista_mopp = true` (risco legal e de segurança física). | Spec | Média | Alta | **P0** | `AMB-08` | AVL para os 5 tipos de veículo (`VUC`, `TOCO`, `TRUCK`, `CARRETA`, `BITREM`: `0`, `1`, `máx`, `máx+1`) e TD completa `carga_perigosa × motorista_mopp` (4 combinações). |
| **R-03** | **Exposição destrutiva de `POST /api/v1/_teste/reset` sem proteção** (`RF06`): rota sob `/api/v1` que apaga todas as viagens em memória sem autenticação ou desativação documentada em produção. | Operação | Média | Alta | **P0 (go-live)** | `AMB-01` | Validar funcionalmente retorno `204` e limpeza da listagem; registrar como recomendação crítica de bloqueio/remoção antes da liberação em produção (T8). |
| **R-04** | **Violação da máquina de estados e disponibilidade do motorista** (`RF05`, `RN09`, `RN10`): transições proibidas aceitas (cancelar `EM_TRANSITO`, sair de `ENTREGUE`/`CANCELADA`, auto-transição); `409` não disparado com CPF pontuado vs sem pontuação; viagem finalizada bloqueando novo agendamento; quebra de precedência `422` antes de `409`. | Spec | Alta | Alta | **P1** | `AMB-09`, `AMB-14` | Matriz completa de TE (`4×4` = 16 transições, incluindo auto-transições); TD de disponibilidade (`CPF × status × data_partida`); testes ortogonais de precedência `422` antes de `409` e `404` vs `422`. |
| **R-05** | **Erro de fuso horário (`America/Recife`) e janela de datas** (`RN08`, Seção 2): uso de UTC/`date.today()` em vez de UTC-3 gera erro de 1 dia entre `21:00` e `23:59` de Recife; *off-by-one* em `hoje-1`, `hoje`, `hoje+90`, `hoje+91`; `criada_em` ausente ou inválido. | Spec | Alta | Alta | **P1** | `AMB-12` | Congelar `app.relogio.agora_utc()` via fixture em horário diurno e na janela crítica `22:30` em Recife (`01:30` UTC do dia seguinte); AVL nas 4 datas de fronteira; checar `criada_em` como ISO 8601 parseável. |
| **R-06** | **Validação e normalização de placa e CPF** (`RN01`, `RN02`): aceitar CPF com DV inválido ou dígitos repetidos (`111.111.111-11`); falhar na normalização persistida (quebrando filtro `RF04` e conflito `RN10`); rejeitar placa Mercosul ou `AAA-9999`. | Spec | Alta | Alta | **P1** | `AMB-04`, `AMB-10` | PE e casos negativos inequívocos (sem impor `422` às variações de hífen sob ressalva em `AMB-04`); validar armazenamento normalizado e reutilização em `RF04` e `RN10`. |
| **R-07** | **Quebra de contrato de erro e tipagem** (Seção 2, Seção 5): retorno fora do formato `{"erros": [{"campo", "mensagem"}]}`, ausência de agregação de múltiplos `422` independentes, ou aceitação de tipos incompatíveis/`null` em obrigatórios. | Spec | Alta | Média | **P1** | `AMB-03`, `AMB-06`, `AMB-08`, `AMB-11` | Helper único de validação do envelope de erro em todo teste `404`/`409`/`422`; teste de múltiplas violações `422` simultâneas em campos independentes; casos negativos de tipagem inequívoca e domínio inválido. |
| **R-08** | **Fronteiras de distância, pedágio e campos textuais** (`RF01`, `RF02`, `RN03`, `RN05`): *off-by-one* em `distancia_km` (`0.9`, `1`, `3000`, `3000.1`, `10.25`), `pracas_pedagio` (`-1`, `0`, `50`, `51`), `motorista_nome` (`0`, `1`, `100`, `101` úteis), strings só com espaços e `origem == destino` ignorando caixa. | Spec | Média | Alta | **P1** | `AMB-05`, `AMB-14`, `AMB-15` | AVL estrita (*on-point* e *off-point*) em todos os limites explícitos e PE para `origem == destino` (incluindo diferença de maiúsculas/minúsculas). |
| **R-09** | **Paginação, ordenação e filtros na listagem** (`RF04`): cálculo incorreto de `total_paginas` (inclusive `0` quando vazio), ordenação errada ou sem desempate por `id`, filtro `placa` sem normalizar, `pagina`/`tamanho` fora da faixa sem `422`, falha na combinação `AND`. | Spec | Média | Média | **P2** | `AMB-07`, `AMB-14`, `AMB-17` | Massa sintética controlada com datas empatadas e placas variadas; AVL de `pagina` (`0`, `1`) e `tamanho` (`0`, `1`, `50`, `51`); verificação de `total_itens`, `total_paginas` e `pagina > total_paginas`. |
| **R-10** | **Efeitos colaterais e consistência de contrato entre endpoints** (`RF01`, `RF02`, `RF03`, `RF05`, `RF06`): cotação criando viagem; `PATCH /status` alterando valores financeiros ou `criada_em`; omissão de defaults no payload mínimo ou na consulta por ID (`RF03`); formato de `/health`. | Spec | Baixa | Média | **P2** | `AMB-01`, `AMB-16`, `AMB-17` | Comparar listagem antes/depois de `POST /cotacoes`; validar imutabilidade pós-`PATCH`; validar presença dos campos documentados (incluindo defaults) em `RF02`/`RF03` sem acoplar à presença de `peso_carga_kg` em `RF01`. |
| **R-11** | **Falsos verdes em testes gerados por IA** (T6): suíte em `revisao_ia/` passa hoje, mas pode validar o comportamento atual defeituoso, depender de data/ordem ou conter asserções fracas. | Processo | Alta | Média | **P2** | — | Revisão linha a linha estilo *pull request* (oráculo, isolamento, determinismo e asserções), registrando decisão (`aceitar`, `alterar` ou `remover`) e reescrevendo os casos úteis em `tests/`. |
| **R-12** | **Lacunas de negócio sobre alocação e ciclo temporal** (`RN08`, `RN09`, `RN10`): mesma `placa` para motoristas distintos na mesma data; motorista `EM_TRANSITO` de data anterior agendando hoje; transição de status sem vínculo com `data_partida`; consistência de nome/MOPP por CPF. | Negócio | Média | Média | **Monitorado (T8)** | `AMB-02`, `AMB-13` | Manter testes ortogonais (placas distintas em sucessos simultâneos e `data_partida = hoje` na máquina de estados) sem cobrar bloqueios não especificados; documentar como lacunas de produto em T8. |
| **R-13** | **Armazenamento em memória e ausência de controle de concorrência** (Seção 1): reinício apaga todos os dados e não há trava explícita contra agendamentos simultâneos. | Arquitetura | Média | Alta *(em prod)* | **Monitorado (T8)** | — | Fora do escopo de defeito funcional; destacar como risco operacional/arquitetural para produção em T8. |

### Priorização decorrente

1. **Ordem de projeto e automação:** **P0** (`R-01`, `R-02`, `R-03`) → **P1** (`R-04` a `R-08`) → **P2** (`R-09` a `R-11`).
2. **Regra de contingência de tempo:** caso surjam atrasos ou grande volume de defeitos em T4/T5, reduzir apenas a profundidade de cenários redundantes em **P2**, preservando integralmente a cobertura de **P0** e **P1**.

## 3. Abordagem

### 3.1 Níveis e tipos de teste

- **Teste de Integração / API — caixa-preta (nível principal):** executado via `TestClient` do FastAPI (em processo, sem servidor externo). Exercita roteamento, validação, regras de negócio, serialização e armazenamento em memória sem acoplamento à implementação interna de `app/`.
- **Testes de Contrato / Schema:** verificação da estrutura JSON de sucesso, valores monetários como strings com duas casas decimais (`^\d+\.\d{2}$`), materialização de padrões e envelope padrão de erro (`{"erros": [{"campo", "mensagem"}]}`).
- **Testes de Fluxo (mini-E2E de API):** encadeamentos curtos como `agendar → consultar → listar/filtrar → alterar status → validar RN10`.
- **Análise Estática:** análise da especificação (T1) e revisão técnica de `revisao_ia/test_gerado_por_ia.py` (T6).
- **Testes de Regressão Contínua:** execução automatizada da suíte no GitHub Actions a cada *push* (T7).

Testes unitários de funções internas de `app/` são intencionalmente evitados para preservar o oráculo independente e garantir compatibilidade com a versão corrigida avaliada pela banca.

### 3.2 Técnicas de projeto de casos

| Técnica | Aplicação na RotaCerta v1.3 | Regras / Endpoints |
|---|---|---|
| **Partição de Equivalência (PE)** | Classes válidas e inválidas representativas para formatos de placa, CPF, `tipo_veiculo`, `status`, `origem`/`destino` e tipagem. | `RN01`–`RN04`, `RN09`, `RF01`, `RF02`, `RF04`, `RF05` |
| **Análise de Valor-Limite (AVL — *on-point* e *off-point*)** | Valores exatos de borda e vizinhos imediatos em `peso_carga_kg` (5 veículos), `distancia_km` (`0.9/1/999.9/1000/1000.1/3000/3000.1`), `pracas_pedagio` (`-1/0/50/51`), `motorista_nome` (`0/1/100/101` úteis), `data_partida` (`hoje-1/hoje/hoje+90/hoje+91`), `pagina` (`0/1`) e `tamanho` (`0/1/50/51`). | `RN03`–`RN06`, `RN08`, `RF01`, `RF02`, `RF04` |
| **Tabela de Decisão (TD)** | Combinações completas de `carga_perigosa × motorista_mopp`, `carga_perigosa × distancia >= 1000` e `mesmo CPF × status ativo/final × mesma data/data distinta`. | `RN06`, `RN10`, `RN11` |
| **Transição de Estados (TE)** | Matriz completa `4×4` (16 combinações) do ciclo de vida da viagem, incluindo auto-transições e saídas proibidas de estados finais. | `RF05`, `RN09` |
| **Suposição de Erro (*Error Guessing*)** | Falhas clássicas de domínio: arredondamento bancário vs meio para cima, virada de dia UTC vs `America/Recife` (`21:00–23:59`), envelope nativo do framework vs contrato da spec e comparação *case-insensitive*. | `Seção 2`, `Seção 5`, `RN06`–`RN08` |

*Nota sobre pairwise:* não é adotado *pairwise* genérico porque o número de variáveis acopladas por regra é pequeno (2 a 3), permitindo Tabelas de Decisão completas sem omitir combinações críticas.

### 3.3 Testes manuais e exploratórios × automatizados

- **Automatizados (`tests/` com `pytest`):** todos os cenários determinísticos e repetíveis (cálculos financeiros, PE, AVL, TD, matriz de estados, contrato de erros, simulação de fuso horário e regressão). Todo teste que falhar devido a defeito real contra a especificação será marcado com `@pytest.mark.xfail(reason="DEF-XX: ...")`, operando com `xfail_strict = true` (definido em `pytest.ini`) para ficar verde na versão atual e acusar assim que o defeito for corrigido.
- **Manuais e exploratórios (~20 min *time-boxed*, embutidos em T4):** sessão focada via `curl`/Swagger `/docs` para inspecionar comportamentos fora do roteiro principal (ex.: JSON sintaticamente malformado, `id` não numérico/não positivo na rota, observação controlada das ambiguidades `AMB-04`, `AMB-07`, `AMB-08`, `AMB-11`) e confirmar a reprodução exata documentada em T5.

## 4. Ambiente e dados de teste

- **Stack e execução:** Python 3.11+, ambiente virtual `.venv`, dependências fixadas em `requirements.txt`, `pytest` (com `xfail_strict = true` já configurado em `pytest.ini`) e `pytest-cov` para relatório diagnóstico de cobertura do pacote `app`.
- **Cliente HTTP:** `TestClient` do FastAPI executando a aplicação em processo, sem necessidade de servidor ativo (`pytest` na raiz).
- **Ambiente de CI:** GitHub Actions em runner Ubuntu com a mesma versão mínima de Python (3.11+), instalando dependências de `requirements.txt`.
- **Determinismo temporal:** congelamento de `app.relogio.agora_utc()` via *fixture* do `pytest`, cobrindo horário diurno e a janela crítica `21:00–23:59` em `America/Recife` (`00:00–02:59` UTC do dia seguinte). Nenhum teste dependerá da data/hora real da máquina.
- **Isolamento de estado:** chamada a `POST /api/v1/_teste/reset` via *fixture* para evitar vazamento de estado entre testes, sem acoplar asserções a `id == 1` após reset (`AMB-01`). Os diretórios `app/` e `revisao_ia/` permanecem inalterados durante todo o desafio.
- **Dados de teste (sintéticos e determinísticos, sem aleatoriedade):**

| Conjunto | Estratégia |
|---|---|
| **CPFs** | Lista fixa de CPFs válidos distintos (com e sem pontuação) gerados pelo algoritmo oficial da Receita Federal, além de inválidos inequívocos (DV errado, 11 dígitos iguais, tamanho inválido, letras). |
| **Placas** | Formatos canônicos antigos (`AAA9999`, `AAA-9999`, com minúsculas/espaços) e Mercosul (`AAA9A99`), além de inválidas inequívocas. |
| **Veículos e carga** | Tabela exata dos 5 tipos de `RN04` (`VUC` a `BITREM`) com valores de fronteira de peso (`0`, `1`, `máx`, `máx+1`). |
| **Cálculos financeiros** | Combinações de distância, tipo de veículo, carga perigosa e praças escolhidas para exercitar desconto de 10%, acréscimo de 20% e casos terminados em `.xx5` (arredondamento meio para cima), com resultados esperados calculados **manualmente** a partir da spec (`Decimal`, `ROUND_HALF_UP`). |
| **Datas** | Sempre relativas à data corrente congelada no relógio simulado (`hoje-1`, `hoje`, `hoje+90`, `hoje+91`). |
| **Listagem e paginação** | Lote controlado de viagens com `data_partida` distintas e empatadas, placas e status variados para comprovar ordenação, desempate por `id`, combinação `AND` e cálculo de `total_paginas`. |

## 5. Critérios de entrada, de saída e de suspensão

### 5.1 Critérios de entrada (antes de iniciar T3/T4)

1. Ambiente `.venv` configurado e `pytest` inicial executando sem erros.
2. Diretórios `app/` e `revisao_ia/` intactos em relação ao commit original (`a389838`).
3. Análise da especificação concluída (`entrega/01_analise_especificacao.md`) com premissas documentadas (`AMB-01` a `AMB-17`).
4. Plano de testes (`entrega/02_plano_de_testes.md`) revisado e aprovado.

### 5.2 Critérios de saída do ciclo de testes (para encerrar o desafio e gerar a tag `entrega-final`)

1. 100% das regras `RF01`–`RF06` e `RN01`–`RN11` mapeadas na matriz de rastreabilidade (T3) e exercitadas na suíte ou justificadas como manuais/fora do escopo.
2. Execução de `pytest` na raiz finalizando com `0 failed` e `0 error` (aceitando apenas `passed` e `xfailed` vinculados a `DEF-XX` sob `xfail_strict = true`).
3. Todo defeito reportado em T5 reproduzido com evidência real, passos executáveis e severidade/prioridade justificadas.
4. 100% dos testes de `revisao_ia/test_gerado_por_ia.py` revisados em T6 (`aceitar`, `alterar` ou `remover`).
5. Pipeline `.github/workflows/testes.yml` verde no *push* final com relatório diagnóstico de cobertura do pacote `app`.
6. Documentação de T8 (`06_relatorio_final.md` com até 2 páginas e `07_uso_de_ia.md`) concluída e `app/`/`revisao_ia/` inalterados.

### 5.3 Critério de recomendação de liberação (*Go/No-Go* em T8)

O encerramento do ciclo de testes não se confunde com a aprovação para produção: a suíte pode concluir integralmente com sucesso e, ainda assim, recomendar **não liberar** a v1.3. Como critério mínimo para recomendação de *go-live*:

- Zero defeitos **Críticos / P0** abertos;
- Mitigação, proteção ou desativação confirmada de `POST /api/v1/_teste/reset` em produção (`R-03`/`AMB-01`).

### 5.4 Critérios de suspensão e retomada

- **Suspender** a execução automatizada caso: (a) a aplicação não importe ou não suba no `TestClient`; (b) `POST /api/v1/_teste/reset` não limpe o estado entre testes, comprometendo o isolamento; ou (c) seja encontrada inconsistência de especificação que impeça calcular o oráculo sem premissa segura.
- **Retomar** após isolar a causa, registrando defeito bloqueante ou nova premissa explícita na análise da especificação, sem silenciar falhas.

## 6. Cronograma (dentro das 10 horas) e métricas de acompanhamento

### 6.1 Cronograma (orçamento de 10 horas)

Os tempos de referência em `INSTRUCOES.md` somam exatamente **10h00 sem margem** (`15m + 1h + 1h + 1h30 + 3h + 1h30 + 45m + 30m + 30m`). Para tornar o plano realista e absorver imprevistos e validação final, realocamos 15 min de T2, 15 min de T4 e 15 min de T5 (aproveitando que a evidência bruta dos defeitos nasce durante a automação), reservando **45 min explícitos de folga**:

| Etapa | Duração | Acumulado | Marco / *Push* |
|---|---|---|---|
| Preparação do ambiente e repositório | 0h15 | 0h15 | Commit inicial (`a389838`) |
| T1 — Análise da especificação | 1h00 | 1h15 | `entrega/01_analise_especificacao.md` (`a774dcc`) |
| T2 — Estratégia e plano de testes | 0h45 | 2h00 | **Push marco ~2h** (`entrega/02_plano_de_testes.md`) |
| T3 — Projeto de casos de teste | 1h30 | 3h30 | **Push marco ~4h** (`entrega/03_casos_de_teste.md`) |
| T4 — Automação (`pytest`) + exploração manual (20 min) | 2h45 | 6h15 | **Push marco ~6h** (`tests/`) |
| T5 — Relatórios de defeitos | 1h15 | 7h30 | **Push marco ~8h** (`entrega/04_defeitos.md`) |
| T6 — Revisão dos testes gerados por IA | 0h45 | 8h15 | `entrega/05_revisao_testes_ia.md` |
| T7 — Pipeline CI + `README.md` | 0h30 | 8h45 | `.github/workflows/testes.yml` e `README.md` |
| T8 — Relatório final + Uso de IA | 0h30 | 9h15 | `entrega/06_relatorio_final.md` e `entrega/07_uso_de_ia.md` |
| **Folga / revisão final / regressão limpa / tag** | **0h45** | **10h00** | `pytest` limpo + tag `entrega-final` |

Commits pequenos e descritivos são realizados por entrega/marco, com *push* periódico (~2h) e sem reescrever o histórico (sem `--force` nem *squash*).

### 6.2 Métricas de acompanhamento

| Métrica | O que responde | Uso prático |
|---|---|---|
| **Cobertura de requisitos/regras** (`RF01`–`RF06`, `RN01`–`RN11`) | Quantas regras têm caso projetado em T3 e teste automatizado em T4? | Meta de rastreabilidade de 100% para evitar pontos cegos. |
| **Status da suíte (`passed` / `xfailed` / `failed` / `error`)** | Saúde da regressão e separação entre regras conformes e defeitos conhecidos. | Exige `0 failed` e `0 error`; todo `xfailed` vinculado a `DEF-XX`. |
| **Defeitos por severidade e prioridade de risco (`P0`/`P1`/`P2`)** | Onde se concentram as falhas e qual o impacto real na v1.3. | Fundamenta a recomendação *go/no-go* em T8. |
| **Cobertura de código do pacote `app` (`pytest-cov`)** | Quais ramos do código não foram exercitados pela suíte. | **Exclusivamente indicador diagnóstico** (sem meta percentual rígida): orienta investigação de lacunas, pois alta cobertura sem oráculo correto não prova qualidade. |
| **Aderência dos testes de IA (T6)** | Contagem de testes `aceitar` / `alterar` / `remover` por tipo de problema. | Evidencia rigor técnico na revisão de código gerado por IA. |
| ***Burn-up* por marco (~2h)** | Aderência ao orçamento de 10h ao longo das tarefas. | Aciona a regra de contingência (reduzir apenas profundidade em P2 antes de afetar P0/P1). |
