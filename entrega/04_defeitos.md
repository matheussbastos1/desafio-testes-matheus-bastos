# Relatórios de Defeitos — RotaCerta API (v1.3.0)

> Consolidação dos **17 defeitos confirmados e reproduzidos (`DEF-01`–`DEF-17`)** contra `docs/ESPECIFICACAO.md` (fonte da verdade), seguindo o modelo `docs/templates/RELATORIO_DEFEITO.md`.
> Os diretórios `app/` e `revisao_ia/` permaneceram inalterados durante toda a investigação; todas as evidências abaixo foram obtidas diretamente de execuções reais contra a API v1.3.0 em **2026-12-18** (`uvicorn app.main:app --host 127.0.0.1 --port 8000` e, para `DEF-12`, reprodução determinística via `TestClient` congelando `app.relogio.agora_utc()`).
> Pontos abertos e riscos oriundos das ambiguidades `AMB-01`–`AMB-17` foram intencionalmente **separados na Seção 4**, sem inflar a contagem de defeitos confirmados.

---

## 1. Critérios de classificação (Severidade × Prioridade)

| Dimensão | Nível | Critério objetivo adotado |
|---|---|---|
| **Severidade** *(impacto técnico / negócio)* | **Crítica** | Erro financeiro sistemático em 100% de uma categoria operacional, quebra de *compliance* / segurança legal ou exceção não tratada (`HTTP 500`) em endpoint central. |
| | **Alta** | Erro financeiro em fronteira ou arredondamento, bloqueio de operações válidas sem contorno viável, corrupção de ciclo de vida / disponibilidade ou erro recorrente de fuso horário / validação de documento. |
| | **Média** | Quebra do contrato padrão de erro (`404`), bloqueio em borda com contorno simples, falha de filtro com contorno trivial do cliente ou metadado de paginação incorreto. |
| | **Baixa** | Cosmético ou inconveniência mínima sem violação funcional relevante *(nenhuma ocorrência entre `DEF-01`–`DEF-17`)*. |
| **Prioridade** *(urgência de correção para liberação)* | **Alta** | Bloqueador de *go-live* (alinhado aos riscos `P0`/`P1` de T2 que exigem correção imediata antes de produção). |
| | **Média** | Deve ser corrigido logo após os bloqueadores ou antes de disponibilizar o contrato para clientes externos (inclui defeitos com contorno simples, mas alto impacto de UX/integração). |
| | **Baixa** | Contorno trivial pelo consumidor sem perda de integridade de dados nem erro financeiro/legal. |

> **Por que Severidade ≠ Prioridade?** Dois casos exemplificam a distinção adotada:
> - **`DEF-13` (Alta / Média):** viola diretamente a normalização `RN01` em todas as placas com letras minúsculas (alta severidade de usabilidade/contrato), porém o cliente consegue contornar convertendo para maiúsculas antes de enviar.
> - **`DEF-16` (Média / Baixa):** quebra a normalização do filtro `placa` na listagem (`RF04`), mas não corrompe dados nem bloqueia agendamentos — o consumidor contorna enviando `?placa=ABC1234`.
> - Em sentido oposto, **`DEF-17` (Média / Média)** é de risco `P2`, mas afeta controles de paginação ao retornar `total_paginas: 0` quando há de 1 a 9 viagens (`tamanho=10`).

---

## 2. Quadro-resumo dos defeitos confirmados (`DEF-01`–`DEF-17`)

- **Total de defeitos confirmados:** **17** (`34` casos `xfail` sob `xfail_strict = true` em `tests/`).
- **Por severidade:** **4 Críticos** (`DEF-01`, `DEF-04`, `DEF-06`, `DEF-08`) · **9 Altos** (`DEF-02`, `DEF-03`, `DEF-05`, `DEF-07`, `DEF-10`, `DEF-12`, `DEF-13`, `DEF-14`, `DEF-15`) · **4 Médios** (`DEF-09`, `DEF-11`, `DEF-16`, `DEF-17`) · **0 Baixos**.
- **Por prioridade:** **12 Altas** (`DEF-01`–`DEF-08`, `DEF-10`, `DEF-12`, `DEF-14`, `DEF-15`) · **4 Médias** (`DEF-09`, `DEF-11`, `DEF-13`, `DEF-17`) · **1 Baixa** (`DEF-16`).

| ID | Título | Regra(s) | Risco (T2) | Severidade | Prioridade | Causa provável (`app/`) | Testes `xfail` |
|---|---|---|---|---|---|---|---|
| `DEF-01` | Acréscimo de 20% de carga perigosa incide sobre o frete total em vez de apenas sobre a distância | `RN06`, `RF01`, `RF02` | `R-01` (P0) | **Crítica** | **Alta** | `app/calculo.py:12-14` | 3 *(1 comb. c/ DEF-02)* |
| `DEF-02` | Desconto de 10% não é aplicado em exatamente 1.000 km (`>` em vez de `>=`) | `RN06`, `RF01`, `RF02` | `R-01` (P0) | **Alta** | **Alta** | `app/calculo.py:15` | 2 *(1 comb. c/ DEF-01)* |
| `DEF-03` | Cálculo financeiro usa `float` e `round()` bancário em vez de `Decimal` com `ROUND_HALF_UP` | `RN06`, `RF01`, `RF02` | `R-01` (P0) | **Alta** | **Alta** | `app/calculo.py:9-22` | 1 |
| `DEF-04` | Pedágio de `BITREM` cobra 6 eixos em vez dos 7 eixos especificados | `RN04`, `RN07`, `RF01`, `RF02` | `R-01` (P0) | **Crítica** | **Alta** | `app/config.py:13` | 1 |
| `DEF-05` | Peso igual à carga máxima do veículo é rejeitado com `422` (`>=` em vez de `>`) | `RN04`, `RF01`, `RF02` | `R-02` (P0) | **Alta** | **Alta** | `app/regras.py:36` | 11 |
| `DEF-06` | Carga perigosa é aceita quando `motorista_mopp` é omitido ou `null` | `RN11`, `RF02` *(efeito em `RN10`)* | `R-02` (P0) | **Crítica** | **Alta** | `app/modelos.py:29`, `app/regras.py:69` | 1 |
| `DEF-07` | Transição proibida `EM_TRANSITO → CANCELADA` é permitida (`200`) | `RN09`, `RF05` | `R-04` (P1) | **Alta** | **Alta** | `app/regras.py:10` | 1 |
| `DEF-08` | `PATCH /status` com status inexistente ou minúsculo gera HTTP `500` (`KeyError`) em vez de `422` | `RF05`, Seção 2, Seção 5 | `R-04`/`R-07` (P1) | **Crítica** | **Alta** | `app/main.py:127` | 1 |
| `DEF-09` | Respostas `404` retornam `{"detail": ...}` nativo fora do envelope `{"erros": [...]}` | Seção 2, `RF03`, `RF05` | `R-07` (P1) | **Média** | **Média** | `app/main.py:93,126` | 2 |
| `DEF-10` | Verificação de disponibilidade (`RN10`) ignora viagens em `EM_TRANSITO` | `RN10`, `RF02` | `R-04` (P1) | **Alta** | **Alta** | `app/regras.py:15` | 1 |
| `DEF-11` | `data_partida` em `hoje + 90` dias é rejeitada com `422` (`>=` em vez de `>`) | `RN08`, `RF02` | `R-05` (P1) | **Média** | **Média** | `app/regras.py:66` | 1 |
| `DEF-12` | "Hoje" é calculado em UTC em vez do fuso `America/Recife` | `RN08`, Seção 2, `RF02` | `R-05` (P1) | **Alta** | **Alta** | `app/regras.py:63` | 1 |
| `DEF-13` | `normalizar_placa` não converte letras para maiúsculas antes de validar | `RN01`, `RF02` | `R-06` (P1) | **Alta** | **Média** | `app/validacoes.py:9` | 2 |
| `DEF-14` | Validação de CPF aceita todos os 11 dígitos iguais (`111.111.111-11`, `00000000000`) | `RN02`, `RF02`, Seção 5 | `R-06` (P1) | **Alta** | **Alta** | `app/validacoes.py:27-33` | 3 |
| `DEF-15` | Cálculo do DV do CPF não converte resto `10` em `0`, rejeitando CPFs válidos | `RN02`, `RF02` | `R-06` (P1) | **Alta** | **Alta** | `app/validacoes.py:24` | 1 |
| `DEF-16` | Filtro `placa` em `GET /api/v1/viagens` não normaliza a placa informada | `RF04`, `RN01` | `R-09` (P2) | **Média** | **Baixa** | `app/main.py:108` | 2 |
| `DEF-17` | `total_paginas` usa divisão inteira truncada (`//`) em vez de teto (`ceil`) | `RF04` | `R-09` (P2) | **Média** | **Média** | `app/main.py:118` | 1 |

---

## 3. Relatórios individuais de defeitos

## DEF-01 — Acréscimo de 20% de carga perigosa incide sobre o frete total em vez de apenas sobre a distância

| Campo | Valor |
|---|---|
| Regra violada | `RN06` (itens 1–3) / `RF01` / `RF02` |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao_calculos.py::test_cotacao_frete_carga_perigosa_sem_desconto`<br>`tests/test_cotacao_calculos.py::test_cotacao_frete_perigosa_com_desconto_e_eixos` *(combinado com DEF-02)*<br>`tests/test_cotacao_calculos.py::test_cotacao_precisao_decimal_sem_arredondamento_intermediario[sem_arred_intermediario]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TOCO","distancia_km":100,"peso_carga_kg":2000,"carga_perigosa":true,"pracas_pedagio":1}'
```

O mesmo erro ocorre no agendamento (`POST /api/v1/viagens`), pois ambos reutilizam `calculo.calcular(...)`:
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TOCO","distancia_km":100,"peso_carga_kg":2000,"carga_perigosa":true,"pracas_pedagio":1,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":true,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN06`:
1. Componente de distância = `2,80 × 100 = 280,00`
2. Acréscimo de 20% **sobre o componente de distância** = `280,00 × 1,20 = 336,00`
3. Frete mínimo = `336,00 + 120,00 (carga e descarga TOCO) = "456.00"`
4. Pedágio (`TOCO`, 2 eixos, 1 praça) = `7,40 × 2 × 1 = "14.80"`
5. Valor total = `456,00 + 14,80 = "470.80"`

**Resultado obtido**
O sistema soma `carga_descarga` antes de aplicar o fator `1,20`, cobrando `20%` indevidos sobre a taxa fixa (`+ R$ 24,00` neste caso). Retorna `frete_minimo = "480.00"` e `valor_total = "494.80"` tanto em `/cotacoes` quanto em `/viagens`.

**Evidência**
```json
// POST /api/v1/cotacoes -> HTTP 200
{
  "tipo_veiculo": "TOCO",
  "distancia_km": 100.0,
  "carga_perigosa": true,
  "pracas_pedagio": 1,
  "frete_minimo": "480.00",
  "pedagio": "14.80",
  "valor_total": "494.80"
}
```
```json
// POST /api/v1/viagens -> HTTP 201 (trecho relevante)
{
  "id": 1,
  "tipo_veiculo": "TOCO",
  "carga_perigosa": true,
  "motorista_mopp": true,
  "frete_minimo": "480.00",
  "pedagio": "14.80",
  "valor_total": "494.80"
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Crítica:** erro financeiro sistemático em **100% das cotações e viagens com carga perigosa**, gerando cobrança a maior de `20%` sobre a taxa de carga e descarga em todo o catálogo (`R$ 16,00` em `VUC`, `R$ 24,00` em `TOCO`, `R$ 36,00` em `TRUCK`, `R$ 52,00` em `CARRETA` e `R$ 68,00` em `BITREM` por viagem abaixo de 1.000 km; com desconto de 10% acima de 1.000 km, `18%` da taxa fixa).
- **Prioridade Alta:** bloqueia o *go-live* (`R-01` / P0) por distorcer diretamente o preço mínimo regulatório/comercial retornado e gravado.

**Causa provável**
`app/calculo.py:12-14` — `frete = componente_km + float(tipo["carga_descarga"])` é executado antes do bloco `if carga_perigosa: frete = frete * (1 + float(config.ADICIONAL_CARGA_PERIGOSA))`, aplicando o acréscimo sobre o frete total em vez de apenas sobre `componente_km`.

---

## DEF-02 — Desconto de 10% não é aplicado em exatamente 1.000 km (`>` em vez de `>=`)

| Campo | Valor |
|---|---|
| Regra violada | `RN06` (item 4) / `RF01` / `RF02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao_calculos.py::test_cotacao_frete_fronteira_desconto_1000km`<br>`tests/test_cotacao_calculos.py::test_cotacao_frete_perigosa_com_desconto_e_eixos` *(combinado com DEF-01)* |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000`.
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":1000,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":2}'
```
Cenário combinado (`DEF-01` + `DEF-02`):
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000,"peso_carga_kg":5000,"carga_perigosa":true,"pracas_pedagio":5}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN06` item 4: *"Viagens **a partir de 1.000 km** recebem desconto de 10% sobre o frete."*
- Caso `VUC` `1000 km`: `(2,10 × 1000 + 80,00) × 0,90 = 2180,00 × 0,90 = "1962.00"`; pedágio `7,40 × 2 × 2 = "29.60"`; total `"1991.60"`.
- Caso `TRUCK` `1000 km` perigosa: `(3,50 × 1000 × 1,20 + 180,00) × 0,90 = 4380,00 × 0,90 = "3942.00"`; pedágio `7,40 × 3 × 5 = "111.00"`; total `"4053.00"`.

**Resultado obtido**
Em `distancia_km = 1000`, o desconto de 10% não é aplicado:
- `VUC` retorna `frete_minimo = "2180.00"` e `valor_total = "2209.60"` (`+ R$ 218,00` a maior).
- `TRUCK` perigosa retorna `frete_minimo = "4416.00"` e `valor_total = "4527.00"` (`+ R$ 474,00` a maior, somando o efeito de `DEF-01`).

**Evidência**
```json
// POST /api/v1/cotacoes (VUC 1000 km) -> HTTP 200
{
  "tipo_veiculo": "VUC",
  "distancia_km": 1000.0,
  "carga_perigosa": false,
  "pracas_pedagio": 2,
  "frete_minimo": "2180.00",
  "pedagio": "29.60",
  "valor_total": "2209.60"
}
```
```json
// POST /api/v1/cotacoes (TRUCK 1000 km perigosa) -> HTTP 200
{
  "tipo_veiculo": "TRUCK",
  "distancia_km": 1000.0,
  "carga_perigosa": true,
  "pracas_pedagio": 5,
  "frete_minimo": "4416.00",
  "pedagio": "111.00",
  "valor_total": "4527.00"
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** erro financeiro direto de **10% sobre todo o valor do frete** (R$ 218,00 a R$ 1.894,00+ dependendo do veículo) na fronteira redonda e altamente frequente de `1000 km` exatos.
- **Prioridade Alta:** defeito em cálculo financeiro (`R-01` / P0) com impacto comercial e quebra explícita de regra contratual.

**Causa provável**
`app/calculo.py:15` — comparação estrita `if distancia > config.DISTANCIA_DESCONTO_KM:` em vez de `>=`.

---

## DEF-03 — Cálculo financeiro usa `float` e `round()` bancário em vez de `Decimal` com `ROUND_HALF_UP`

| Campo | Valor |
|---|---|
| Regra violada | `RN06` (item 5) / `RN07` / `RF01` / `RF02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao_calculos.py::test_cotacao_precisao_decimal_sem_arredondamento_intermediario[ieee754_1976_175]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000`.
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# Caso 1: VUC 1007.5 km -> exato 1976.175
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":1007.5,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0}'

# Caso 2: TRUCK 1001.5 km -> exato 3316.725
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1001.5,"peso_carga_kg":5000,"carga_perigosa":false,"pracas_pedagio":0}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN06` item 5: *"O frete mínimo é arredondado para duas casas decimais, com arredondamento 'meio para cima' (0,005 → 0,01). Os cálculos intermediários não são arredondados."*
- `VUC`, `1007.5 km`: `(2,10 × 1007,5 + 80,00) × 0,90 = 2195,75 × 0,90 = 1976,175` → `ROUND_HALF_UP` = **`"1976.18"`**.
- `TRUCK`, `1001.5 km`: `(3,50 × 1001,5 + 180,00) × 0,90 = 3685,25 × 0,90 = 3316,725` → `ROUND_HALF_UP` = **`"3316.73"`**.

**Resultado obtido**
O sistema converte `Decimal` para `float` IEEE-754 e aplica `round(frete, 2)` (*round half to even*), arredondando para baixo em ambos os casos:
- `VUC`, `1007.5 km` retorna `frete_minimo = "1976.17"` (representação binária interna: `1976.17499999999995452526`).
- `TRUCK`, `1001.5 km` retorna `frete_minimo = "3316.72"` (representação binária interna: `3316.72499999999990905053`).

**Evidência**
```json
// POST /api/v1/cotacoes (VUC 1007.5 km) -> HTTP 200
{
  "tipo_veiculo": "VUC",
  "distancia_km": 1007.5,
  "carga_perigosa": false,
  "pracas_pedagio": 0,
  "frete_minimo": "1976.17",
  "pedagio": "0.00",
  "valor_total": "1976.17"
}
```
```json
// POST /api/v1/cotacoes (TRUCK 1001.5 km) -> HTTP 200
{
  "tipo_veiculo": "TRUCK",
  "distancia_km": 1001.5,
  "carga_perigosa": false,
  "pracas_pedagio": 0,
  "frete_minimo": "3316.72",
  "pedagio": "0.00",
  "valor_total": "3316.72"
}
```
*Nota técnica:* no caso `CARRETA 1000.5 km` (`CT-07`, exato `4646.205`), o código atual retornou `"4646.21"` apenas por acidente numérico, pois em IEEE-754 `(4.90 * 1000.5 + 260.0) * 0.90` resulta em `4646.20500000000083673513` (ligeiramente acima de `.205`). Isso reforça o risco de falsos verdes quando a bateria de testes escolhe um único exemplo `.xx5`.

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** divergência sistemática de centavos em valores monetários, capaz de gerar falha de conciliação contábil/fiscal, divergência com faturas de clientes e quebra do contrato `RN06`/`RN07`. Embora a diferença unitária seja de R$ 0,01, trata-se de erro estrutural em regra financeira crítica.
- **Prioridade Alta:** risco `R-01` (P0); exige migração integral de `calculo.py` para aritmética `Decimal` com `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`.

**Causa provável**
`app/calculo.py:9-22` — conversões explícitas `float(...)` nos parâmetros `Decimal` vindos de `config.py` e `modelos.py`, combinadas com `round(..., 2)` (arredondamento bancário binário) nas linhas 17, 20 e 22.

---

## DEF-04 — Pedágio de `BITREM` cobra 6 eixos em vez dos 7 eixos especificados

| Campo | Valor |
|---|---|
| Regra violada | `RN04` / `RN07` / `RF01` / `RF02` |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao_calculos.py::test_cotacao_pedagio_bitrem_sete_eixos` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000`.
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"BITREM","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":false,"pracas_pedagio":50}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN04`, `BITREM` possui **7 eixos**. Conforme `RN07`:
- Pedágio = `R$ 7,40 × 7 eixos × 50 praças = "2590.00"`
- Frete mínimo = `6,20 × 100 + 340,00 = "960.00"`
- Valor total = `960,00 + 2590,00 = "3550.00"`

**Resultado obtido**
O sistema cobra apenas **6 eixos** no pedágio do `BITREM` (`7,40 × 6 × 50 = "2220.00"`), resultando em `valor_total = "3180.00"` (**R$ 370,00 a menos** nesta cotação; prejuízo de **R$ 7,40 por praça** em toda viagem de `BITREM`).

**Evidência**
```json
// POST /api/v1/cotacoes -> HTTP 200
{
  "tipo_veiculo": "BITREM",
  "distancia_km": 100.0,
  "carga_perigosa": false,
  "pracas_pedagio": 50,
  "frete_minimo": "960.00",
  "pedagio": "2220.00",
  "valor_total": "3180.00"
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Crítica:** subfaturamento sistemático de **14,3%** (`1/7`) no valor do pedágio em **100% das operações de `BITREM`** com praças de pedágio (até **R$ 370,00 de prejuízo por viagem** no limite de 50 praças).
- **Prioridade Alta:** defeito financeiro em produção (`R-01` / P0) com impacto direto de receita para a transportadora.

**Causa provável**
`app/config.py:13` — o dicionário paralelo `EIXOS_PEDAGIO = {"VUC": 2, "TOCO": 2, "TRUCK": 3, "CARRETA": 5, "BITREM": 6}` duplica o atributo `eixos` de `TIPOS_VEICULO` (linha 9, onde `BITREM` está correto com `"eixos": 7`), mas diverge para `6`.

---

## DEF-05 — Peso igual à carga máxima do veículo é rejeitado com `422` (`>=` em vez de `>`)

| Campo | Valor |
|---|---|
| Regra violada | `RN04` / `RF01` / `RF02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacao_calculos.py::test_cotacao_frete_limites_maximos_bitrem`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[VUC-cotacoes]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[VUC-viagens]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[TOCO-cotacoes]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[TOCO-viagens]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[TRUCK-cotacoes]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[TRUCK-viagens]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[CARRETA-cotacoes]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[CARRETA-viagens]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[BITREM-cotacoes]`<br>`tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[BITREM-viagens]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# Cotação VUC no limite exato (3000 kg)
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":3000,"carga_perigosa":false,"pracas_pedagio":0}'

# Agendamento VUC no limite exato (3000 kg)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":3000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# Cotação BITREM no limite exato (45000 kg)
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"BITREM","distancia_km":3000,"peso_carga_kg":45000,"carga_perigosa":true,"pracas_pedagio":50}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN04`: *"O peso da carga deve ser maior que zero e **menor ou igual** à carga máxima do tipo."*
- `VUC` com `3000 kg`: `200` em `/cotacoes` e `201` em `/viagens`.
- `BITREM` com `45000 kg`: `200` em `/cotacoes`. *(O mesmo vale para `TOCO=6000`, `TRUCK=14000` e `CARRETA=33000`, todos confirmados via parametrização `pytest`.)*

**Resultado obtido**
Todos os 5 tipos de veículo rejeitam o peso exato da capacidade máxima com `HTTP 422` em `/cotacoes` e em `/viagens`, inclusive emitindo mensagem contraditória (*"Peso acima do máximo de 3000 kg"* para peso `3000`).

**Evidência**
```json
// POST /api/v1/cotacoes (VUC 3000 kg) -> HTTP 422
{
  "erros": [
    {
      "campo": "peso_carga_kg",
      "mensagem": "Peso acima do máximo de 3000 kg para VUC"
    }
  ]
}
```
```json
// POST /api/v1/viagens (VUC 3000 kg) -> HTTP 422
{
  "erros": [
    {
      "campo": "peso_carga_kg",
      "mensagem": "Peso acima do máximo de 3000 kg para VUC"
    }
  ]
}
```
```json
// POST /api/v1/cotacoes (BITREM 45000 kg) -> HTTP 422
{
  "erros": [
    {
      "campo": "peso_carga_kg",
      "mensagem": "Peso acima do máximo de 45000 kg para BITREM"
    }
  ]
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** bloqueia operações comerciais legítimas de lotação completa (carga fechada na capacidade nominal) em **todos os 5 tipos de veículo** e nos dois endpoints principais (`RF01` e `RF02`).
- **Prioridade Alta:** risco `R-02` (P0), correção trivial de 1 caractere (`>=` para `>`).

**Causa provável**
`app/regras.py:36` — `elif tipo is not None and dados.peso_carga_kg >= tipo["carga_max_kg"]:` usa `>=` em vez de `>`.

---

## DEF-06 — Carga perigosa é aceita quando `motorista_mopp` é omitido ou `null`

| Campo | Valor |
|---|---|
| Regra violada | `RN11` / `RF02` *(com efeito colateral na precedência `422 → 409` da `RN10`)* |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_veiculos_mopp.py::test_agendamento_carga_perigosa_sem_mopp_rejeitado[mopp_omitido]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# Subcaso A: motorista_mopp omitido (padrão especificado = false)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":true,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# Subcaso B: motorista_mopp=null explícito (outro CPF para não colidir com o Subcaso A)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":true,"pracas_pedagio":0,"placa":"DEF5678","motorista_nome":"João Silva","motorista_cpf":"11144477735","motorista_mopp":null,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# Subcaso C (precedência 422 -> 409): mesmo motorista já agendado + carga_perigosa=true + motorista_mopp=null
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":true,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":null,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# Controle sadio: motorista_mopp=false explícito (com reset prévio)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":true,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RF02` (`motorista_mopp`: *opcional, padrão `false`*) e `RN11` (*"Viagens com `carga_perigosa = true` exigem motorista com `motorista_mopp = true`; caso contrário, **422**."*):
- Subcaso A (`motorista_mopp` omitido) deve retornar **`422`** no envelope padrão.
- Subcaso B (`motorista_mopp: null`) deve retornar **`422`** (não persistir viagem perigosa com `motorista_mopp: false`). *(Obs.: o tratamento de `null` explícito em opcionais em geral também é citado em `AMB-08`, mas aqui o resultado efetivo grava uma viagem ilegal `carga_perigosa: true, motorista_mopp: false`.)*
- Subcaso C deve retornar **`422`** (precedência de `RN11` sobre `RN10`), e não `409`.

**Resultado obtido**
- Subcaso A (`motorista_mopp` omitido) retorna **`201 Created`** e ainda materializa `"motorista_mopp": false` junto com `"carga_perigosa": true`.
- Subcaso B (`motorista_mopp: null`) retorna **`201 Created`** com `"carga_perigosa": true` e `"motorista_mopp": false`.
- Subcaso C retorna **`409 Conflict`** em vez de `422`, quebrando a precedência explícita de `RN10`.
- Somente quando `"motorista_mopp": false` é enviado explicitamente a API retorna `422`.

**Evidência**
```json
// Subcaso A (omitido) -> HTTP 201
{
  "id": 1,
  "placa": "ABC1234",
  "motorista_cpf": "52998224725",
  "motorista_mopp": false,
  "carga_perigosa": true,
  "status": "AGENDADA",
  "frete_minimo": "348.00",
  "pedagio": "0.00",
  "valor_total": "348.00"
}
```
```json
// Subcaso B (null explícito) -> HTTP 201
{
  "id": 2,
  "placa": "DEF5678",
  "motorista_cpf": "11144477735",
  "motorista_mopp": false,
  "carga_perigosa": true,
  "status": "AGENDADA"
}
```
```json
// Subcaso C (motorista já ocupado + mopp=null) -> HTTP 409 (quebra precedência 422 -> 409)
{
  "erros": [
    {
      "campo": "motorista_cpf",
      "mensagem": "Motorista já possui viagem ativa nesta data"
    }
  ]
}
```
```json
// Controle (motorista_mopp=false explícito) -> HTTP 422
{
  "erros": [
    {
      "campo": "motorista_mopp",
      "mensagem": "Carga perigosa exige motorista com curso MOPP"
    }
  ]
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Crítica:** falha grave de ***compliance* legal e segurança física** (`R-02` / P0) — permite agendar transporte de produtos perigosos com motorista sem curso MOPP apenas omitindo um campo opcional do JSON, além de produzir estado inconsistente no banco (`carga_perigosa=true` com `motorista_mopp=false`) e mascarar a violação `422` por `409`.
- **Prioridade Alta:** bloqueador absoluto de *go-live*.

**Causa provável**
Dupla causa:
1. `app/modelos.py:29` — `motorista_mopp: Optional[bool] = None` (em vez de `bool = False` conforme `RF02`);
2. `app/regras.py:69` — `if dados.carga_perigosa and dados.motorista_mopp is False:` usa identidade estrita `is False`, que avalia como falso quando o valor é `None` (em vez de `not dados.motorista_mopp`). Em seguida, `app/main.py:73` converte `bool(None)` para `False` ao persistir.

---

## DEF-07 — Transição proibida `EM_TRANSITO → CANCELADA` é permitida (`200`)

| Campo | Valor |
|---|---|
| Regra violada | `RN09` / `RF05` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_estados_viagem.py::test_transicoes_proibidas_estados_ativos_retornam_409[em_transito_para_cancelada]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset` e uma viagem criada (`id=1`, `status="AGENDADA"`).

**Passos para reproduzir**
```bash
# 1. Criar viagem
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# 2. Avançar para EM_TRANSITO (permitido)
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status \
  -H "Content-Type: application/json" \
  -d '{"status":"EM_TRANSITO"}'

# 3. Tentar cancelar viagem em trânsito (proibido por RN09)
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status \
  -H "Content-Type: application/json" \
  -d '{"status":"CANCELADA"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN09`: *"Só viagens `AGENDADA` podem ser canceladas. (...) Qualquer outra transição, inclusive para o mesmo status, é rejeitada com 409."*
O passo 3 deve retornar **`409 Conflict`** no envelope `{"erros": [{"campo": ..., "mensagem": ...}]}` e manter `status = "EM_TRANSITO"`.

**Resultado obtido**
O passo 3 retorna **`200 OK`** e transita a viagem irreversivelmente para `"CANCELADA"` (estado final), liberando também o motorista indevidamente na `RN10`.

**Evidência**
```json
// Passo 2: PATCH /api/v1/viagens/1/status {"status":"EM_TRANSITO"} -> HTTP 200
{
  "id": 1,
  "status": "EM_TRANSITO",
  "data_partida": "2026-12-18",
  "frete_minimo": "290.00",
  "pedagio": "0.00",
  "valor_total": "290.00"
}
```
```json
// Passo 3: PATCH /api/v1/viagens/1/status {"status":"CANCELADA"} -> HTTP 200
{
  "id": 1,
  "status": "CANCELADA",
  "data_partida": "2026-12-18",
  "frete_minimo": "290.00",
  "pedagio": "0.00",
  "valor_total": "290.00"
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** corrompe a integridade operacional do ciclo de vida da carga ao permitir cancelar uma viagem com caminhão já em rodovia; como `CANCELADA` é estado final, impede o registro posterior de `ENTREGUE` e mascara faturamento/rastreamento (além de liberar o motorista para novo agendamento na mesma data).
- **Prioridade Alta:** violação explícita da máquina de estados (`R-04` / P1), correção pontual (remover `StatusViagem.CANCELADA` do conjunto de destinos de `EM_TRANSITO`).

**Causa provável**
`app/regras.py:10` — `StatusViagem.EM_TRANSITO: {StatusViagem.ENTREGUE, StatusViagem.CANCELADA}` inclui indevidamente `StatusViagem.CANCELADA`.

---

## DEF-08 — `PATCH /status` com status inexistente ou minúsculo gera HTTP `500` (`KeyError`) em vez de `422`

| Campo | Valor |
|---|---|
| Regra violada | `RF05` / Seção 2 / Seção 5 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_estados_viagem.py::test_alterar_status_invalido_retorna_422` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo e uma viagem existente (`id=1`, `status="AGENDADA"`).

**Passos para reproduzir**
```bash
# Status inexistente
curl -i -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status \
  -H "Content-Type: application/json" \
  -d '{"status":"CONCLUIDA"}'

# Variação em minúsculas (relacionada a AMB-11)
curl -i -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status \
  -H "Content-Type: application/json" \
  -d '{"status":"em_transito"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RF05`: *"**422** quando o status informado não existe"*, no formato padrão `{"erros": [{"campo": "status", "mensagem": "<texto>"}]}` (Seção 2).

**Resultado obtido**
Ambas as requisições lançam exceção não tratada `KeyError` no servidor e respondem **`HTTP 500 Internal Server Error`** em texto puro (`"Internal Server Error"`), fora do formato JSON e poluindo logs de alerta de erro de servidor.

**Evidência**
```text
PATCH /api/v1/viagens/1/status {"status":"CONCLUIDA"} -> HTTP 500
Body: Internal Server Error

PATCH /api/v1/viagens/1/status {"status":"em_transito"} -> HTTP 500
Body: Internal Server Error
```
Trecho real do `stderr` do `uvicorn`:
```text
  File "c:\Users\Eduardo\V-Lab\desafio-engenheiro-testes\app\main.py", line 127, in alterar_status
    novo = StatusViagem[entrada.status]
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^
  File "C:\Python313\Lib\enum.py", line 793, in __getitem__
    return cls._member_map_[name]
           ~~~~~~~~~~~~~~~~^^^^^^
KeyError: 'CONCLUIDA'
...
  File "c:\Users\Eduardo\V-Lab\desafio-engenheiro-testes\app\main.py", line 127, in alterar_status
    novo = StatusViagem[entrada.status]
           ~~~~~~~~~~~~^^^^^^^^^^^^^^^^
  File "C:\Python313\Lib\enum.py", line 793, in __getitem__
    return cls._member_map_[name]
           ~~~~~~~~~~~~~~~~^^^^^^
KeyError: 'em_transito'
```

**Justificativa da severidade e da prioridade**
- **Severidade Crítica:** falha não tratada no servidor (**HTTP `500`**) causada por entrada simples do usuário em endpoint central de acompanhamento (`RF05`), quebrando o contrato JSON da API e gerando ruído severo de indisponibilidade/erros 5xx em monitoramento de produção.
- **Prioridade Alta:** qualquer entrada inválida ou em caixa diferente derruba a requisição com `500`; exige correção imediata antes da liberação (tipar `StatusEntrada.status` como `StatusViagem` ou capturar `KeyError` retornando `422` no envelope padrão).

**Causa provável**
`app/modelos.py:36` (`status: str` sem validação contra `StatusViagem`) e `app/main.py:127` (`novo = StatusViagem[entrada.status]` sem tratamento de exceção `KeyError`).

---

## DEF-09 — Respostas `404` retornam `{"detail": ...}` nativo fora do envelope `{"erros": [...]}`

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 (*Formato padrão de erro*) / `RF03` / `RF05` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_consulta_apoio.py::test_consulta_viagem_inexistente_retorna_404_envelope_padrao`<br>`tests/test_estados_viagem.py::test_alterar_status_viagem_inexistente_retorna_404` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000`.
- Estado limpo (não existe viagem com `id=999999`).

**Passos para reproduzir**
```bash
# RF03: consulta por ID inexistente
curl -s -X GET http://127.0.0.1:8000/api/v1/viagens/999999

# RF05: alteração de status de viagem inexistente (com status válido)
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/999999/status \
  -H "Content-Type: application/json" \
  -d '{"status":"EM_TRANSITO"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme Seção 2: *"Toda resposta **404**, 409 ou 422 tem o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`."*

**Resultado obtido**
Ambos os endpoints retornam o formato padrão do FastAPI (`{"detail": "Viagem não encontrada"}`), sem a chave `"erros"`.

**Evidência**
```json
// GET /api/v1/viagens/999999 -> HTTP 404
{
  "detail": "Viagem não encontrada"
}
```
```json
// PATCH /api/v1/viagens/999999/status -> HTTP 404
{
  "detail": "Viagem não encontrada"
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Média:** não corrompe dados nem altera o status HTTP `404`, mas quebra o contrato padronizado de erro exigido pela Seção 2 — clientes que fazem *parsing* uniforme de `resp["erros"]` em respostas `404/409/422` sofrerão `KeyError`/`TypeError`.
- **Prioridade Média:** correção simples e localizada (registrar *exception handler* para `HTTPException` ou retornar `JSONResponse` com `_erros_422`-like); pode entrar logo após os bloqueadores críticos e altos.

**Causa provável**
`app/main.py:93` (`obter_viagem`) e `app/main.py:126` (`alterar_status`) lançam `HTTPException(status_code=404, detail="Viagem não encontrada")` sem *exception handler* customizado que converta `HTTPException` para `{"erros": [...]}`.

---

## DEF-10 — Verificação de disponibilidade (`RN10`) ignora viagens em `EM_TRANSITO`

| Campo | Valor |
|---|---|
| Regra violada | `RN10` / `RF02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_disponibilidade_motorista.py::test_conflito_motorista_viagem_ativa_mesma_data_retorna_409[existente_em_transito]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# 1. Agendar primeira viagem para CPF 52998224725 na data de hoje
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# 2. Colocar a viagem em trânsito
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status \
  -H "Content-Type: application/json" \
  -d '{"status":"EM_TRANSITO"}'

# 3. Agendar segunda viagem para o MESMO motorista (agora com pontuação) na MESMA data
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"DEF5678","motorista_nome":"João Silva","motorista_cpf":"529.982.247-25","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN10`: *"Um motorista (identificado pelo CPF) não pode ter mais de uma viagem **ativa** (`AGENDADA` ou `EM_TRANSITO`) com a mesma data de partida. Uma tentativa de agendamento que viole essa regra recebe **409**."*
O passo 3 deve retornar **`409 Conflict`**.

**Resultado obtido**
O passo 3 retorna **`201 Created`**, duplicando o motorista em duas viagens ativas simultâneas (`id=1` em `EM_TRANSITO` e `id=2` em `AGENDADA`, totalizando `2` viagens na mesma data para o CPF `52998224725`).

**Evidência**
```json
// Passo 2 -> HTTP 200 (viagem 1 ativa em EM_TRANSITO)
{ "id": 1, "placa": "ABC1234", "motorista_cpf": "52998224725", "data_partida": "2026-12-18", "status": "EM_TRANSITO" }

// Passo 3 -> HTTP 201 (deveria ser 409)
{
  "id": 2,
  "placa": "DEF5678",
  "motorista_nome": "João Silva",
  "motorista_cpf": "52998224725",
  "data_partida": "2026-12-18",
  "status": "AGENDADA"
}
// GET /api/v1/viagens confirma total_itens = 2 para o mesmo CPF/data
```

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** permite dupla alocação física do mesmo motorista em viagens simultâneas assim que a primeira sai para a estrada (estado exatamente onde o motorista está comprovadamente ocupado!).
- **Prioridade Alta:** violação central de integridade de agenda (`R-04` / P1), correção de uma única linha adicionando `StatusViagem.EM_TRANSITO` em `STATUS_ATIVOS`.

**Causa provável**
`app/regras.py:15` — `STATUS_ATIVOS = {StatusViagem.AGENDADA}` omite `StatusViagem.EM_TRANSITO`.

---

## DEF-11 — `data_partida` em `hoje + 90` dias é rejeitada com `422` (`>=` em vez de `>`)

| Campo | Valor |
|---|---|
| Regra violada | `RN08` / `RF02` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_datas_fuso.py::test_data_partida_limites_validos_hoje_e_90_dias[hoje_mais_90]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` em `2026-12-18` (logo `hoje + 90 dias = 2027-03-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2027-03-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN08`: *"Não pode ser anterior a hoje (...) e deve estar a no máximo 90 dias de hoje, **inclusive**."*
Deve retornar **`201 Created`**.

**Resultado obtido**
Retorna **`422 Unprocessable Entity`** rejeitando o 90º dia exato da janela permitida.

**Evidência**
```json
// POST /api/v1/viagens (2026-12-18 + 90 dias = 2027-03-18) -> HTTP 422
{
  "erros": [
    {
      "campo": "data_partida",
      "mensagem": "A partida deve ocorrer em até 90 dias"
    }
  ]
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Média:** erro *off-by-one* na borda superior da janela de agendamento — reduz o horizonte de 90 para 89 dias e exibe mensagem contraditória (*"em até 90 dias"*). O cliente consegue contornar agendando para `hoje + 89` ou no dia seguinte.
- **Prioridade Média:** risco `R-05` (P1), porém de baixo impacto operacional diário e fácil correção (`>=` para `>`).

**Causa provável**
`app/regras.py:66` — `elif (dados.data_partida - hoje).days >= config.JANELA_AGENDAMENTO_DIAS:` usa `>=` em vez de `>`.

---

## DEF-12 — "Hoje" é calculado em UTC em vez do fuso `America/Recife`

| Campo | Valor |
|---|---|
| Regra violada | `RN08` / Seção 2 (*Fuso horário de referência*) / `RF02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_datas_fuso.py::test_data_partida_respeita_fuso_america_recife_na_virada_utc[hoje_em_recife_ontem_em_utc]` |

**Pré-condições**
- Relógio da aplicação (`app.relogio.agora_utc()`) congelado em `2026-06-16T01:30:00+00:00` (equivalente a `2026-06-15 22:30:00-03:00` em `America/Recife`).

**Passos para reproduzir**
Execução determinística independente da hora do sistema (a qualquer hora do dia):
```bash
pytest tests/test_datas_fuso.py -k "hoje_em_recife_ontem_em_utc" -v --runxfail
```
Ou snippet direto em Python:
```python
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from app import relogio
from app.main import app

relogio.agora_utc = lambda: datetime(2026, 6, 16, 1, 30, tzinfo=timezone.utc)
r = TestClient(app).post("/api/v1/viagens", json={
    "tipo_veiculo": "VUC", "distancia_km": 100, "peso_carga_kg": 1000,
    "carga_perigosa": False, "pracas_pedagio": 0, "placa": "ABC1234",
    "motorista_nome": "João Silva", "motorista_cpf": "52998224725",
    "motorista_mopp": False, "origem": "Recife", "destino": "Olinda",
    "data_partida": "2026-06-15",
})
print(r.status_code, r.json())
```
Equivalente `curl` executável apenas na janela diária `21:00–23:59` (`America/Recife`):
```bash
# Substitua AAAA-MM-DD pela data corrente em America/Recife (já dia seguinte em UTC)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"AAAA-MM-DD"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme Seção 2: *"Fuso horário de referência: `America/Recife`. 'Hoje' é a data corrente nesse fuso."*
Às `2026-06-16T01:30:00Z` (`2026-06-15 22:30` em Recife), `"2026-06-15"` é **hoje** — deve retornar **`201 Created`**.

**Resultado obtido**
O sistema deriva "hoje" diretamente de UTC (`2026-06-16`) e rejeita `"2026-06-15"` com **`422`** informando que a data está no passado.

**Evidência**
```json
// instante_utc = "2026-06-16T01:30:00+00:00" (2026-06-15T22:30:00-03:00 Recife)
// POST /api/v1/viagens (data_partida="2026-06-15") -> HTTP 422
{
  "erros": [
    {
      "campo": "data_partida",
      "mensagem": "A data de partida não pode estar no passado"
    }
  ]
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** falha determinística **todos os dias durante 3 horas (`21:00–23:59` horário de Recife = 12,5% do dia)**, bloqueando agendamentos legítimos para o próprio dia e deslocando indevidamente o teto `hoje + 90` em +1 dia nesse período.
- **Prioridade Alta:** defeito recorrente de produção (`R-05` / P1) em operação logística que roda 24/7; a constante `config.FUSO_HORARIO = "America/Recife"` já existe em `app/config.py:24`, mas não é usada.

**Causa provável**
`app/regras.py:63` — `hoje = relogio.agora_utc().date()` não converte o instante UTC com `.astimezone(ZoneInfo(config.FUSO_HORARIO))`.

---

## DEF-13 — `normalizar_placa` não converte letras para maiúsculas antes de validar

| Campo | Valor |
|---|---|
| Regra violada | `RN01` / `RF02` |
| Severidade | Alta |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_placa_cpf.py::test_placa_valida_normalizada_antiga_e_mercosul[antiga_hifen_espacos_minuscula]`<br>`tests/test_placa_cpf.py::test_placa_valida_normalizada_antiga_e_mercosul[mercosul_espacos_minuscula]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# Formato antigo com espaços, hífen e letras minúsculas
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"  abc-1234  ","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# Formato Mercosul com letras minúsculas
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"abc1d23","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN01`: *"Antes de validar, o sistema remove espaços nas pontas, **converte as letras para maiúsculas** e remove o hífen. (...) A placa é armazenada normalizada (`ABC1234`)."*
Ambos os casos devem retornar **`201 Created`**, armazenando `"ABC1234"` e `"ABC1D23"`.

**Resultado obtido**
Ambos os casos são rejeitados com **`422 Unprocessable Entity`** (`"Placa inválida"`), pois as regexes `_PLACA_ANTIGA` e `_PLACA_MERCOSUL` exigem `[A-Z]`.

**Evidência**
```json
// POST /api/v1/viagens (placa="  abc-1234  ") -> HTTP 422
{
  "erros": [
    {
      "campo": "placa",
      "mensagem": "Placa inválida"
    }
  ]
}
```
```json
// POST /api/v1/viagens (placa="abc1d23") -> HTTP 422
{
  "erros": [
    {
      "campo": "placa",
      "mensagem": "Placa inválida"
    }
  ]
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** quebra uma regra explícita de normalização (`RN01`) que atinge um padrão de digitação extremamente comum em clientes web/mobile e integrações (placas antigas e Mercosul em minúsculas), provocando rejeição indevida de viagens válidas.
- **Prioridade Média:** diferentemente de bloqueadores financeiros ou de segurança, possui contorno imediato pelo cliente (enviar em maiúsculas), podendo ser priorizado logo após os defeitos de prioridade Alta; a correção é adicionar `.upper()`.

**Causa provável**
`app/validacoes.py:9` — `return placa.strip().replace("-", "")` omite `.upper()`.

---

## DEF-14 — Validação de CPF aceita todos os 11 dígitos iguais (`111.111.111-11`, `00000000000`)

| Campo | Valor |
|---|---|
| Regra violada | `RN02` / `RF02` / Seção 5 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_placa_cpf.py::test_cpf_digitos_iguais_ou_dv_invalido_rejeitado[digitos_iguais_1_pontuado]`<br>`tests/test_placa_cpf.py::test_cpf_digitos_iguais_ou_dv_invalido_rejeitado[digitos_iguais_0]`<br>`tests/test_contrato_erros.py::test_multiplas_violacoes_independentes_agregadas_no_422` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# CPF repetido pontuado
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"111.111.111-11","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# CPF zeros (dia seguinte para evitar 409)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"00000000000","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-19"}'

# Efeito colateral em agregação de erros (CT-45): espera 3 erros, obtém apenas 2
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":0.5,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"INV","motorista_nome":"João Silva","motorista_cpf":"11111111111","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN02`: *"CPFs com os 11 dígitos iguais (por exemplo, `111.111.111-11`) são inválidos."*
Os dois primeiros casos devem retornar **`422`**, e o terceiro deve retornar **`422`** com **3** entradas em `erros` (`distancia_km`, `placa` e `motorista_cpf`).

**Resultado obtido**
Todos os 10 CPFs com dígitos idênticos (`00000000000` a `99999999999`) passam pela fórmula módulo 11 e são aceitos com **`201 Created`**. No cenário de múltiplas violações (`CT-45`), apenas `2` erros são retornados (omitindo `motorista_cpf`).

**Evidência**
```json
// POST /api/v1/viagens (motorista_cpf="111.111.111-11") -> HTTP 201
{ "id": 1, "motorista_cpf": "11111111111", "data_partida": "2026-12-18", "status": "AGENDADA" }

// POST /api/v1/viagens (motorista_cpf="00000000000") -> HTTP 201
{ "id": 2, "motorista_cpf": "00000000000", "data_partida": "2026-12-19", "status": "AGENDADA" }

// Cenário CT-45 (distancia_km=0.5, placa="INV", motorista_cpf="11111111111") -> HTTP 422 (apenas 2 erros)
{
  "erros": [
    {
      "campo": "distancia_km",
      "mensagem": "A distância deve estar entre 1 e 3000 km"
    },
    {
      "campo": "placa",
      "mensagem": "Placa inválida"
    }
  ]
}
```
*Prova matemática:* para qualquer dígito $d \in \{0..9\}$, a soma ponderada dos 9 primeiros dígitos é $54d$ (e dos 10 primeiros é $65d$). Como $540 \equiv 1 \pmod{11}$ ($49 \times 11 + 1$) e $650 \equiv 1 \pmod{11}$ ($59 \times 11 + 1$), temos $(540d) \bmod 11 = d$ e $(650d) \bmod 11 = d$. Portanto, sem verificação explícita `len(set(c)) == 1`, o algoritmo módulo 11 aceita todos os 10 CPFs repetidos (verificado em execução para `111111111`: soma `54`, resto `1`; `1111111111`: soma `65`, resto `1`).

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** permite cadastro de motoristas fictícios/inválidos no documento chave de identificação fiscal e disponibilidade (`RN10`), comprometendo rastreabilidade, seguro de carga e auditoria de motorista.
- **Prioridade Alta:** risco `R-06` (P1); correção trivial de 1 linha (`or len(set(c)) == 1`).

**Causa provável**
`app/validacoes.py:27-33` — `cpf_valido` verifica `len(c) != 11`, mas não verifica `len(set(c)) == 1`.

---

## DEF-15 — Cálculo do DV do CPF não converte resto `10` em `0`, rejeitando CPFs válidos

| Campo | Valor |
|---|---|
| Regra violada | `RN02` / `RF02` |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_placa_cpf.py::test_cpf_valido_armazenado_apenas_digitos[dv_resto_10_vira_0]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# CPF matematicamente válido pela Receita Federal: 1º DV tem resto 10 -> 0
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"39053344705","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RN02` (algoritmo oficial da Receita Federal) para `"39053344705"`:
- 1º DV (`"390533447"`): soma ponderada = `221`; `(221 × 10) % 11 = 10` → regra da Receita converte `10 → 0` (**`d1 = 0`**).
- 2º DV (`"3905334470"`): soma ponderada = `259`; `(259 × 10) % 11 = 5` (**`d2 = 5`**).
- Como os dígitos finais são `05`, o CPF é válido e deve retornar **`201 Created`**.

**Resultado obtido**
A requisição é rejeitada com **`422 Unprocessable Entity`** (`"CPF inválido"`). Além de não converter `10` para `0`, `_digito` retorna o inteiro `10` (dois caracteres), fazendo `f"{d1}{d2}"` ter comprimento 3 ou 4 e **nunca** coincidir com `c[-2:]`.

**Evidência**
```json
// POST /api/v1/viagens (motorista_cpf="39053344705") -> HTTP 422
{
  "erros": [
    {
      "campo": "motorista_cpf",
      "mensagem": "CPF inválido"
    }
  ]
}
```
*(Observado também durante a montagem da evidência de `DEF-17`: o clássico CPF válido `12345678909` igualmente foi rejeitado com `422` pelo mesmo motivo.)*

**Justificativa da severidade e da prioridade**
- **Severidade Alta:** bloqueia permanentemente e **sem contorno possível** uma parcela enorme de motoristas reais — aproximadamente $1 - (10/11)^2 = 21/121 \approx \mathbf{17{,}4\%}$ de todos os CPFs válidos brasileiros possuem resto `10 → 0` em ao menos um dos dois dígitos verificadores.
- **Prioridade Alta:** risco `R-06` (P1); impedirá quase 1 em cada 5 motoristas reais de agendar viagens em produção.

**Causa provável**
`app/validacoes.py:24` — `return (soma * 10) % 11` omite a conversão `0 if resto == 10 else resto` (ou `((soma * 10) % 11) % 10`).

---

## DEF-16 — Filtro `placa` em `GET /api/v1/viagens` não normaliza a placa informada

| Campo | Valor |
|---|---|
| Regra violada | `RF04` / `RN01` |
| Severidade | Média |
| Prioridade | Baixa |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_consulta_apoio.py::test_listagem_filtro_placa_normalizada[placa_com_espacos_hifen_minuscula]`<br>`tests/test_listagem_consulta_apoio.py::test_listagem_filtro_placa_normalizada[and_status_placa_nao_normalizada]` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo e 1 viagem cadastrada com `"placa": "ABC1234"`.

**Passos para reproduzir**
```bash
# 1. Cadastrar viagem com placa já normalizada "ABC1234"
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'

# 2. Filtrar com hífen (mesmo em maiúsculas — independente de DEF-13!)
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=ABC-1234"

# 3. Filtrar com espaços, hífen e minúsculas
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=%20%20abc-1234%20%20"

# Controle (já normalizada)
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=ABC1234"
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RF04`: *"filtra por placa; a placa informada é normalizada como em RN01."*
Os passos 2 e 3 devem retornar **`200 OK`** com `total_itens = 1` e o registro da placa `"ABC1234"`.

**Resultado obtido**
Ambos os filtros retornam **`200 OK` com lista vazia (`itens: []`, `total_itens: 0`)**, pois a comparação é feita por igualdade literal contra a placa normalizada armazenada. Apenas `?placa=ABC1234` encontra o registro *(expondo, inclusive, `total_paginas: 0` devido a `DEF-17`)*.

**Evidência**
```json
// GET /api/v1/viagens?placa=ABC-1234 -> HTTP 200
{
  "itens": [],
  "pagina": 1,
  "tamanho": 10,
  "total_itens": 0,
  "total_paginas": 0
}
```
```json
// GET /api/v1/viagens?placa=%20%20abc-1234%20%20 -> HTTP 200
{
  "itens": [],
  "pagina": 1,
  "tamanho": 10,
  "total_itens": 0,
  "total_paginas": 0
}
```
```json
// Controle: GET /api/v1/viagens?placa=ABC1234 -> HTTP 200 (encontra o item)
{
  "itens": [ { "id": 1, "placa": "ABC1234", "status": "AGENDADA" } ],
  "pagina": 1,
  "tamanho": 10,
  "total_itens": 1,
  "total_paginas": 0
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Média:** gera falso resultado vazio em buscas com hífen/espaços/minúsculas (`RF04`), prejudicando a experiência de consulta, sem corromper dados nem impedir operações de escrita.
- **Prioridade Baixa:** risco `R-09` (P2) com contorno trivial (o consumidor pode normalizar a placa antes de consultar). Importante notar que corrigir `DEF-16` também exige a correção de `DEF-13` (`.upper()` em `normalizar_placa`) para funcionar com letras minúsculas.

**Causa provável**
`app/main.py:108` — `itens = [v for v in itens if v["placa"] == placa]` compara o parâmetro bruto sem chamar `normalizar_placa(placa)` (que já está importada na linha 10 de `app/main.py`).

---

## DEF-17 — `total_paginas` usa divisão inteira truncada (`//`) em vez de teto (`ceil`)

| Campo | Valor |
|---|---|
| Regra violada | `RF04` |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_consulta_apoio.py::test_listagem_paginacao_total_paginas_teto` |

**Pré-condições**
- API v1.3.0 em execução em `http://127.0.0.1:8000` (data de referência: `2026-12-18`).
- Estado limpo via `POST /api/v1/_teste/reset`.

**Passos para reproduzir**
```bash
# Cenário A: 1 viagem cadastrada e listagem com tamanho padrão (10)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100,"peso_carga_kg":1000,"carga_perigosa":false,"pracas_pedagio":0,"placa":"ABC1234","motorista_nome":"João Silva","motorista_cpf":"52998224725","motorista_mopp":false,"origem":"Recife","destino":"Olinda","data_partida":"2026-12-18"}'
curl -s "http://127.0.0.1:8000/api/v1/viagens?tamanho=10&pagina=1"

# Cenário B: criar mais 4 viagens em datas subsequentes (2026-12-19 a 2026-12-22) totalizando 5
# e listar com tamanho=2
curl -s "http://127.0.0.1:8000/api/v1/viagens?tamanho=2&pagina=1"
```

**Resultado esperado** (com o cálculo da especificação)
Conforme `RF04`: *"`total_paginas` é o número de páginas necessárias para exibir todos os itens filtrados (0 quando não há itens)."* (Ou seja, `math.ceil(total / tamanho)`.)
- Cenário A (`total_itens=1`, `tamanho=10`): `total_paginas = 1`.
- Cenário B (`total_itens=5`, `tamanho=2`): `total_paginas = 3` (2 + 2 + 1 itens).

**Resultado obtido**
O sistema trunca o resultado com divisão inteira (`//`), retornando sempre uma página a menos quando `total % tamanho != 0` — inclusive **`total_paginas = 0` quando há de 1 a 9 viagens** no tamanho padrão `10`.

**Evidência**
```json
// Cenário A (1 viagem, tamanho=10) -> HTTP 200 (1 item retornado, mas total_paginas=0!)
{
  "pagina": 1,
  "tamanho": 10,
  "total_itens": 1,
  "total_paginas": 0,
  "len_itens": 1
}
```
```json
// Cenário B (5 viagens, tamanho=2) -> HTTP 200 (esperado total_paginas=3)
{
  "pagina": 1,
  "tamanho": 2,
  "total_itens": 5,
  "total_paginas": 2,
  "len_itens": 2
}
```

**Justificativa da severidade e da prioridade**
- **Severidade Média:** embora não omita itens na página 1, quebra o metadado contratual de paginação em praticamente toda listagem real (qualquer total não múltiplo exato de `tamanho`), fazendo frontends/clientes ocultarem a última página ou renderizarem "0 páginas" tendo itens visíveis.
- **Prioridade Média:** risco `R-09` (P2), mas merece correção breve porque quebra clientes paginados usando o tamanho padrão `10`; correção trivial (`math.ceil(total / tamanho)` ou `(total + tamanho - 1) // tamanho`).

**Causa provável**
`app/main.py:118` — `"total_paginas": total // tamanho` usa divisão inteira truncada em vez de teto.

---

## 4. Observações técnicas, lacunas e riscos (oriundos de `AMB-01`–`AMB-17`, não contabilizados como `DEF-XX`)

Os comportamentos abaixo foram **reproduzidos em execução real**, mas **não** são reportados como defeitos confirmados (`DEF-XX`) por derivarem de lacunas/ambiguidades documentadas em `entrega/01_analise_especificacao.md` ou de limitações arquiteturais explícitas da spec. Permanecem registrados para decisão do time de produto e fundamentação da recomendação *go/no-go* em T8.

| Ref. (`AMB` / Risco T2) | Comportamento observado (evidência real) | Causa / localização em `app/` | Por que não virou `DEF-XX` / Ação recomendada |
|---|---|---|---|
| **`AMB-01` / `R-03`** *(Crítico — go-live)* | `POST /api/v1/_teste/reset` retorna **`204 No Content`** sem autenticação, sem cabeçalho de autorização e sob o prefixo `/api/v1`, apagando todas as viagens em memória. | `app/main.py:136-139` | A rota é explicitamente exigida por `RF06`. Deve ser bloqueada/removida ou protegida fora de ambiente de teste antes de produção (critério *go-live* em T8). |
| **`AMB-03`** | Corpo JSON sintaticamente malformado (`{invalido`) retorna `HTTP 422` com `{"erros": [{"campo": "1", "mensagem": "JSON decode error"}]}` (offset numérico usado como nome de campo). | `app/main.py:19` (`str(e["loc"][-1])`) | Spec não define `erros[].campo` para erro de sintaxe JSON; recomenda-se mapear para `"body"` ou `""`. |
| **`AMB-04`** | Placas Mercosul com hífen (`"ABC-1D23"`) e múltiplos hífens (`"A-B-C-1234"`) retornam **`201 Created`** (armazenadas como `"ABC1D23"` e `"ABC1234"`). | `app/validacoes.py:9` (`.replace("-", "")`) | Aderente à leitura literal de `RN01` (*"remove o hífen"*). Confirmar com produto se o hífen deve ser restrito à posição `AAA-9999`. |
| **`AMB-08`** | `peso_carga_kg: true` na cotação é aceito com **`200 OK`** (Pydantic coage `true → 1`). `motorista_mopp: null` também é aceito sem `422` (e no caso de carga perigosa dispara o defeito confirmado **`DEF-06`**). | `app/modelos.py:20,29` (modo não estrito do Pydantic) | Coerção implícita de tipos e `null` em opcionais não estavam proibidos na spec (`AMB-08`). Recomenda-se avaliar `strict=True` nos modelos Pydantic. |
| **`AMB-10`** | CPF com letras embutidas (`"529abc98224725"`) retorna **`201 Created`** (armazenado como `"52998224725"`). | `app/validacoes.py:18` (`re.sub(r"\D", "", cpf)`) | `RN02` não delimita explicitamente se caracteres não numéricos fora da máscara `000.000.000-00` devem ser rejeitados. Recomenda-se validar formato antes de sanitizar. |
| **`AMB-11`** | `tipo_veiculo: "truck"` → `422` (`{"erros": [{"campo": "tipo_veiculo", ...}]}`); `GET /api/v1/viagens?status=agendada` → `422` (mensagem em inglês nativa do Pydantic). Já `PATCH /status` com `{"status": "em_transito"}` retorna **`500` (`KeyError`)**, este sim reportado como **`DEF-08`**. | `app/regras.py:24`, `app/main.py:99,127` | Spec não define se `tipo_veiculo`/`status` são *case-sensitive* (`422` é coerente se forem). Apenas o `500` em `PATCH` viola `RF05` e foi classificado em `DEF-08`. |
| **`AMB-02`, `AMB-05`, `AMB-07`, `AMB-12`–`AMB-17`, `R-12`, `R-13`** | Lacunas sem violação inequívoca da spec: mesma `placa` para motoristas distintos na mesma data, consistência de nome/MOPP por CPF, ausência de vínculo temporal entre `data_partida` e `EM_TRANSITO`/`ENTREGUE`, falta de limite máximo em `origem`/`destino`, placa malformada no filtro `?placa=`, armazenamento em memória volátil e ausência de testes de concorrência. | Arquitetura / especificação (`docs/ESPECIFICACAO.md`) | Mantidos fora da lista `DEF-XX` para preservar taxa zero de falsos positivos; consolidar como recomendações de evolução e riscos de negócio/arquitetura em T8. |
