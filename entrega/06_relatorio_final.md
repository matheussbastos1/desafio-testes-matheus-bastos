# Relatório de Testes — RotaCerta API (v1.3.0)

**Para:** Gerente de Produto · **Data:** 2026-12-18 · **Autor:** Matheus Bastos

## Resumo executivo

**Recomendação: NÃO LIBERAR (`NO-GO`) a versão 1.3.0 para produção.** A avaliação contra a [especificação oficial](../docs/ESPECIFICACAO.md) (`50` casos projetados, `168` execuções automatizadas e sessão exploratória manual) alcançou `99%` de cobertura diagnóstica de linhas em `app/`, com `134 passed`, `34 xfailed`, `0 failed` e `0 errors`. Foram confirmados **17 defeitos reais** (**4 Críticos**, **9 Altos** e **4 Médios**; **12 bloqueadores de prioridade Alta**), além da exposição sem autenticação da rota destrutiva `POST /api/v1/_teste/reset` (`R-03`).

## O que foi testado e como

- **Análise prévia e estratégia:** revisão estática da especificação antes de abrir o código (`17` ambiguidades/lacunas `AMB-01`–`AMB-17`, [01_analise_especificacao.md](01_analise_especificacao.md)) e priorização por risco (`R-01`–`R-13`, [02_plano_de_testes.md](02_plano_de_testes.md)).
- **Projeto e automação caixa-preta:** `50` casos (`CT-01`–`CT-50`, [03_casos_de_teste.md](03_casos_de_teste.md)) cobrindo `100%` de `RF01`–`RF06` e `RN01`–`RN11` com Partição de Equivalência, Análise de Valor-Limite, Tabela de Decisão, Transição de Estados (`4×4`) e *Error Guessing*. `49` casos foram automatizados (`168` execuções via `TestClient`, isolamento por reset de API e relógio congelado em `app.relogio.agora_utc()`), complementados pela sessão exploratória manual `CT-46`.
- **Qualidade de testes e CI:** revisão estilo *pull request* dos `8` testes gerados por IA em `revisao_ia/test_gerado_por_ia.py` (`1 Aceitar c/ ressalvas`, `5 Alterar`, `2 Remover`, [05_revisao_testes_ia.md](05_revisao_testes_ia.md)), evidenciando falsos verdes que validavam bugs reais (`DEF-01` e `DEF-07`), e pipeline contínua em [.github/workflows/testes.yml](../.github/workflows/testes.yml).

## Defeitos encontrados por severidade

| Severidade | Quantidade | Prioridade | IDs |
|---|---:|---|---|
| **Crítica** | `4` | 4 Altas | `DEF-01`, `DEF-04`, `DEF-06`, `DEF-08` |
| **Alta** | `9` | 8 Altas, 1 Média (`DEF-13`) | `DEF-02`, `DEF-03`, `DEF-05`, `DEF-07`, `DEF-10`, `DEF-12`, `DEF-13`, `DEF-14`, `DEF-15` |
| **Média** | `4` | 3 Médias, 1 Baixa (`DEF-16`) | `DEF-09`, `DEF-11`, `DEF-16`, `DEF-17` |
| **Baixa** | `0` | — | — |
| **Total** | **`17`** | **12 Altas · 4 Médias · 1 Baixa** | `DEF-01`–`DEF-17` ([04_defeitos.md](04_defeitos.md)) |

- **Financeiro (`DEF-01`, `DEF-04`, `DEF-02`, `DEF-03`):** cobrança a maior em `100%` das cargas perigosas (`+20%` sobre a taxa fixa de carga/descarga: `R$ 16,00` a `R$ 68,00` por viagem); `BITREM` cobra `6` eixos em vez de `7` no pedágio (subfaturamento de `R$ 7,40` por praça); desconto de `10%` perdido em exatamente `1.000 km`; uso de `float`/arredondamento bancário gera divergência de centavos.
- **Compliance e operação (`DEF-06`, `DEF-05`, `DEF-07`, `DEF-10`):** carga perigosa aceita com `motorista_mopp` omitido ou `null` (risco legal e físico); peso igual à capacidade máxima rejeitado nos `5` veículos; viagens `EM_TRANSITO` podem ser canceladas e não bloqueiam o motorista na mesma data (`RN10`).
- **Estabilidade e cadastro (`DEF-08`, `DEF-12`, `DEF-13`, `DEF-14`, `DEF-15`):** `PATCH /status` com valor inválido ou minúsculo retorna `HTTP 500`; cálculo de "hoje" em UTC em vez de `America/Recife` quebra agendamentos entre `21h` e `23h59`; CPF aceita dígitos iguais (`111.111.111-11`) e rejeita `~17,4%` dos CPFs válidos (`resto 10 → 0`); placas minúsculas são rejeitadas (`DEF-13`, contorno simples pelo cliente).
- **Contrato e paginação (`DEF-09`, `DEF-11`, `DEF-16`, `DEF-17`):** `404` fora do envelope `{"erros": [...]}`; `hoje + 90` rejeitado; filtro `placa` sem normalização; `total_paginas` truncado (`0` páginas para `1`–`9` itens).

## Cobertura alcançada e o que ficou sem teste

- **Cobertura alcançada:** `100%` das `17` regras (`RF01`–`RF06`, `RN01`–`RN11`) rastreadas e **`99%`** de cobertura de linhas em `app/` (`221/222`, indicador **diagnóstico**; única linha fora é `app/relogio.py:11` pelo congelamento determinístico do relógio nos testes).
- **Ficou sem teste (fora de escopo nas 10h):** performance, carga e estresse (sem SLA na especificação); segurança ofensiva (OWASP/*fuzzing* pesado); concorrência/*race conditions* e persistência entre reinicializações (dados em memória); interface web (produto exclusivamente API REST); e asserções rígidas sobre ambiguidades abertas (`AMB-02`–`AMB-17`).

## Principais riscos remanescentes

- **`R-03` (`AMB-01` — Crítico para produção):** `POST /api/v1/_teste/reset` permanece sob `/api/v1` sem autenticação e apaga todas as viagens em memória.
- **`R-13` (Arquitetura):** armazenamento volátil em memória (reinício apaga os dados) e ausência de controle de concorrência para agendamentos simultâneos.
- **`R-12` (`AMB-02`, `AMB-04`, `AMB-08`, `AMB-10`, `AMB-13` — Negócio/Contrato):** mesma placa liberada para motoristas distintos na mesma data, transições de status sem vínculo com `data_partida` e coerções permissivas (`peso_carga_kg: true` aceito como `1`, CPF com letras sanitizado).
- **`R-11` (Processo):** risco de falsos verdes caso testes gerados por IA entrem no repositório sem revisão humana, como demonstrado em `revisao_ia/`.

## Recomendação sobre a liberação

**Veredito: `NO-GO` — Não liberar a versão 1.3.0.** Os dois critérios mínimos de *go-live* definidos em [02_plano_de_testes.md](02_plano_de_testes.md) não foram atendidos: há **4 defeitos Críticos** abertos (mais `8` bloqueadores de prioridade Alta) e a rota destrutiva `_teste/reset` continua exposta.

**Caminho objetivo para liberar uma versão `v1.3.1`:**
1. **Onda 1 (bloqueadores de *go-live*):** corrigir os `4` Críticos (`DEF-01`, `DEF-04`, `DEF-06`, `DEF-08`), remover ou bloquear `POST /api/v1/_teste/reset` fora de teste (`R-03`) e corrigir os `8` demais itens de prioridade Alta (`DEF-02`, `DEF-03`, `DEF-05`, `DEF-07`, `DEF-10`, `DEF-12`, `DEF-14`, `DEF-15`).
2. **Onda 2 (contrato e produto):** corrigir `DEF-09`, `DEF-11`, `DEF-13`, `DEF-17` e `DEF-16`, decidir as ambiguidades abertas (`AMB-02`–`AMB-13`) e planejar persistência/concorrência (`R-13`) antes de escalar em produção.
3. **Revalidação automatizada:** executar `pytest` na CI — com `xfail_strict = true`, cada defeito corrigido aparecerá como `XPASS`, guiando a remoção segura dos marcadores `@pytest.mark.xfail` sem regressões.
