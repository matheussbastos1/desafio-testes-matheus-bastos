# Projeto de Casos de Teste — RotaCerta API (v1.3)

> Documento elaborado com base exclusivamente em `docs/ESPECIFICACAO.md`, `entrega/01_analise_especificacao.md` (`AMB-01` a `AMB-17`) e `entrega/02_plano_de_testes.md` (`R-01` a `R-13`), **sem inspecionar ou alterar `app/` nem `revisao_ia/`**, preservando o oráculo independente caixa-preta baseado na especificação.

---

## 1. Visão geral, priorização e convenções

A suíte enxuta totaliza **50 casos (`CT-01` a `CT-50`)**, priorizados por risco conforme T2 e dimensionados para profundidade máxima dentro do prazo: **90% em P0/P1** e apenas **10% em P2**, com 100% de rastreabilidade sobre `RF01`–`RF06`, `RN01`–`RN11` e `AMB-01`–`AMB-17`.

| Prioridade | Quantidade | Percentual | Riscos associados | Casos (`CT-xx`) | Execução |
|---|---:|---:|---|---|---|
| **P0** | 17 | 34% | `R-01`, `R-02`, `R-03` *(go-live)* | `CT-01`–`CT-16`, `CT-18` | 17 automatizados |
| **P1** | 28 | 56% | `R-04`, `R-05`, `R-06`, `R-07`, `R-08` | `CT-19`–`CT-46` | 27 automatizados + 1 exploratório manual (`CT-46`) |
| **P2** | 5 | 10% | `R-09`, `R-10` | `CT-17`, `CT-47`–`CT-50` | 5 automatizados |
| **Total** | **50** | **100%** | `R-01`–`R-10` *(R-11 em T6; R-12/R-13 monitorados em T8)* | **`CT-01`–`CT-50`** | **49 automatizados · 1 exploratório manual** |

### 1.1 Convenções adotadas (oráculo e T4)

- **Identificadores:** `CT-01` a `CT-50`, alinhados à numeração de `AMB-01`–`AMB-17`, `R-01`–`R-13` e futuros `DEF-01+` em T5.
- **Nomenclatura `pytest` (T4):** funções em português `snake_case` (`test_*`), agrupadas por domínio:
  - `tests/test_cotacao_calculos.py` (`CT-01`–`CT-09`)
  - `tests/test_veiculos_mopp.py` (`CT-10`–`CT-16`)
  - `tests/test_estados_viagem.py` (`CT-19`–`CT-24`)
  - `tests/test_disponibilidade_motorista.py` (`CT-25`–`CT-29`)
  - `tests/test_datas_fuso.py` (`CT-30`–`CT-33`)
  - `tests/test_placa_cpf.py` (`CT-34`–`CT-38`)
  - `tests/test_validacoes_fronteiras.py` (`CT-39`–`CT-43`)
  - `tests/test_contrato_erros.py` (`CT-44`–`CT-45`)
  - `tests/test_listagem_consulta_apoio.py` (`CT-17`–`CT-18`, `CT-47`–`CT-50`)
- **Parametrização cirúrgica em T4:** nos casos com múltiplos subvalores (ex.: AVL dos 5 veículos, matriz TE `4×4`), usar `@pytest.mark.parametrize` com `pytest.param(..., marks=pytest.mark.xfail(reason="DEF-XX: ..."))` sob `xfail_strict = true` permite isolar exatamente o subcaso defeituoso sem mascarar casos irmãos que passam.
- **Envelope padrão de erro (`AMB-03`):** todo resultado esperado `404`, `409` ou `422` exige corpo JSON `{"erros": [{"campo": "<str não vazia>", "mensagem": "<str não vazia>"}]}`. O nome literal de `campo` é exigido apenas em validações de atributo único inequívoco.
- **Isolamento e determinismo (T4):** *fixture* executa `POST /api/v1/_teste/reset` antes de cada teste (sem acoplar asserções a `id == 1`, conforme `AMB-01`) e congela `app.relogio.agora_utc()` nos testes dependentes de data (`RN08`).
- **Payload base válido para agendamento (`RF02`):** sempre que omitido na coluna *Entrada* de casos focados em uma única regra, assume-se: `tipo_veiculo="VUC"`, `distancia_km=100`, `peso_carga_kg=1000`, `carga_perigosa=false`, `pracas_pedagio=0`, `placa="ABC1234"`, `motorista_nome="João Silva"`, `motorista_cpf="52998224725"`, `motorista_mopp=false`, `origem="Recife"`, `destino="Olinda"`, `data_partida=hoje` (no relógio congelado). Para `RF01`, os mesmos 5 campos de cotação.

---

## 2. Casos de teste por grupo e técnica

### G1 — Cálculos financeiros (`CT-01`–`CT-09` · P0 · `R-01`)

> **Por que essas técnicas:** regras financeiras combinam **condições booleanas acopladas** (`carga_perigosa` e `distancia >= 1000`), tratadas com **Tabela de Decisão (TD)** 2×2 completa; **fronteira de desconto** (`999.9` / `1000` / `1000.1`), tratada com **Análise de Valor-Limite (AVL)**; e falhas clássicas de precisão numérica (`.xx5` *banker's rounding*, `float` IEEE-754 e arredondamento intermediário), capturadas por **Error Guessing**. A escolha dos cenários exercita todos os 5 tipos de veículo e os 4 valores distintos de eixos (`2`, `3`, `5`, `7`).

#### Tabela de Decisão `RN06` (base de `CT-01`–`CT-04`)

| Regra | `carga_perigosa` | `distancia_km >= 1000` | Acréscimo +20% (só dist.) | Desconto -10% (frete) | Caso |
|---|---|---|---|---|---|
| R1 | `false` | `false` | Não | Não | `CT-01` |
| R2 | `true` | `false` | Sim | Não | `CT-02` |
| R3 | `false` | `true` | Não | Sim | `CT-03` |
| R4 | `true` | `true` | Sim | Sim | `CT-04` |

#### Memória de cálculo exata em `Decimal` (`ROUND_HALF_UP`)

| ID | Veículo (eixos · R$/km · taxa) | `dist` | `perig.` | `praças` | Fórmula do frete (sem arred. intermediário) | Frete bruto | `frete_minimo` | `pedagio` | `valor_total` | Erro que detecta |
|---|---|---:|---|---:|---|---:|---:|---:|---:|---|
| `CT-01` | `VUC` (2 · 2,10 · 80) | `100` | Não | `0` | `2,10 × 100 + 80` | `290,00` | `"290.00"` | `"0.00"` | `"290.00"` | Fórmula base e pedágio zero |
| `CT-02` | `TOCO` (2 · 2,80 · 120) | `100` | Sim | `1` | `2,80 × 100 × 1,20 + 120` | `456,00` | `"456.00"` | `"14.80"` | `"470.80"` | `+20%` sobre taxa fixa daria `480.00` |
| `CT-03` | `VUC` (2 · 2,10 · 80) | `1000` | Não | `2` | `(2,10 × 1000 + 80) × 0,90` | `1962,00` | `"1962.00"` | `"29.60"` | `"1991.60"` | `>` vs `>=` em `1000`; desconto no pedágio |
| `CT-04` | `TRUCK` (3 · 3,50 · 180) | `1000` | Sim | `5` | `(3,50 × 1000 × 1,20 + 180) × 0,90` | `3942,00` | `"3942.00"` | `"111.00"` | `"4053.00"` | Composição `+20%` + `-10%` + 3 eixos |
| `CT-05a` | `VUC` (2 · 2,10 · 80) | `999.9` | Não | `2` | `2,10 × 999,9 + 80` | `2179,79` | `"2179.79"` | `"29.60"` | `"2209.39"` | Desconto aplicado abaixo de `1000` |
| `CT-05b` | `VUC` (2 · 2,10 · 80) | `1000.1` | Não | `2` | `(2,10 × 1000,1 + 80) × 0,90` | `1962,189` | `"1962.19"` | `"29.60"` | `"1991.79"` | Falta de desconto acima de `1000` |
| `CT-06` | `BITREM` (7 · 6,20 · 340) | `3000` | Sim | `50` | `(6,20 × 3000 × 1,20 + 340) × 0,90` | `20394,00` | `"20394.00"` | `"2590.00"` | `"22984.00"` | Teto de distância, praças e 7 eixos |
| `CT-07` | `CARRETA` (5 · 4,90 · 260) | `1000.5` | Não | `3` | `(4,90 × 1000,5 + 260) × 0,90` | `4646,205` | `"4646.21"` | `"111.00"` | `"4757.21"` | `round()` bancário daria `"4646.20"` + 5 eixos |
| `CT-08a` | `VUC` (2 · 2,10 · 80) | `1007.5` | Não | `0` | `(2,10 × 1007,5 + 80) × 0,90` | `1976,175` | `"1976.18"` | `"0.00"` | `"1976.18"` | `float` IEEE-754 daria `"1976.17"` |
| `CT-08b` | `VUC` (2 · 2,10 · 80) | `1000.7` | Sim | `0` | `(2,10 × 1000,7 × 1,20 + 80) × 0,90` | `2341,5876` | `"2341.59"` | `"0.00"` | `"2341.59"` | Arred. intermediário (`2521.76`) daria `"2341.58"` |

#### Casos de G1

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-01` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-16` | TD (R1) | Nenhuma | `POST /api/v1/cotacoes`: `VUC`, `dist=100`, `peso=1000`, `perigosa=false`, `pracas=0` | `200`; `frete_minimo="290.00"`, `pedagio="0.00"`, `valor_total="290.00"` (strings `^\d+\.\d{2}$`). | Sim · `test_cotacao_frete_normal_sem_desconto` |
| `CT-02` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-16` | TD (R2) | Nenhuma | `POST /api/v1/cotacoes`: `TOCO`, `dist=100`, `peso=2000`, `perigosa=true`, `pracas=1` | `200`; `frete_minimo="456.00"`, `pedagio="14.80"`, `valor_total="470.80"`. | Sim · `test_cotacao_frete_carga_perigosa_sem_desconto` |
| `CT-03` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-16` | TD (R3) + AVL *(on-point)* | Nenhuma | `POST /api/v1/cotacoes`: `VUC`, `dist=1000`, `peso=1000`, `perigosa=false`, `pracas=2` | `200`; `frete_minimo="1962.00"`, `pedagio="29.60"`, `valor_total="1991.60"`. | Sim · `test_cotacao_frete_fronteira_desconto_1000km` |
| `CT-04` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-16` | TD (R4) | Nenhuma | `POST /api/v1/cotacoes`: `TRUCK`, `dist=1000`, `peso=5000`, `perigosa=true`, `pracas=5` | `200`; `frete_minimo="3942.00"`, `pedagio="111.00"`, `valor_total="4053.00"`. | Sim · `test_cotacao_frete_perigosa_com_desconto_e_eixos` |
| `CT-05` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-15, AMB-16` | AVL *(off-point e vizinho)* | Nenhuma | `POST /api/v1/cotacoes`: `VUC`, `peso=1000`, `perigosa=false`, `pracas=2` com (a) `dist=999.9` e (b) `dist=1000.1` | `200` em ambos: (a) `frete_minimo="2179.79"`, `pedagio="29.60"`, `valor_total="2209.39"`; (b) `frete_minimo="1962.19"`, `pedagio="29.60"`, `valor_total="1991.79"`. | Sim · `test_cotacao_frete_vizinhos_fronteira_1000km` |
| `CT-06` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-14, AMB-16` | AVL *(máximos)* | Nenhuma | `POST /api/v1/cotacoes`: `BITREM`, `dist=3000`, `peso=45000`, `perigosa=true`, `pracas=50` | `200`; `frete_minimo="20394.00"`, `pedagio="2590.00"`, `valor_total="22984.00"`. | Sim · `test_cotacao_frete_limites_maximos_bitrem` (`DEF-05`), `test_cotacao_pedagio_bitrem_sete_eixos` (`DEF-04`) |
| `CT-07` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-15, AMB-16` | Error Guessing | Nenhuma | `POST /api/v1/cotacoes`: `CARRETA`, `dist=1000.5`, `peso=10000`, `perigosa=false`, `pracas=3` | `200`; `frete_minimo="4646.21"` *(meio para cima)*, `pedagio="111.00"`, `valor_total="4757.21"`. | Sim · `test_cotacao_arredondamento_half_up_vs_bancario` |
| `CT-08` | `RF01, RN04, RN05, RN06, RN07` | P0 / `R-01` / `AMB-15, AMB-16` | Error Guessing | Nenhuma | `POST /api/v1/cotacoes`: `VUC`, `pracas=0`, com (a) `dist=1007.5`, `perigosa=false`; (b) `dist=1000.7`, `perigosa=true` | `200` em ambos: (a) `frete_minimo="1976.18"`, `pedagio="0.00"`, `valor_total="1976.18"`; (b) `frete_minimo="2341.59"`, `pedagio="0.00"`, `valor_total="2341.59"`. | Sim · `test_cotacao_precisao_decimal_sem_arredondamento_intermediario` |
| `CT-09` | `RF01, RF02, RN06, RN07, Seção 2` | P0 / `R-01` / `AMB-16` | PE / Contrato | Reset; relógio congelado | Mesmo cenário de `CT-07` (`CARRETA`, `dist=1000.5`, `peso=10000`, `perigosa=false`, `pracas=3`) em `POST /api/v1/cotacoes` e `POST /api/v1/viagens` (com `placa`, CPF, nome, origem, destino, `data_partida=hoje`) | Cotação `200` e agendamento `201` retornam `frete_minimo="4646.21"`, `pedagio="111.00"`, `valor_total="4757.21"` idênticos no formato string `^\d+\.\d{2}$`. | Sim · `test_paridade_financeira_cotacao_e_agendamento` |

---

### G2 — Capacidade dos veículos e compliance MOPP (`CT-10`–`CT-16` · P0 · `R-02`)

> **Por que essas técnicas:** em regras de faixa fechada por tipo de veículo (`RN04`), **AVL (*on-point* e *off-point*)** detecta erros de `<` vs `<=` e tabelas de capacidade trocadas nos 5 tipos. Para `RN11` (2 variáveis booleanas), a **Tabela de Decisão 2×2 completa** elimina lacunas de segurança e *compliance* sem necessidade de *pairwise*.

#### Tabela de Decisão `RN11` (base de `CT-13`–`CT-16`)

| Regra | `carga_perigosa` | `motorista_mopp` | Resultado esperado | Caso |
|---|---|---|---|---|
| R1 | `false` | `false` | `201` (aceito) | `CT-13` |
| R2 | `false` | `true` | `201` (aceito) | `CT-14` |
| R3 | `true` | `true` | `201` (aceito) | `CT-15` |
| R4 | `true` | `false` (ou omitido = padrão `false`) | `422` (rejeitado) | `CT-16` |

#### Casos de G2

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-10` | `RF01, RF02, RN04` | P0 / `R-02` / `AMB-08` | AVL *(inferiores)* | Reset; relógio congelado | `VUC` com `peso_carga_kg` em `0`, `-1` e `1` em `RF01` e `RF02` | `0` e `-1` → `422` no envelope padrão; `1` → `200` (`RF01`) e `201` (`RF02`). | Sim · `test_peso_carga_limites_inferiores` |
| `CT-11` | `RF01, RF02, RN04` | P0 / `R-02` / — | AVL *(on-point)* | Reset; relógio congelado | Peso igual à carga máxima nos 5 veículos: `VUC=3000`, `TOCO=6000`, `TRUCK=14000`, `CARRETA=33000`, `BITREM=45000` em `RF01` e `RF02` | `200` em `RF01` e `201` em `RF02` para os 5 tipos de veículo (em `RF02`, usar CPFs/datas distintas ou reset por parâmetro). | Sim · `test_peso_igual_a_carga_maxima_e_aceito` |
| `CT-12` | `RF01, RF02, RN04` | P0 / `R-02` / — | AVL *(off-point)* | Reset; relógio congelado | Peso `máx + 1` nos 5 veículos: `VUC=3001`, `TOCO=6001`, `TRUCK=14001`, `CARRETA=33001`, `BITREM=45001` em `RF01` e `RF02` | `422` no envelope padrão em `RF01` e `RF02` para os 5 tipos de veículo. | Sim · `test_peso_acima_da_carga_maxima_e_rejeitado` |
| `CT-13` | `RF02, RN11` | P0 / `R-02` / — | TD (R1) | Reset; relógio congelado | `POST /api/v1/viagens`: `carga_perigosa=false`, `motorista_mopp=false` | `201` com `carga_perigosa=false`, `motorista_mopp=false`, `status="AGENDADA"`. | Sim · `test_agendamento_carga_normal_sem_mopp_aceito` |
| `CT-14` | `RF02, RN11` | P0 / `R-02` / — | TD (R2) | Reset; relógio congelado | `POST /api/v1/viagens`: `carga_perigosa=false`, `motorista_mopp=true` | `201` com `carga_perigosa=false`, `motorista_mopp=true`, `status="AGENDADA"`. | Sim · `test_agendamento_carga_normal_com_mopp_aceito` |
| `CT-15` | `RF02, RN11` | P0 / `R-02` / — | TD (R3) | Reset; relógio congelado | `POST /api/v1/viagens`: `carga_perigosa=true`, `motorista_mopp=true` | `201` com `carga_perigosa=true`, `motorista_mopp=true`, `status="AGENDADA"`. | Sim · `test_agendamento_carga_perigosa_com_mopp_aceito` |
| `CT-16` | `RF02, RN11` | P0 / `R-02` / `AMB-08` | TD (R4) | Reset; relógio congelado | `POST /api/v1/viagens`: (a) `carga_perigosa=true`, `motorista_mopp=false`; (b) `carga_perigosa=true` com `motorista_mopp` omitido | `422` no envelope padrão em ambos os subcasos. | Sim · `test_agendamento_carga_perigosa_sem_mopp_rejeitado` |

---

### G3 — Rotas de apoio (`CT-17`–`CT-18` · P0 go-live / P2 func · `R-03`, `R-10`)

> **Por que essa técnica:** **Partição de Equivalência (PE)** mínima de contrato para verificar a saúde do serviço (`/health`) e o mecanismo de isolamento (`_teste/reset`) exigido pela própria suíte T4, mantendo o risco de exposição sem autenticação em produção rastreado em `R-03` para a recomendação *go/no-go* (T8).

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-17` | `RF06` | P2 / `R-10` / `AMB-01` | PE | Nenhuma | `GET /health` | `200`; `{"status": "ok", "versao": "<str não vazia>"}` *(sem acoplar formato exato de `versao`, conforme `AMB-01`)*. | Sim · `test_health_retorna_status_ok_e_versao` |
| `CT-18` | `RF06` | P0 *(go-live)* / `R-03` / `AMB-01` | PE | 1 viagem previamente agendada via `POST /api/v1/viagens` | `POST /api/v1/_teste/reset`, seguido de `GET /api/v1/viagens` | Reset retorna `204`; listagem seguinte retorna `200` com `itens=[]`, `total_itens=0`, `total_paginas=0` *(sem exigir `id == 1` após reset)*. | Sim · `test_reset_apaga_todas_as_viagens` |

---

### G4 — Máquina de estados da viagem (`CT-19`–`CT-24` · P1 · `R-04`)

> **Por que essas técnicas:** em máquinas de estados pequenas (4 estados = 16 pares possíveis), testar só o caminho feliz mascara bugs graves como cancelar viagem em trânsito ou permitir auto-transição. Aplicamos **Transição de Estados (TE) com matriz 4×4 completa** (todas as 16 células mapeadas), usando `data_partida=hoje` (`AMB-13`), e **PE** ortogonal para `404` e `422` (`AMB-09`).

#### Matriz de Transição de Estados 4×4 (16/16 células cobertas)

| De \ Para | `AGENDADA` | `EM_TRANSITO` | `ENTREGUE` | `CANCELADA` |
|---|---|---|---|---|
| **`AGENDADA`** | `409` (`CT-21`) | **`200`** (`CT-19`) | `409` (`CT-21`) | **`200`** (`CT-20`) |
| **`EM_TRANSITO`** | `409` (`CT-21`) | `409` (`CT-21`) | **`200`** (`CT-19`) | `409` (`CT-21`) |
| **`ENTREGUE`** *(final)* | `409` (`CT-22`) | `409` (`CT-22`) | `409` (`CT-22`) | `409` (`CT-22`) |
| **`CANCELADA`** *(final)* | `409` (`CT-22`) | `409` (`CT-22`) | `409` (`CT-22`) | `409` (`CT-22`) |

#### Casos de G4

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-19` | `RF05, RN09` | P1 / `R-04` / `AMB-13, AMB-17` | TE *(válidas)* | Reset; viagem criada com `data_partida=hoje` (`status="AGENDADA"`) | `PATCH /api/v1/viagens/{id}/status`: (1) `{"status": "EM_TRANSITO"}`; (2) `{"status": "ENTREGUE"}` | Ambas retornam `200` com novo status; `criada_em`, `frete_minimo`, `pedagio` e `valor_total` permanecem idênticos aos da criação. | Sim · `test_transicao_fluxo_completo_agendada_ate_entregue` |
| `CT-20` | `RF05, RN09` | P1 / `R-04` / `AMB-13` | TE *(válida)* | Reset; viagem `AGENDADA` (`data_partida=hoje`) | `PATCH /api/v1/viagens/{id}/status` com `{"status": "CANCELADA"}` | `200` com `status="CANCELADA"`. | Sim · `test_transicao_agendada_para_cancelada` |
| `CT-21` | `RF05, RN09` | P1 / `R-04` / `AMB-03, AMB-13` | TE *(5 inválidas — ativos)* | Reset; viagem no estado de origem (`data_partida=hoje`) | `PATCH /status`: `AGENDADA→AGENDADA`, `AGENDADA→ENTREGUE`, `EM_TRANSITO→AGENDADA`, `EM_TRANSITO→EM_TRANSITO`, `EM_TRANSITO→CANCELADA` | `409` no envelope padrão em todas as 5; `GET /viagens/{id}` confirma status original inalterado. | Sim · `test_transicoes_proibidas_estados_ativos_retornam_409` |
| `CT-22` | `RF05, RN09` | P1 / `R-04` / `AMB-03, AMB-13` | TE *(8 inválidas — finais)* | Reset; viagem em `ENTREGUE` e outra em `CANCELADA` | `PATCH /status` de `ENTREGUE` e de `CANCELADA` para cada um dos 4 status (`AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA`) | `409` no envelope padrão em todas as 8; `GET /viagens/{id}` confirma status final inalterado. | Sim · `test_transicoes_a_partir_de_estados_finais_retornam_409` |
| `CT-23` | `RF05` | P1 / `R-04` / `AMB-03, AMB-09` | PE | Reset | `PATCH /api/v1/viagens/999999/status` com `{"status": "EM_TRANSITO"}` *(status válido, ortogonal)* | `404` no envelope padrão. | Sim · `test_alterar_status_viagem_inexistente_retorna_404` |
| `CT-24` | `RF05` | P1 / `R-04` / `AMB-03, AMB-09, AMB-11` | PE | Reset; viagem existente `AGENDADA` | `PATCH /api/v1/viagens/{id}/status` com `{"status": "CONCLUIDA"}` *(viagem existente, ortogonal)* | `422` no envelope padrão. | Sim · `test_alterar_status_invalido_retorna_422` |

---

### G5 — Disponibilidade do motorista e precedência (`CT-25`–`CT-29` · P1 · `R-04`)

> **Por que essas técnicas:** `RN10` cruza **identidade (CPF normalizado) × estado da viagem existente × data de partida**, coberta por **Tabela de Decisão (TD)**. Completamos com **Error Guessing** para duas armadilhas recorrentes: comparar CPF bruto em vez de normalizado e checar `409` antes das validações `422`.

#### Tabela de Decisão `RN10` (base de `CT-25`–`CT-28`)

| Regra | Mesmo CPF (normalizado) | Status da viagem existente | Mesma `data_partida` | Resultado esperado | Caso |
|---|---|---|---|---|---|
| R1 | Sim *(ex.: sem pont. vs pontuado)* | `AGENDADA` ou `EM_TRANSITO` | Sim | `409` (conflito) | `CT-25` |
| R2 | Sim | `CANCELADA` ou `ENTREGUE` | Sim | `201` (liberado) | `CT-26` |
| R3 | Sim | `AGENDADA` | Não (`hoje + 1`) | `201` (aceito) | `CT-27` |
| R4 | Não *(placas distintas — `AMB-02`)* | `AGENDADA` | Sim | `201` (aceito) | `CT-28` |

#### Casos de G5

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-25` | `RF02, RN02, RN10` | P1 / `R-04` / `AMB-02, AMB-03, AMB-10` | TD (R1) + Error Guessing | Reset; viagem criada com CPF `"52998224725"` e `data_partida=hoje` | Novo `POST /api/v1/viagens` com CPF pontuado `"529.982.247-25"` na mesma data: (a) enquanto `AGENDADA`; (b) após mover primeira para `EM_TRANSITO` | `409` no envelope padrão em (a) e em (b). | Sim · `test_conflito_motorista_viagem_ativa_mesma_data_retorna_409` |
| `CT-26` | `RF02, RN10` | P1 / `R-04` / `AMB-02, AMB-13` | TD (R2) | Reset; viagem anterior com CPF `"52998224725"` e `data_partida=hoje` | Após mover anterior para (a) `CANCELADA` ou (b) `ENTREGUE` (em cenários isolados), novo `POST /api/v1/viagens` com mesmo CPF e mesma data | `201` em (a) e em (b). | Sim · `test_motorista_liberado_apos_viagem_cancelada_ou_entregue` |
| `CT-27` | `RF02, RN10` | P1 / `R-04` / `AMB-02` | TD (R3) | Reset; viagem `AGENDADA` para CPF `"52998224725"` em `hoje` | `POST /api/v1/viagens` com CPF `"52998224725"` e `data_partida = hoje + 1` | `201`. | Sim · `test_mesmo_motorista_em_datas_distintas_aceito` |
| `CT-28` | `RF02, RN10` | P1 / `R-04` / `AMB-02` | TD (R4) | Reset; viagem `AGENDADA` com CPF `"52998224725"`, placa `"ABC1234"`, `data_partida=hoje` | `POST /api/v1/viagens` com CPF `"11144477735"`, placa `"DEF5678"`, `data_partida=hoje` *(placas distintas para ortogonalidade)* | `201`. | Sim · `test_motoristas_distintos_mesma_data_aceito` |
| `CT-29` | `RF02, RN10, RN11` | P1 / `R-04` / `AMB-14` | Error Guessing | Reset; viagem `AGENDADA` com CPF `"52998224725"` e `data_partida=hoje` | `POST /api/v1/viagens` com mesmo CPF e mesma data violando: (a) `carga_perigosa=true`, `motorista_mopp=false` (`RN11`); (b) `pracas_pedagio=51` | **`422`** (não `409`) no envelope padrão em ambos os subcasos — validações precedem `RN10`. | Sim · `test_precedencia_validacao_422_antes_de_conflito_409` |

---

### G6 — Datas e fuso `America/Recife` (`CT-30`–`CT-33` · P1 · `R-05`)

> **Por que essas técnicas:** regras temporais falham por *off-by-one* nos extremos da janela (**AVL**: `hoje-1`, `hoje`, `hoje+90`, `hoje+91`) e pelo bug clássico de usar `date.today()`/UTC em vez de `America/Recife` (UTC-3), detectado com **Error Guessing** congelando `app.relogio.agora_utc()` às `01:30Z` (`22:30` do dia anterior em Recife).

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-30` | `RF02, RN08, Seção 2` | P1 / `R-05` / `AMB-12` | AVL *(on-point)* | Reset; `agora_utc()` congelado em `2026-06-15T15:00:00Z` (`12:00` Recife) | `POST /api/v1/viagens` com `data_partida` = `"2026-06-15"` (`hoje`) e `"2026-09-13"` (`hoje + 90`, CPFs distintos) | `201` em ambos; `criada_em` presente e parseável como ISO 8601. | Sim · `test_data_partida_limites_validos_hoje_e_90_dias` |
| `CT-31` | `RF02, RN08, Seção 2` | P1 / `R-05` / `AMB-12` | AVL *(off-point)* | Reset; `agora_utc()` congelado em `2026-06-15T15:00:00Z` (`12:00` Recife) | `POST /api/v1/viagens` com `data_partida` = `"2026-06-14"` (`hoje - 1`) e `"2026-09-14"` (`hoje + 91`) | `422` no envelope padrão em ambos. | Sim · `test_data_partida_fora_da_janela_rejeitada` |
| `CT-32` | `RF02, RN08, Seção 2` | P1 / `R-05` / `AMB-12` | Error Guessing *(fuso UTC-3)* | Reset; `agora_utc()` congelado em `2026-06-16T01:30:00Z` (`2026-06-15 22:30` em Recife) | `POST /api/v1/viagens` com (a) `data_partida = "2026-06-15"` (hoje em Recife; ontem em UTC); (b) `data_partida = "2026-09-14"` (`+91` em Recife; `+90` em UTC) | (a) `201`; (b) `422` no envelope padrão. | Sim · `test_data_partida_respeita_fuso_america_recife_na_virada_utc` |
| `CT-33` | `RF02, RN08, Seção 2` | P1 / `R-05` / `AMB-12` | PE | Reset; relógio congelado | `POST /api/v1/viagens` com `data_partida` em `"15/06/2026"`, `"2026-02-30"`, `"invalida"` | `422` no envelope padrão em todos. | Sim · `test_data_partida_formato_ou_calendario_invalido_rejeitado` |

---

### G7 — Validação e normalização de placa e CPF (`CT-34`–`CT-38` · P1 · `R-06`)

> **Por que essas técnicas:** formatos com regras sintáticas claras se dividem em **Partições de Equivalência (PE)** válidas e inválidas inequívocas (respeitando `AMB-04` ao não exigir `422` para hífens ambíguos em Mercosul). No CPF (`RN02`), **Error Guessing** cobre dígitos repetidos, erro isolado no 1º/2º DV e o caso especial de módulo da Receita Federal (`resto 10 → DV 0`).

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-34` | `RF02, RN01` | P1 / `R-06` / `AMB-04` | PE *(válidas)* | Reset; relógio congelado | `POST /api/v1/viagens` com `placa` em `"ABC1234"`, `"  abc-1234  "`, `"  abc1d23  "` (CPFs/datas distintos) | `201` em todos; placas persistidas normalizadas como `"ABC1234"`, `"ABC1234"`, `"ABC1D23"`. | Sim · `test_placa_valida_normalizada_antiga_e_mercosul` |
| `CT-35` | `RF02, RN01` | P1 / `R-06` / `AMB-04` | PE *(inválidas)* | Reset; relógio congelado | `POST /api/v1/viagens` com `placa` em `"ABC123"`, `"ABC12345"`, `"ABCD123"`, `"ABC12D3"`, `"1234567"`, `"ABC 1234"`, `"ABÇ1234"` | `422` no envelope padrão em todos *(sem impor `422` a hífens ambíguos sob `AMB-04`)*. | Sim · `test_placa_invalida_rejeitada` |
| `CT-36` | `RF02, RN02` | P1 / `R-06` / `AMB-10` | PE *(válidas)* | Reset; relógio congelado | `POST /api/v1/viagens` com `motorista_cpf` em `"529.982.247-25"`, `"11144477735"`, `"39053344705"` *(caso `resto 10 → 0` no 1º DV)* | `201` em todos; armazenados apenas com dígitos: `"52998224725"`, `"11144477735"`, `"39053344705"`. | Sim · `test_cpf_valido_armazenado_apenas_digitos` |
| `CT-37` | `RF02, RN02` | P1 / `R-06` / `AMB-10` | Error Guessing | Reset; relógio congelado | `POST /api/v1/viagens` com `motorista_cpf` em `"111.111.111-11"`, `"00000000000"`, `"52998224715"` *(1º DV)*, `"52998224726"` *(2º DV)*, `"39053344715"` *(erro em `resto 10 → 0`)* | `422` no envelope padrão em todos. | Sim · `test_cpf_digitos_iguais_ou_dv_invalido_rejeitado` |
| `CT-38` | `RF02, RN02` | P1 / `R-06` / `AMB-10` | PE *(inválidas)* | Reset; relógio congelado | `POST /api/v1/viagens` com `motorista_cpf` em `"5299822472"` (10 dígitos), `"529982247250"` (12 dígitos), `"529.982.247-AB"` (letras) | `422` no envelope padrão em todos. | Sim · `test_cpf_formato_ou_tamanho_invalido_rejeitado` |

---

### G8 — Fronteiras de distância, pedágio, texto e tipo de veículo (`CT-39`–`CT-43` · P1 · `R-08`)

> **Por que essas técnicas:** limites explícitos (`1..3000`, `0..50`, `1..100` úteis) exigem **AVL (*on-point* e *off-point*)** para expor *off-by-one* e validação de tamanho sem `strip()`. Domínio categórico (`tipo_veiculo`) e comparação `origem != destino` (*case-insensitive*) seguem **PE**.

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-39` | `RF01, RF02, RN05` | P1 / `R-08` / `AMB-15` | AVL *(faixa e precisão)* | Reset; relógio congelado | `distancia_km` em `0`, `0.9`, `3000.1`, `10.25`, `1.001` e em `1`, `10.5`, `3000` (`RF01` e `RF02`) | `0`, `0.9`, `3000.1`, `10.25`, `1.001` → `422`; `1`, `10.5`, `3000` → `200` (`RF01`) e `201` (`RF02`). | Sim · `test_distancia_km_limites_e_casas_decimais` |
| `CT-40` | `RF01, RF02, RN07` | P1 / `R-08` / `AMB-14` | AVL *(on/off-point)* | Reset; relógio congelado | `pracas_pedagio` em `-1`, `51`, `0`, `50` (`RF01` e `RF02`) | `-1` e `51` → `422`; `0` e `50` → `200` (`RF01`) e `201` (`RF02`). | Sim · `test_pracas_pedagio_limites` |
| `CT-41` | `RF02, RN03` | P1 / `R-08` / `AMB-05` | AVL *(tamanho útil)* | Reset; relógio congelado | `motorista_nome`: `""`, `"   "`, `"A"*101`, `"A"`, `"  A  "`, `"A"*100`, `" " + "A"*100 + " "` | `""`, `"   "`, `"A"*101` → `422`; `"A"`, `"  A  "`, `"A"*100`, `" " + "A"*100 + " "` → `201`. | Sim · `test_motorista_nome_limites_tamanho_util` |
| `CT-42` | `RF02, RN03` | P1 / `R-08` / `AMB-05` | PE | Reset; relógio congelado | `origem`/`destino`: `""` ou `"   "`; `"Recife"`/`"Recife"`; `"Recife"`/`"recife"`; `"Recife"`/`"Olinda"`; `"São Paulo"`/`"Sao Paulo"` | Vazios/espaços e pares iguais (inclusive caixa diferente) → `422`; `"Recife"`/`"Olinda"` e `"São Paulo"`/`"Sao Paulo"` → `201`. | Sim · `test_origem_e_destino_validacao_e_desigualdade` |
| `CT-43` | `RF01, RF02, RN04` | P1 / `R-08` / `AMB-11` | PE | Reset; relógio congelado | `tipo_veiculo` em `"MOTO"` e `""` em `RF01` e `RF02` | `422` no envelope padrão em ambos os endpoints. | Sim · `test_tipo_veiculo_invalido_rejeitado` |

---

### G9 — Contrato de erro, tipagem e exploração manual (`CT-44`–`CT-46` · P1 · `R-07`)

> **Por que essas técnicas:** frameworks REST frequentemente retornam o envelope nativo (`{"detail": [...]}`) em vez do contrato da spec (`{"erros": [...]}`). **PE** valida obrigatoriedade/tipagem inequívoca e **Error Guessing** checa agregação de múltiplos erros independentes (`AMB-06`). Já `CT-46` reserva a **sessão exploratória manual (~20 min em T4)** para investigar itens sob ressalva sem contaminar a suíte automatizada com falsos positivos.

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-44` | `RF01, RF02, Seção 2, Seção 5` | P1 / `R-07` / `AMB-03, AMB-08` | PE *(tipagem e obrigatórios)* | Reset; relógio congelado | Campos obrigatórios ausentes em `RF01`/`RF02`; `distancia_km="abc"`; `peso_carga_kg=100.5`; `pracas_pedagio=1.5`; `null` em obrigatório | `422` no envelope padrão `{"erros": [{"campo", "mensagem"}]}` em todos *(não vazar `detail` nativo)*. | Sim · `test_campos_obrigatorios_e_tipos_incompativeis_retornam_422` |
| `CT-45` | `RF02, RN01, RN02, RN05, Seção 5` | P1 / `R-07` / `AMB-06` | Error Guessing *(agregação)* | Reset; relógio congelado | `POST /api/v1/viagens` com tipos válidos violando simultaneamente `placa="INV"`, `motorista_cpf="11111111111"` e `distancia_km=0.5` | `422` no envelope padrão contendo **3 entradas distintas** em `erros` (uma para `placa`, uma para `motorista_cpf`, uma para `distancia_km`). | Sim · `test_multiplas_violacoes_independentes_agregadas_no_422` (`DEF-14`), `test_multiplas_violacoes_independentes_com_cpf_dv_invalido_agregadas_no_422` |
| `CT-46` | `Seção 2, Seção 5, RF01–RF05` | P1 / `R-07` / `AMB-03, AMB-04, AMB-05, AMB-07, AMB-08, AMB-11` | Error Guessing *(exploratório)* | API rodando localmente (`uvicorn`) | Sessão manual ~20 min via `curl`/Swagger `/docs`: JSON malformado, `id` não numérico/negativo na URL e ressalvas (`ABC-1D23`, `"Recife "` vs `"recife"`, `?placa=INVALIDA`, `"truck"`/`"agendada"`, `null` em opcionais) | Registrar comportamento observado com evidências reais para T5/T8; **não** gerar `xfail` sem confirmação contra a spec (evitar falsos positivos). | **Não** · executado em T4 (sondas HTTP contra `uvicorn` local) |

---

### G10 — Listagem, consulta e consistência entre endpoints (`CT-47`–`CT-50` · P2 · `R-09`, `R-10`)

> **Por que essas técnicas:** grupo deliberadamente enxuto (4 casos) combinando **PE / Fluxo** para efeito colateral e contrato (`RF01`–`RF04`) e **AVL** nos parâmetros de paginação (`pagina`, `tamanho`), garantindo cobertura integral de `RF03` e `RF04` sem redundância.

| ID | Regra (RF/RN) | Prioridade / Risco / AMB | Técnica | Pré-condições | Entrada | Resultado esperado (spec) | Automatizado / Teste previsto |
|---|---|---|---|---|---|---|---|
| `CT-47` | `RF01, RF02, RF03` | P2 / `R-10` / `AMB-01, AMB-03, AMB-16, AMB-17` | PE / Fluxo | Reset; relógio congelado | (a) `POST /api/v1/cotacoes` seguido de `GET /api/v1/viagens`; (b) `POST /api/v1/viagens` omitindo opcionais (`carga_perigosa`, `pracas_pedagio`, `motorista_mopp`); (c) `GET /api/v1/viagens/{id}`; (d) `GET /api/v1/viagens/999999` | (a) `200` com os 7 campos documentados e `total_itens=0`; (b) `201` materializando `false`/`0`/`false`, `status="AGENDADA"` e `id` inteiro crescente; (c) `200` com os mesmos dados; (d) `404` no envelope padrão. | Sim · `test_cotacao_sem_efeito_colateral_e_consulta_viagem_por_id`, `test_consulta_viagem_inexistente_retorna_404_envelope_padrao` (`DEF-09`) |
| `CT-48` | `RF04` | P2 / `R-09` / `AMB-01, AMB-07, AMB-17` | PE | Reset; relógio congelado | (a) `GET /api/v1/viagens` vazia; (b) criar 3 viagens (V1 em `hoje+2`, V2 em `hoje`, V3 em `hoje`) e listar | (a) `200`, `itens=[]`, `total_itens=0`, `total_paginas=0`; (b) ordem `[V2, V3, V1]` (`data_partida` crescente e desempate por `id` crescente), com schema completo em `itens[]`. | Sim · `test_listagem_vazia_e_ordenacao_com_desempate_por_id` |
| `CT-49` | `RF04, RN01` | P2 / `R-09` / `AMB-04, AMB-07` | PE | Reset; viagens com placas `"ABC1234"` (`AGENDADA` e `CANCELADA`) e `"DEF5678"` (`AGENDADA`) | `GET /api/v1/viagens` com: `?status=CANCELADA`; `?placa=%20%20abc-1234%20%20`; `?status=AGENDADA&placa=abc-1234`; `?placa=ZZZ9999` | Filtro por `status`, normalização de `placa` e combinação lógica `AND` retornam exatamente os itens correspondentes; placa válida sem viagens retorna `200`, `itens=[]`, `total_paginas=0`. | Sim · `test_listagem_filtros_status_placa_normalizada_e_combinacao_and`, `test_listagem_filtro_placa_normalizada` (`DEF-16`) |
| `CT-50` | `RF04` | P2 / `R-09` / `AMB-07, AMB-11, AMB-14` | AVL + PE | Reset; 5 viagens agendadas em datas distintas | (a) `?tamanho=2&pagina=1`, `2`, `3`, `4`; (b) AVL `pagina=0`, `pagina=1`, `tamanho=0`, `tamanho=1`, `tamanho=50`, `tamanho=51`; (c) `?status=DESCONHECIDO` | (a) `total_itens=5`, `total_paginas=3` (2, 2, 1 itens); `pagina=4` → `200`, `itens=[]`, mantendo totais; (b) `pagina=0`, `tamanho=0`, `tamanho=51` → `422` no envelope padrão; `1` e `50` → `200`; (c) `422` no envelope padrão. | Sim · `test_listagem_paginacao_e_limites_parametros`, `test_listagem_paginacao_total_paginas_teto` (`DEF-17`), `test_listagem_parametros_invalidos_retornam_422` |

---

## 3. Matriz de rastreabilidade (`RF01`–`RF06` e `RN01`–`RN11`)

Todas as **17 regras da especificação** (`6 RFs + 11 RNs`) possuem cobertura projetada e rastreada:

| Regra | Descrição resumida | Casos `CT-xx` | Cobertura |
|---|---|---|---|
| **RF01** | Cotar frete (`POST /api/v1/cotacoes`) | `CT-01`, `CT-02`, `CT-03`, `CT-04`, `CT-05`, `CT-06`, `CT-07`, `CT-08`, `CT-09`, `CT-10`, `CT-11`, `CT-12`, `CT-39`, `CT-40`, `CT-43`, `CT-44`, `CT-46`, `CT-47` | Coberto (100%) |
| **RF02** | Agendar viagem (`POST /api/v1/viagens`) | `CT-09`, `CT-10`, `CT-11`, `CT-12`, `CT-13`, `CT-14`, `CT-15`, `CT-16`, `CT-25`, `CT-26`, `CT-27`, `CT-28`, `CT-29`, `CT-30`, `CT-31`, `CT-32`, `CT-33`, `CT-34`, `CT-35`, `CT-36`, `CT-37`, `CT-38`, `CT-39`, `CT-40`, `CT-41`, `CT-42`, `CT-43`, `CT-44`, `CT-45`, `CT-46`, `CT-47` | Coberto (100%) |
| **RF03** | Consultar viagem (`GET /api/v1/viagens/{id}`) | `CT-46`, `CT-47` | Coberto (100%) |
| **RF04** | Listar viagens (`GET /api/v1/viagens`) | `CT-46`, `CT-48`, `CT-49`, `CT-50` | Coberto (100%) |
| **RF05** | Alterar status (`PATCH /api/v1/viagens/{id}/status`) | `CT-19`, `CT-20`, `CT-21`, `CT-22`, `CT-23`, `CT-24`, `CT-46` | Coberto (100%) |
| **RF06** | Rotas de apoio (`/health`, `/_teste/reset`) | `CT-17`, `CT-18` | Coberto (100%) |
| **RN01** | Placa (antiga, Mercosul e normalização) | `CT-34`, `CT-35`, `CT-45`, `CT-46`, `CT-49` | Coberto (100%) |
| **RN02** | CPF do motorista (DV Receita, dígitos iguais, normalização) | `CT-25`, `CT-36`, `CT-37`, `CT-38`, `CT-45` | Coberto (100%) |
| **RN03** | Nome, origem e destino | `CT-41`, `CT-42`, `CT-46` | Coberto (100%) |
| **RN04** | Tipos de veículo e capacidade (5 tipos) | `CT-01`–`CT-08`, `CT-10`, `CT-11`, `CT-12`, `CT-43` | Coberto (100%) |
| **RN05** | Distância (`1..3000`, máx. 1 casa decimal) | `CT-01`–`CT-08`, `CT-39`, `CT-45` | Coberto (100%) |
| **RN06** | Frete mínimo (`+20%`, `-10%`, meio para cima) | `CT-01`–`CT-09` | Coberto (100%) |
| **RN07** | Pedágio e valor total | `CT-01`–`CT-09`, `CT-40` | Coberto (100%) |
| **RN08** | Data de partida (`hoje..hoje+90`, `America/Recife`) | `CT-30`, `CT-31`, `CT-32`, `CT-33` | Coberto (100%) |
| **RN09** | Ciclo de vida da viagem (matriz 4×4) | `CT-19`, `CT-20`, `CT-21`, `CT-22` | Coberto (100%) |
| **RN10** | Disponibilidade do motorista e precedência `422 → 409` | `CT-25`, `CT-26`, `CT-27`, `CT-28`, `CT-29` | Coberto (100%) |
| **RN11** | Carga perigosa exige `motorista_mopp = true` | `CT-13`, `CT-14`, `CT-15`, `CT-16`, `CT-29` | Coberto (100%) |

> **Nota sobre `AMB-01`–`AMB-17`:** a rastreabilidade reversa (`AMB-xx → CT-xx`) está consolidada na coluna `Testes afetados` de `entrega/01_analise_especificacao.md`.
