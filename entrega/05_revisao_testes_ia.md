# Revisão de Testes Gerados por IA — RotaCerta API (v1.3.0)

> Revisão técnica estilo *Pull Request* do arquivo `revisao_ia/test_gerado_por_ia.py`, conduzida usando `docs/ESPECIFICACAO.md`, `entrega/01_analise_especificacao.md` (`AMB-01`–`AMB-17`) e `entrega/04_defeitos.md` (`DEF-01`–`DEF-17`) como oráculo independente.
> Os arquivos originais em `app/`, `revisao_ia/` e `tests/` permaneceram **inalterados**. Todas as evidências de execução foram coletadas em **2026-12-18** com `.venv\Scripts\pytest.exe` e `TestClient`.

---

## Parecer Executivo do Pull Request

- **Veredito geral:** **Mudanças Solicitadas (*Request Changes*) — PR bloqueado na forma atual.**
- **Placar individual (8 testes):** **1 Aceitar (com ressalvas não bloqueantes)** · **5 Alterar** · **2 Remover (e substituir)**.
- **Execução atual (`pytest revisao_ia -v`):** `8 passed in 1.27s`.

Embora a suíte gerada por IA termine verde na v1.3.0, ela produz uma **falsa sensação de segurança** e é ativamente prejudicial em pipeline de CI e em validação contra uma versão corrigida:

1. **2 falsos verdes com oráculo invertido** (`test_frete_carreta_carga_perigosa` e `test_cancelar_viagem_em_transito`) consagram bugs reais da v1.3.0 (`DEF-01` e `DEF-07`) e **falhariam contra a versão corrigida da banca**.
2. **2 testes "teatro" / inválidos** (`test_placas_validas` com `except AssertionError: pass` chamando `/cotacoes` sem enviar `placa` e misturando `"AB12345"` inválida; `test_cpf_valido_e_aceito` fazendo `patch("app.regras.cpf_valido", return_value=True)` com CPF matematicamente inválido e asserção quase-tautológica).
3. **1 teste dependente de vazamento de estado em memória** (`test_listar_viagens_retorna_a_viagem_criada`), que falha quando executado isoladamente (`assert 0 == 1`) e omite `total_paginas == 1`, mascarando `DEF-17`.
4. **1 teste com bomba-relógio temporal e dupla falha mascarada** (`test_peso_maximo_carreta`), com `"data_partida": "2026-12-20"` fixa sem congelar relógio, CPF `"390.533.447-05"` que já dispara `422` por `DEF-15` hoje, e omissão do limite exato `33000 kg` (`DEF-05`).
5. **1 teste com asserção excessivamente permissiva** (`test_criar_viagem`), que aceita `status_code in (200, 201, 422)` sem validar o contrato de criação `201`.
6. **Apenas 1 teste funcionalmente sadio** (`test_tipo_veiculo_invalido`), aceito com ressalvas não bloqueantes de padronização.

No conjunto, os testes de IA **consagram ou deixam escapar 7 defeitos confirmados** da v1.3.0: `DEF-01`, `DEF-05`, `DEF-07`, `DEF-13`, `DEF-14`, `DEF-15` e `DEF-17`.

---

## 1. Problemas estruturais transversais (escopo de módulo)

Antes de avaliar cada função, duas falhas no cabeçalho de `revisao_ia/test_gerado_por_ia.py` (`linhas 15–27`) contaminam praticamente toda a suíte:

```python
client = TestClient(app)

VIAGEM_BASE = {
    "tipo_veiculo": "CARRETA",
    "distancia_km": 500,
    "peso_carga_kg": 20000,
    "placa": "QWE4R56",
    "motorista_nome": "Carlos Souza",
    "motorista_cpf": "529.982.247-25",
    "origem": "Recife",
    "destino": "Salvador",
    "data_partida": (date.today() + timedelta(days=10)).isoformat(),
}
```

### 1.1 Falha estrutural de isolamento (`client` global sem reset)
- `client = TestClient(app)` é compartilhado entre todos os testes sem chamar `POST /api/v1/_teste/reset` (`RF06`).
- Como o repositório vive em memória (Seção 1 da spec), ao final da execução sequencial restam **3 viagens acumuladas** (incluindo uma viagem com CPF matematicamente inválido `"12345678900"` injetado via `mock` pelo teste #6).
- **Evidência real de fragilidade de ordem:**
  - Executando o teste #3 isolado (`pytest revisao_ia/test_gerado_por_ia.py::test_listar_viagens_retorna_a_viagem_criada -v`):
    ```text
    > assert r.json()["total_itens"] == 1
    E assert 0 == 1
    FAILED revisao_ia/test_gerado_por_ia.py::test_listar_viagens_retorna_a_viagem_criada
    ```
  - Executando `#4` antes de `#3` (`pytest ...::test_cancelar_viagem_em_transito ...::test_listar_viagens_retorna_a_viagem_criada -v`): o teste #3 **passa acidentalmente** consumindo a viagem criada por `#4` (`CANCELADA`), mesmo não sendo a viagem de `#2`.
  - Se `#2` e `#4` rodarem antes de `#3`, `total_itens` sobe para `2` (`assert 2 == 1`); se `#2` rodar duas vezes sem reset, a segunda chamada falha com `409 Conflict` (`RN10`).

### 1.2 Falha estrutural de determinismo temporal (`date.today()` em *import time*)
- `VIAGEM_BASE["data_partida"] = (date.today() + timedelta(days=10)).isoformat()` é avaliado **uma única vez na importação do módulo**, usando o relógio local da máquina executora.
- Ignora explicitamente a Seção 6 da especificação (*"toda leitura do instante atual passa pela função `app.relogio.agora_utc()`"*) e o fuso horário `America/Recife` (Seção 2 / `RN08`).
- Além disso, escolher `+10 dias` evita deliberadamente as bordas de negócio: não testa `hoje` (onde reside `DEF-12`, na janela `21:00–23:59` em Recife) nem `hoje + 90` (onde reside `DEF-11`).

### 1.3 Padrão estrutural recomendado (`tests/conftest.py` e `tests/helpers.py`)

```python
@pytest.fixture(autouse=True)
def relogio_padrao(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fixa app.relogio.agora_utc() em 2026-06-15 15:00Z (12:00 America/Recife)."""
    monkeypatch.setattr(
        relogio,
        "agora_utc",
        lambda: datetime(2026, 6, 15, 15, 0, 0, tzinfo=timezone.utc),
    )


@pytest.fixture
def client() -> TestClient:
    """Cliente isolado via POST /api/v1/_teste/reset no setup e no teardown."""
    with TestClient(app) as c:
        assert c.post("/api/v1/_teste/reset").status_code == 204
        yield c
        assert c.post("/api/v1/_teste/reset").status_code == 204
```

Em conjunto com uma *factory* `payload_viagem(**overrides)` (como em `tests/helpers.py`), cada teste recebe uma cópia nova do payload e não compartilha estado mutável nem relógio real.

---

## 2. Quadro-resumo e matriz por categoria de falha

### 2.1 Visão consolidada dos 8 testes

| # | Teste (`revisao_ia/test_gerado_por_ia.py`) | Linhas | Decisão PR | Oráculo | Isolamento | Determinismo | Asserções | `DEF-XX` envolvidos | Cobertura equivalente em `tests/` |
|---:|---|---|---|---|---|---|---|---|---|
| 1 | `test_frete_carreta_carga_perigosa` | `30–35` | **ALTERAR** | Falha crítica (invertido) | Nit (`client` global, *stateless*) | OK (*stateless*) | Incompleta | Consagra **`DEF-01`** | `tests/test_cotacao_calculos.py::test_cotacao_frete_carga_perigosa_sem_desconto` (`CT-02`) |
| 2 | `test_criar_viagem` | `38–40` | **ALTERAR** | Falha (aceita `200`/`422`) | Falha (suja memória) | Falha (`date.today()`) | Fraca | — | `tests/test_listagem_consulta_apoio.py::test_cotacao_sem_efeito_colateral_e_consulta_viagem_por_id` (`CT-47`) e `tests/test_cotacao_calculos.py::test_paridade_financeira_cotacao_e_agendamento` (`CT-09`) |
| 3 | `test_listar_viagens_retorna_a_viagem_criada` | `43–46` | **ALTERAR** | Incompleto (`total_paginas`) | Falha crítica (sem *Arrange*) | OK (se isolado) | Incompleta | Mascara **`DEF-17`** | `tests/test_listagem_consulta_apoio.py::test_listagem_vazia_e_ordenacao_com_desempate_por_id` (`CT-48`) e `test_listagem_paginacao_total_paginas_teto` (`CT-50`) |
| 4 | `test_cancelar_viagem_em_transito` | `49–54` | **ALTERAR** | Falha crítica (invertido) | Falha (suja memória) | Falha (`date.today()`) | Incompleta (sem validar *setup*) | Consagra **`DEF-07`** | `tests/test_estados_viagem.py::test_transicoes_proibidas_estados_ativos_retornam_409[em_transito_para_cancelada]` (`CT-21`) |
| 5 | `test_placas_validas` | `57–65` | **REMOVER** *(e substituir)* | Falha crítica (endpoint errado + `"AB12345"`) | Falha (`for` sem reset) | OK (*stateless*) | Falha crítica (`except AssertionError: pass`) | Mascara **`DEF-13`** | `tests/test_placa_cpf.py::test_placa_valida_normalizada_antiga_e_mercosul` (`CT-34`) e `test_placa_invalida_rejeitada` (`CT-35`) |
| 6 | `test_cpf_valido_e_aceito` | `68–71` | **REMOVER** *(e substituir)* | Falha crítica (*mock* + CPF inválido) | Falha (grava CPF inválido) | Falha (`date.today()`) | Falha crítica (quase-tautológica) | Mascara **`DEF-14`** e **`DEF-15`** | `tests/test_placa_cpf.py::test_cpf_valido_armazenado_apenas_digitos` (`CT-36`), `test_cpf_digitos_iguais_ou_dv_invalido_rejeitado` (`CT-37`) e `test_cpf_formato_ou_tamanho_invalido_rejeitado` (`CT-38`) |
| 7 | `test_peso_maximo_carreta` | `74–78` | **ALTERAR** | Falha (dupla falha c/ CPF + omite `33000`) | Nit (`client` global; não grava em `422`) | Falha crítica (data fixa `"2026-12-20"`) | Fraca (só `== 422`) | Interferência **`DEF-15`**; omite **`DEF-05`** | `tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[CARRETA-viagens]` (`CT-11`) e `test_peso_acima_da_carga_maxima_e_rejeitado[CARRETA-viagens]` (`CT-12`) |
| 8 | `test_tipo_veiculo_invalido` | `81–86` | **ACEITAR** *(c/ ressalvas)* | OK | Nit (`client` global, *stateless*) | OK (*stateless*) | Nit (envelope parcial) | — | `tests/test_validacoes_fronteiras.py::test_tipo_veiculo_invalido_rejeitado` (`CT-43`) |

### 2.2 Contagem por categoria de falha (base para `R-11` e T8)

| Categoria | Testes com falha relevante | Percentual | Testes afetados |
|---|---:|---:|---|
| **Oráculo** (bug validado, endpoint errado, massa inválida, dupla falha, AVL incompleta) | **7 de 8** | **87,5%** | `#1`, `#2`, `#3` *(incompleto)*, `#4`, `#5`, `#6`, `#7` |
| **Isolamento** (efeito colateral de estado mutável / dependência de ordem) | **5 de 8** | **62,5%** | `#2`, `#3`, `#4`, `#5` *(ao mover para `/viagens`)*, `#6` *(+ *nit* de `client` global em `#1`, `#7`, `#8`)* |
| **Determinismo** (`date.today()` em *import time* ou data fixa sem congelar relógio) | **4 de 8** | **50,0%** | `#2`, `#4`, `#6`, `#7` |
| **Asserções** (fracas, tautológicas, `except: pass`, incompletas ou sem checar envelope/*setup*) | **7 de 8** | **87,5%** | `#1`, `#2`, `#3`, `#4`, `#5`, `#6`, `#7` *(+ *nit* de envelope em `#8`)* |

---

## 3. Revisão individual estilo *Pull Request*

### 3.1 `test_frete_carreta_carga_perigosa` (`linhas 30–35`) — **ALTERAR**

**Código original:**
```python
def test_frete_carreta_carga_perigosa():
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA", "distancia_km": 100, "peso_carga_kg": 10000, "carga_perigosa": True,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "900.00"
```

**Análise nos 4 eixos:**
- **Oráculo (bloqueante — oráculo invertido):** o assistente de IA copiou o resultado defeituoso da v1.3.0 (`"900.00"`), que aplica `+20%` sobre o frete total (`(490,00 + 260,00) × 1,20 = 900,00`), consagrando **`DEF-01`** (`app/calculo.py:12-14`). Pela `RN04` e `RN06` (*"acréscimo de 20% sobre o componente de distância"*):
  1. Componente de distância (`CARRETA`, `R$ 4,90/km` × `100 km`) = `490,00`
  2. Acréscimo de 20% **só sobre a distância** = `490,00 × 1,20 = 588,00`
  3. Frete mínimo = `588,00 + 260,00` (carga e descarga) = **`"848.00"`**
  4. Pedágio (`pracas_pedagio = 0` padrão) = **`"0.00"`**
  5. Valor total = **`"848.00"`**
  - **Consequência na banca:** este teste passa hoje na v1.3.0 e **quebra na versão corrigida**.
- **Isolamento:** utiliza `client` global em vez de *fixture* (embora `/cotacoes` seja *stateless*).
- **Determinismo:** adequado (cálculo independe de data/hora).
- **Asserções (incompleta):** valida apenas `frete_minimo`, omitindo `pedagio`, `valor_total`, os demais campos obrigatórios de `RF01` e o formato monetário (`^\d+\.\d{2}$`).

**Evidência real na API v1.3.0:**
```json
// POST /api/v1/cotacoes -> HTTP 200
{"tipo_veiculo": "CARRETA", "distancia_km": 100.0, "carga_perigosa": true, "pracas_pedagio": 0, "frete_minimo": "900.00", "pedagio": "0.00", "valor_total": "900.00"}
```

**Proposta de código corrigido:**
```python
@pytest.mark.xfail(
    reason="DEF-01: acréscimo de 20% de carga perigosa incide sobre o frete total em vez de apenas sobre a distância"
)
def test_frete_carreta_carga_perigosa(client: TestClient) -> None:
    """RN06: CARRETA 100 km perigosa -> 4,90 * 100 * 1,20 + 260,00 = 848.00."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="CARRETA",
            distancia_km=100,
            peso_carga_kg=10000,
            carga_perigosa=True,
        ),
    )
    assert resp.status_code == 200
    corpo = resp.json()
    for campo in CAMPOS_COTACAO_OBRIGATORIOS:
        assert campo in corpo
    assert corpo["pracas_pedagio"] == 0
    assert_valor_monetario(corpo["frete_minimo"])
    assert_valor_monetario(corpo["pedagio"])
    assert_valor_monetario(corpo["valor_total"])
    assert corpo["frete_minimo"] == "848.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "848.00"
```
- **Equivalente já ativo em `tests/`:** `tests/test_cotacao_calculos.py::test_cotacao_frete_carga_perigosa_sem_desconto` (`CT-02`, `xfail DEF-01`, exercitando também `TOCO` com `1` praça de pedágio).

---

### 3.2 `test_criar_viagem` (`linhas 38–40`) — **ALTERAR**

**Código original:**
```python
def test_criar_viagem():
    r = client.post("/api/v1/viagens", json=VIAGEM_BASE)
    assert r.status_code in (200, 201, 422)
```

**Análise nos 4 eixos:**
- **Oráculo (bloqueante):** aceitar `(200, 201, 422)` contradiz `RF02`, que exige exclusivamente **`201 Created`** para entrada válida. Pior: se uma regressão fizer o agendamento rejeitar 100% das viagens com `422` (ou devolver `200` fora do contrato), o teste continua verde.
- **Isolamento:** persiste a viagem `id=1` no repositório em memória sem reset (se executado 2 vezes seguidas no mesmo processo, a 2ª chamada retorna `409 Conflict` pela `RN10`).
- **Determinismo:** depende de `VIAGEM_BASE["data_partida"]`, calculada com `date.today()` em *import time* sem congelar `app.relogio.agora_utc()`.
- **Asserções (fraca):** nenhuma validação de corpo — não checa `id`, `status == "AGENDADA"`, normalização de `motorista_cpf` (`"52998224725"`) e `placa` (`"QWE4R56"`), defaults omitidos (`carga_perigosa`, `pracas_pedagio`, `motorista_mopp`), cálculo financeiro (`CARRETA`, `500 km`: `4,90 × 500 + 260,00 = "2710.00"`), nem `criada_em` ISO 8601.

**Evidência real na API v1.3.0:** `POST /api/v1/viagens` com `VIAGEM_BASE` retorna `HTTP 201`, `id=1`, `frete_minimo="2710.00"`.

**Proposta de código corrigido:**
```python
def test_criar_viagem(client: TestClient) -> None:
    """RF02: agendamento válido retorna 201 com defaults, normalização e frete corretos."""
    payload = payload_viagem(
        tipo_veiculo="CARRETA",
        distancia_km=500,
        peso_carga_kg=20000,
        placa="QWE4R56",
        motorista_nome="Carlos Souza",
        motorista_cpf="529.982.247-25",
        origem="Recife",
        destino="Salvador",
        data_partida=DATA_HOJE,
    )
    payload.pop("carga_perigosa")
    payload.pop("pracas_pedagio")
    payload.pop("motorista_mopp")

    resp = client.post("/api/v1/viagens", json=payload)
    assert resp.status_code == 201
    corpo = resp.json()
    for campo in CAMPOS_VIAGEM_OBRIGATORIOS:
        assert campo in corpo
    assert isinstance(corpo["id"], int) and corpo["id"] > 0
    assert corpo["status"] == "AGENDADA"
    assert corpo["placa"] == "QWE4R56"
    assert corpo["motorista_cpf"] == "52998224725"
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 0
    assert corpo["motorista_mopp"] is False
    assert corpo["frete_minimo"] == "2710.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "2710.00"
    assert_iso8601(corpo["criada_em"])
```
- **Equivalente já ativo em `tests/`:** `tests/test_listagem_consulta_apoio.py::test_cotacao_sem_efeito_colateral_e_consulta_viagem_por_id` (`CT-47`) e `tests/test_cotacao_calculos.py::test_paridade_financeira_cotacao_e_agendamento` (`CT-09`).

---

### 3.3 `test_listar_viagens_retorna_a_viagem_criada` (`linhas 43–46`) — **ALTERAR**

**Código original:**
```python
def test_listar_viagens_retorna_a_viagem_criada():
    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1
```

**Análise nos 4 eixos:**
- **Oráculo (incompleto):** não valida `itens[0]` (se a viagem retornada é de fato a criada), nem `pagina`, `tamanho` ou `total_paginas` (`RF04`: *"0 quando não há itens"*; com 1 item e `tamanho=10`, deve ser **`1`**). Na v1.3.0 a API retorna `total_paginas: 0`, mascarando **`DEF-17`** (`app/main.py:118`).
- **Isolamento (bloqueante — dependência de ordem):** não possui fase *Arrange*; só passa porque consome o lixo em memória deixado por `test_criar_viagem`. Executado sozinho, falha com `assert 0 == 1`.
- **Determinismo:** indireto (herda a viagem com `date.today()` do teste anterior).
- **Asserções (incompleta):** checa exclusivamente `total_itens == 1`, sem validar o conteúdo de `itens`, `pagina == 1`, `tamanho == 10` e `total_paginas == 1`.

**Evidência real na API v1.3.0:**
- Execução isolada: `FAILED (assert 0 == 1)`.
- Após `test_criar_viagem`: `total_itens: 1`, mas **`total_paginas: 0`** (`DEF-17`).

**Proposta de código corrigido:**
```python
def test_listar_viagens_retorna_a_viagem_criada(
    client: TestClient,
    criar_viagem,
) -> None:
    """RF04: listagem isolada retorna exatamente a viagem criada e metadados de paginação."""
    viagem = criar_viagem()

    resp = client.get("/api/v1/viagens")
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["pagina"] == 1
    assert corpo["tamanho"] == 10
    assert corpo["total_itens"] == 1
    assert corpo["itens"] == [viagem]


@pytest.mark.xfail(
    reason="DEF-17: total_paginas usa divisão inteira truncada (//) em vez de teto (ceil) na RF04"
)
def test_listar_uma_viagem_retorna_total_paginas_igual_a_1(
    client: TestClient,
    criar_viagem,
) -> None:
    """RF04: 1 item com tamanho padrão 10 exige total_paginas == 1."""
    criar_viagem()
    resp = client.get("/api/v1/viagens")
    assert resp.status_code == 200
    assert resp.json()["total_itens"] == 1
    assert resp.json()["total_paginas"] == 1
```
*(Separar a checagem de `total_paginas` em um teste `xfail` dedicado evita que `DEF-17` mascare a verificação do conteúdo de `itens` — mesmo padrão adotado em `tests/test_listagem_consulta_apoio.py`.)*
- **Equivalente já ativo em `tests/`:** `tests/test_listagem_consulta_apoio.py::test_listagem_vazia_e_ordenacao_com_desempate_por_id` (`CT-48`) e `tests/test_listagem_consulta_apoio.py::test_listagem_paginacao_total_paginas_teto` (`CT-50`, `xfail DEF-17`).

---

### 3.4 `test_cancelar_viagem_em_transito` (`linhas 49–54`) — **ALTERAR**

**Código original:**
```python
def test_cancelar_viagem_em_transito():
    viagem = client.post("/api/v1/viagens", json={**VIAGEM_BASE, "motorista_cpf": "111.444.777-35"}).json()
    client.patch(f"/api/v1/viagens/{viagem['id']}/status", json={"status": "EM_TRANSITO"})
    r = client.patch(f"/api/v1/viagens/{viagem['id']}/status", json={"status": "CANCELADA"})
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELADA"
```

**Análise nos 4 eixos:**
- **Oráculo (bloqueante — oráculo invertido):** a `RN09` determina explicitamente: *"Só viagens `AGENDADA` podem ser canceladas. (...) Qualquer outra transição, inclusive para o mesmo status, é rejeitada com **409**."* O teste espera `200` e `"CANCELADA"`, consagrando o bug **`DEF-07`** (`app/regras.py:10`, onde `TRANSICOES[EM_TRANSITO]` inclui indevidamente `CANCELADA`). **Quebra na versão corrigida da banca.**
- **Isolamento:** cria uma 2ª viagem em memória (`id=2`) sem reset e reaproveita `VIAGEM_BASE` trocando apenas `motorista_cpf` (gambiarra para driblar `409` de `RN10` com a viagem deixada por `#2`).
- **Determinismo:** depende de `VIAGEM_BASE["data_partida"]` (`date.today()` em *import time*).
- **Asserções (incompleta):** não verifica `status_code` do `POST` (`201`) nem do primeiro `PATCH` (`200` para `EM_TRANSITO`), o que poderia gerar `KeyError: 'id'` obscuro se o *setup* falhasse, e não confirma via `GET` que o estado não foi corrompido após tentativa proibida.

**Evidência real na API v1.3.0:** `PATCH /api/v1/viagens/2/status {"status":"CANCELADA"}` retorna **`HTTP 200`** com `"status": "CANCELADA"` (`DEF-07`).

**Proposta de código corrigido:**
```python
@pytest.mark.xfail(
    reason="DEF-07: viagem em EM_TRANSITO permite transição proibida para CANCELADA (RN09)"
)
def test_cancelar_viagem_em_transito_retorna_409(
    client: TestClient,
    criar_viagem,
) -> None:
    """RN09 / RF05: EM_TRANSITO -> CANCELADA deve retornar 409 e manter status EM_TRANSITO."""
    viagem = criar_viagem(motorista_cpf="111.444.777-35")
    resp_transito = client.patch(
        f"/api/v1/viagens/{viagem['id']}/status",
        json={"status": "EM_TRANSITO"},
    )
    assert resp_transito.status_code == 200
    assert resp_transito.json()["status"] == "EM_TRANSITO"

    resp_cancel = client.patch(
        f"/api/v1/viagens/{viagem['id']}/status",
        json={"status": "CANCELADA"},
    )
    assert_erro_padrao(resp_cancel, 409)

    resp_consulta = client.get(f"/api/v1/viagens/{viagem['id']}")
    assert resp_consulta.status_code == 200
    assert resp_consulta.json()["status"] == "EM_TRANSITO"
```
- **Equivalente já ativo em `tests/`:** `tests/test_estados_viagem.py::test_transicoes_proibidas_estados_ativos_retornam_409[em_transito_para_cancelada]` (`CT-21`, `xfail DEF-07`).

---

### 3.5 `test_placas_validas` (`linhas 57–65`) — **REMOVER (e substituir)**

**Código original:**
```python
def test_placas_validas():
    for placa in ["ABC1234", "ABC1D23", "abc1d23", "AB12345"]:
        try:
            r = client.post("/api/v1/cotacoes", json={
                "tipo_veiculo": "VUC", "distancia_km": 10, "peso_carga_kg": 100,
            })
            assert r.status_code == 200
        except AssertionError:
            pass
```

**Por que remover (4 falhas graves acumuladas):**
- **Asserções (bloqueante — *swallow* total):** `try ... except AssertionError: pass` engole silenciosamente qualquer falha. O teste é estruturalmente **incapaz de falhar** por asserção.
- **Oráculo (bloqueante — endpoint errado e variável morta):** envia requisições para `POST /api/v1/cotacoes` (`RF01`), que **não possui o campo `placa`**, e a variável de loop `placa` **nem é inserida no JSON**. A regra `RN01` jamais é executada.
- **Oráculo (bloqueante — massa inválida misturada):** `"AB12345"` possui 2 letras + 5 dígitos, sendo **inválida** pela `RN01` (formatos aceitos: `AAA9999` e `AAA9A99`), mas está listada dentro de `test_placas_validas`. Além disso, deixa escapar **`DEF-13`** (`"abc1d23"` é rejeitada com `422` em `/viagens` porque `normalizar_placa` omite `.upper()` em `app/validacoes.py:9`).
- **Isolamento:** um laço `for` sobre `POST /api/v1/viagens` sem parametrização/reset colidiria no mesmo `motorista_cpf` + `data_partida` (`409` da `RN10`) na 2ª iteração.
- **Determinismo:** ok enquanto chamava `/cotacoes`, mas ao mover para `/viagens` passa a depender da *fixture* `relogio_padrao`.

**Proposta de substituição em 2 testes parametrizados:**
```python
@pytest.mark.parametrize(
    ("placa_entrada", "placa_esperada"),
    [
        pytest.param("ABC1234", "ABC1234", id="antiga_maiuscula"),
        pytest.param("ABC1D23", "ABC1D23", id="mercosul_maiuscula"),
        pytest.param(
            "abc1d23",
            "ABC1D23",
            id="mercosul_minuscula",
            marks=pytest.mark.xfail(
                reason="DEF-13: normalizar_placa não converte letras para maiúsculas antes de validar (RN01)"
            ),
        ),
        pytest.param(
            "  abc-1234  ",
            "ABC1234",
            id="antiga_espacos_hifen_minuscula",
            marks=pytest.mark.xfail(
                reason="DEF-13: normalizar_placa não converte letras para maiúsculas antes de validar (RN01)"
            ),
        ),
    ],
)
def test_placa_valida_e_normalizada(
    client: TestClient,
    placa_entrada: str,
    placa_esperada: str,
) -> None:
    resp = client.post("/api/v1/viagens", json=payload_viagem(placa=placa_entrada))
    assert resp.status_code == 201
    assert resp.json()["placa"] == placa_esperada


def test_placa_formato_ab12345_invalida_rejeitada(client: TestClient) -> None:
    resp = client.post("/api/v1/viagens", json=payload_viagem(placa="AB12345"))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("placa",))
```
- **Equivalente já ativo em `tests/`:** `tests/test_placa_cpf.py::test_placa_valida_normalizada_antiga_e_mercosul` (`CT-34`, `xfail DEF-13`) e `tests/test_placa_cpf.py::test_placa_invalida_rejeitada` (`CT-35`).

---

### 3.6 `test_cpf_valido_e_aceito` (`linhas 68–71`) — **REMOVER (e substituir)**

**Código original:**
```python
def test_cpf_valido_e_aceito():
    with patch("app.regras.cpf_valido", return_value=True):
        r = client.post("/api/v1/viagens", json={**VIAGEM_BASE, "motorista_cpf": "123.456.789-00"})
    assert r.status_code != 422 or "motorista_cpf" not in str(r.json())
```

**Por que remover (4 falhas graves acumuladas):**
- **Oráculo (bloqueante — *mock* da regra sob teste):** `patch("app.regras.cpf_valido", return_value=True)` substitui a própria função responsável por validar `RN02` por um retorno fixo `True`. Em um teste de API caixa-preta, isso **anula o teste inteiro** e acopla o arquivo à implementação interna (`app.regras.cpf_valido`), podendo inclusive quebrar em uma refatoração válida.
- **Oráculo (bloqueante — CPF matematicamente inválido):** `"123.456.789-00"` **não é um CPF válido** pelo algoritmo da Receita Federal:
  - 1º DV de `"123456789"`: soma ponderada `210`; `(210 × 10) % 11 = 10` → regra oficial converte `10 → 0` (**`d1 = 0`**).
  - 2º DV de `"1234567890"`: soma ponderada `255`; `(255 × 10) % 11 = 9` (**`d2 = 9`**).
  - O CPF válido seria **`"123.456.789-09"`** — que, sem o *mock*, ainda assim falharia na v1.3.0 por **`DEF-15`** (`app/validacoes.py:24` retorna `10` em vez de `0`). Além disso, o teste não cobre CPFs repetidos (`DEF-14`).
- **Isolamento:** persiste uma **3ª viagem corrompida** em memória contendo `"motorista_cpf": "12345678900"`.
- **Determinismo:** depende de `VIAGEM_BASE["data_partida"]` (`date.today()` em *import time*).
- **Asserções (bloqueante — quase-tautológica):** `r.status_code != 422 or "motorista_cpf" not in str(r.json())` aceita `500`, `409`, `404` e até `422` de qualquer outro campo, sem exigir `201` nem normalização para 11 dígitos.

**Evidência real na API v1.3.0:**
- `cpf_valido("123.456.789-00")` real retorna `False` (`_digito("123456789") = 10`, `_digito("1234567890") = 9`).
- Com o `patch`, o teste retornou `HTTP 201` e gravou `"motorista_cpf": "12345678900"` no repositório em memória.

**Proposta de substituição (sem *mock*, testando `RN02` de verdade):**
```python
@pytest.mark.parametrize(
    ("cpf_entrada", "cpf_esperado"),
    [
        pytest.param("529.982.247-25", "52998224725", id="valido_pontuado"),
        pytest.param("11144477735", "11144477735", id="valido_sem_pontuacao"),
        pytest.param(
            "123.456.789-09",
            "12345678909",
            id="valido_dv_resto_10_vira_0",
            marks=pytest.mark.xfail(
                reason="DEF-15: cálculo do DV do CPF não converte resto 10 em 0 (RN02)"
            ),
        ),
    ],
)
def test_cpf_valido_e_aceito_e_normalizado(
    client: TestClient,
    cpf_entrada: str,
    cpf_esperado: str,
) -> None:
    resp = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_entrada))
    assert resp.status_code == 201
    assert resp.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.parametrize(
    "cpf_invalido",
    [
        pytest.param("123.456.789-00", id="dv_incorreto"),
        pytest.param(
            "111.111.111-11",
            id="digitos_iguais",
            marks=pytest.mark.xfail(
                reason="DEF-14: validação de CPF aceita 11 dígitos iguais (RN02)"
            ),
        ),
    ],
)
def test_cpf_invalido_e_rejeitado(client: TestClient, cpf_invalido: str) -> None:
    resp = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_invalido))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("motorista_cpf",))
```
- **Equivalente já ativo em `tests/`:** `tests/test_placa_cpf.py::test_cpf_valido_armazenado_apenas_digitos` (`CT-36`, `xfail DEF-15`), `test_cpf_digitos_iguais_ou_dv_invalido_rejeitado` (`CT-37`, `xfail DEF-14`) e `test_cpf_formato_ou_tamanho_invalido_rejeitado` (`CT-38`).

---

### 3.7 `test_peso_maximo_carreta` (`linhas 74–78`) — **ALTERAR**

**Código original:**
```python
def test_peso_maximo_carreta():
    r = client.post("/api/v1/viagens", json={**VIAGEM_BASE, "peso_carga_kg": 33001,
                                              "motorista_cpf": "390.533.447-05",
                                              "data_partida": "2026-12-20"})
    assert r.status_code == 422
```

**Análise nos 4 eixos:**
- **Determinismo (bloqueante — bomba-relógio temporal):** `"data_partida": "2026-12-20"` está fixa (*hardcoded*) sem congelar `app.relogio.agora_utc()`. Em **2026-12-21** (ou antes de **2026-09-21**), a data sai da janela `RN08` e gera um terceiro erro `422` por motivo não relacionado ao peso.
- **Oráculo (bloqueante — dupla falha mascarada):** `"390.533.447-05"` é um CPF válido cujo 1º DV tem resto `10 → 0`, logo é **rejeitado na v1.3.0 por `DEF-15`** (`app/validacoes.py:24`). Como resultado, mesmo com `peso_carga_kg=32000` (válido!), a requisição retorna `422` por causa do CPF.
- **Oráculo (AVL incompleta):** testa apenas o *off-point* `33001` e **omite o *on-point* `33000`**, onde reside **`DEF-05`** (`app/regras.py:36` usa `>=` em vez de `>`).
- **Isolamento:** compartilha `client` global (embora não grave viagem enquanto retornar `422`).
- **Asserções (fraca):** checa somente `r.status_code == 422`, sem verificar `erros` nem garantir que **apenas** `peso_carga_kg` falhou.

**Evidência real na API v1.3.0 (em `2026-12-18`):**
```json
// Payload original (peso_carga_kg=33001, CPF=390.533.447-05, data=2026-12-20) -> HTTP 422
{
  "erros": [
    {"campo": "peso_carga_kg", "mensagem": "Peso acima do máximo de 33000 kg para CARRETA"},
    {"campo": "motorista_cpf", "mensagem": "CPF inválido"}
  ]
}
// Controle (peso_carga_kg=32000 válido, mesmo CPF/data) -> HTTP 422 apenas pelo CPF (DEF-15)!
{
  "erros": [
    {"campo": "motorista_cpf", "mensagem": "CPF inválido"}
  ]
}
```

**Proposta de código corrigido:**
```python
@pytest.mark.xfail(
    reason="DEF-05: peso igual à carga máxima do veículo é rejeitado com 422 (usa '>=' em vez de '>')"
)
def test_peso_igual_maximo_carreta_e_aceito(client: TestClient) -> None:
    """RN04 (AVL on-point): CARRETA com exatamente 33000 kg deve ser aceita (201)."""
    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(
            tipo_veiculo="CARRETA",
            peso_carga_kg=33000,
            motorista_cpf="52998224725",
            data_partida=DATA_HOJE,
        ),
    )
    assert resp.status_code == 201
    assert resp.json()["peso_carga_kg"] == 33000


def test_peso_acima_maximo_carreta_e_rejeitado(client: TestClient) -> None:
    """RN04 (AVL off-point): CARRETA com 33001 kg retorna 422 apenas em peso_carga_kg."""
    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(
            tipo_veiculo="CARRETA",
            peso_carga_kg=33001,
            motorista_cpf="52998224725",
            data_partida=DATA_HOJE,
        ),
    )
    erros = assert_erro_padrao(resp, 422, campos_obrigatorios=("peso_carga_kg",))
    assert len(erros) == 1
```
- **Equivalente já ativo em `tests/`:** `tests/test_veiculos_mopp.py::test_peso_igual_a_carga_maxima_e_aceito[CARRETA-viagens]` (`CT-11`, `xfail DEF-05`) e `tests/test_veiculos_mopp.py::test_peso_acima_da_carga_maxima_e_rejeitado[CARRETA-viagens]` (`CT-12`).

---

### 3.8 `test_tipo_veiculo_invalido` (`linhas 81–86`) — **ACEITAR (com ressalvas não bloqueantes)**

**Código original:**
```python
def test_tipo_veiculo_invalido():
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CAMINHONETE", "distancia_km": 10, "peso_carga_kg": 100,
    })
    assert r.status_code == 422
    assert r.json()["erros"][0]["campo"] == "tipo_veiculo"
```

**Por que aceitar:**
- **Oráculo (OK):** fiel à `RN04` e Seção 5 (`"CAMINHONETE"` está fora de `{VUC, TOCO, TRUCK, CARRETA, BITREM}` → `422` com `campo == "tipo_veiculo"`). Payload é **ortogonal** (`distancia_km=10` e `peso_carga_kg=100` são válidos). Passa tanto na v1.3.0 quanto na versão corrigida.
- **Determinismo (OK):** independe de data/hora.
- **Isolamento (ressalva *nit*):** usa `client` global, mas `POST /api/v1/cotacoes` não altera estado em memória.
- **Asserções (ressalva *nit*):** não valida o envelope completo da Seção 2 (ausência de `detail`, `mensagem` não vazia, `len(erros) == 1`) e acopla à posição `[0]` da lista; também não parametriza `/api/v1/viagens`.

**Evidência real na API v1.3.0:**
```json
// POST /api/v1/cotacoes -> HTTP 422
{"erros": [{"campo": "tipo_veiculo", "mensagem": "Tipo de veículo inválido. Use um de: VUC, TOCO, TRUCK, CARRETA, BITREM"}]}
```

**Versão lapidada sugerida (opcional, para seguir o padrão de `tests/`):**
```python
@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
def test_tipo_veiculo_invalido(client: TestClient, endpoint: str) -> None:
    """RN04 / Seção 5: tipo_veiculo inexistente retorna 422 no envelope padrão."""
    payload = (
        payload_cotacao(tipo_veiculo="CAMINHONETE", distancia_km=10, peso_carga_kg=100)
        if endpoint == "cotacoes"
        else payload_viagem(tipo_veiculo="CAMINHONETE", distancia_km=10, peso_carga_kg=100)
    )
    erros = assert_erro_padrao(
        client.post(f"/api/v1/{endpoint}", json=payload),
        422,
        campos_obrigatorios=("tipo_veiculo",),
    )
    assert len(erros) == 1
```
- **Equivalente já ativo em `tests/`:** `tests/test_validacoes_fronteiras.py::test_tipo_veiculo_invalido_rejeitado` (`CT-43`, parametrizado para `cotacoes` e `viagens` com `"MOTO"` e `""`).

---

## 4. Decisão sobre `tests/` (T4) e lições práticas (`R-11`)

### 4.1 Por que `tests/` foi mantida inalterada
O enunciado permite incorporar versões corrigidas em `tests/` *"se quiser que contem na T4"*. Optou-se por **manter `tests/` intacta** (`134 passed, 34 xfailed`, 99% de cobertura diagnóstica) porque:
1. **Zero lacuna de cobertura:** todas as 8 intenções de teste de `revisao_ia/test_gerado_por_ia.py` já estão cobertas em `tests/` com maior rigor e parametrização (todos os 5 veículos, ambos os endpoints, matriz `4×4` de estados, CPFs com resto `10 → 0`, fuso `America/Recife` e envelope padrão de erro).
2. **Integridade da auditoria cruzada T3–T4–T5:** os 34 *node IDs* `xfail` e os vínculos `CT-xx` / `DEF-xx` já estão auditados e sincronizados entre `entrega/03_casos_de_teste.md` e `entrega/04_defeitos.md`. Duplicar casos em `tests/` apenas inflaria a contagem sem ampliar detecção de defeitos.

### 4.2 Checklist mínimo para aceitar testes gerados por IA em PRs futuros
1. **Nunca derivar o esperado da saída atual do sistema:** recalcular fórmulas, transições e dígitos verificadores diretamente da especificação (`DEF-01`, `DEF-07`, CPF `123.456.789-09`).
2. **Desconfiar de suíte verde na primeira rodada:** exigir prova de falha quando a regra é violada (*mutation/fault check*) e banir `except AssertionError: pass`, status amplos (`in (200, 201, 422)`) e asserções `or`.
3. **Proibir *mock* da regra sob teste em testes de contrato/API:** validar o comportamento real ponta a ponta, nunca `patch("app.regras.cpf_valido", return_value=True)`.
4. **Garantir isolamento e determinismo por *fixture*:** resetar estado em memória no *setup/teardown* (`pytest -k <teste>` deve passar sozinho) e congelar `app.relogio.agora_utc()` — zero `date.today()` em *import time* ou datas *hardcoded*.
5. **Isolar variáveis em testes negativos (ortogonalidade):** garantir que nenhum outro campo do payload dispare `422`/`409` acidental (`390.533.447-05` + `DEF-15` mascarando `33001 kg`) e sempre cobrir o *on-point* (`33000 kg` / `DEF-05`).
