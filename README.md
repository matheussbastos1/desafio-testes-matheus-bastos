# Desafio de Engenharia de Testes — RotaCerta API (v1.3.0)

Suíte de testes automatizados, documentação de engenharia de qualidade e pipeline de integração contínua para a **RotaCerta API v1.3.0**. A especificação em [docs/ESPECIFICACAO.md](docs/ESPECIFICACAO.md) é a fonte da verdade; os diretórios `app/` e `revisao_ia/` permanecem inalterados em relação ao pacote original.

## Estado atual da suíte

- **Execução principal (`pytest`):** `168` testes coletados — **`134 passed`, `34 xfailed`, `0 failed`, `0 errors`**.
- **Defeitos confirmados:** `17` (`DEF-01`–`DEF-17`), rastreados em [entrega/04_defeitos.md](entrega/04_defeitos.md).
- **Cobertura diagnóstica (`app`):** **`99%`** (`221/222` linhas; apenas `app/relogio.py:11` não executada devido ao congelamento determinístico do relógio nos testes).

---

## 1. Pré-requisitos

- **Python 3.11 ou superior** (validado localmente em `3.13.7` e na CI em `3.13`)
- **Git**

---

## 2. Configuração do ambiente local

Clone o repositório (ou acesse a pasta raiz do projeto), crie um ambiente virtual e instale as dependências fixadas em `requirements.txt`.

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> Alternativa no `cmd`: `.venv\Scripts\activate.bat`

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 3. Executando a suíte de testes

A suíte principal roda **sem servidor externo**: usa o `TestClient` do FastAPI, limpa o estado entre testes via `POST /api/v1/_teste/reset` e congela `app.relogio.agora_utc()` via *fixture* `autouse` em `tests/conftest.py`.

### Comando principal

```bash
pytest
```

O arquivo `pytest.ini` já aplica `testpaths = tests`, `pythonpath = .`, `addopts = -ra` e `xfail_strict = true`.

### Execução detalhada e filtros úteis

```bash
# Saída detalhada por caso de teste (com resumo de xfail)
pytest -v

# Executar um único módulo
pytest tests/test_cotacao_calculos.py

# Filtrar por nome da função/parâmetro de teste
pytest -k "cotacao or pedagio"
```

> Observação: o `-k` filtra pelo nome/ID do teste, **não** pelo texto de `reason` do `@pytest.mark.xfail` (por exemplo, `-k "DEF-01"` não seleciona testes). Para localizar os testes de um `DEF-xx`, consulte [entrega/04_defeitos.md](entrega/04_defeitos.md).

### Cobertura diagnóstica (`pytest-cov`)

```bash
# Relatório no terminal com linhas não executadas
pytest --cov=app --cov-report=term-missing

# Opcional: gerar relatórios XML e HTML (coverage.xml e htmlcov/ já estão no .gitignore)
pytest --cov=app --cov-report=term-missing --cov-report=xml:coverage.xml --cov-report=html:htmlcov
```

> A cobertura é usada como **métrica diagnóstica** (sem `--cov-fail-under`), conforme definido em [entrega/02_plano_de_testes.md](entrega/02_plano_de_testes.md).

---

## 4. Como interpretar os resultados (`xfail_strict = true`)

| Status | Significado na versão atual (`v1.3.0`) | Impacto no exit code |
|---|---|---|
| `PASSED` | Comportamento conforme `docs/ESPECIFICACAO.md`. | `0` (verde) |
| `XFAIL` | Falha esperada por defeito real aberto (`DEF-01`–`DEF-17`). | `0` (verde) |
| `XPASS` | Teste marcado como `xfail` passou inesperadamente (defeito corrigido em `app/`). | `1` (vermelho) |
| `FAILED` / `ERROR` | Regressão ou falha inesperada fora dos `xfail` registrados. | `1` (vermelho) |

- Na **v1.3.0 atual**, a suíte termina **verde** (`134 passed, 34 xfailed`).
- Em uma **versão corrigida**, `xfail_strict = true` transforma cada defeito corrigido em `XPASS` (falha estrita), sinalizando exatamente quais marcadores `@pytest.mark.xfail` já podem ser removidos.
- Na cobertura de `app`, a única linha não executada (`app/relogio.py:11`, `return datetime.now(timezone.utc)`) é esperada porque a *fixture* `autouse` substitui `agora_utc` para garantir determinismo independente da data/fuso da máquina.

---

## 5. Subindo a API localmente (testes manuais / exploratórios)

```bash
uvicorn app.main:app --reload
```

- Documentação interativa (Swagger UI): `http://127.0.0.1:8000/docs`
- Verificação de saúde: `http://127.0.0.1:8000/api/v1/health`

---

## 6. Integração contínua (GitHub Actions)

O workflow [.github/workflows/testes.yml](.github/workflows/testes.yml) executa automaticamente a suíte na nuvem:

- **Gatilhos:** `push` (qualquer branch), `pull_request` e `workflow_dispatch` (execução manual).
- **Ambiente:** `ubuntu-latest`, Python `3.13`, *actions* oficiais em Node.js 24 fixadas por *commit SHA* (*SHA pinning*), cache `pip` baseado em `requirements.txt`, permissões mínimas (`contents: read`) e `concurrency` com cancelamento de execuções obsoletas.
- **Execução:** roda `pytest -v` com `set -o pipefail` (evitando falso verde caso o `pytest` falhe antes do `tee`), gerando relatórios de cobertura em `app` (`term-missing`, XML e HTML), JUnit XML e log de terminal dentro de `reports/`. Não usa `--cov-fail-under`.
- **Publicação de resultados (`if: always()`):**
  - Resumo estruturado em `$GITHUB_STEP_SUMMARY` com `Total`, `Passed`, `XFailed`, `Failed`, `Errors`, `Skipped`, duração e cobertura diagnóstica de `app` (separando `xfail` de `skipped` reais).
  - Artefato `relatorios-testes-rotacerta` (retenção de 14 dias) contendo `pytest.log`, `junit.xml`, `coverage.xml` e `htmlcov/`.

---

## 7. Estrutura do repositório e entregáveis

### Documentos de referência

- [REGRAS.md](REGRAS.md) — regras do desafio
- [INSTRUCOES.md](INSTRUCOES.md) — enunciado das tarefas e critérios de avaliação
- [docs/ESPECIFICACAO.md](docs/ESPECIFICACAO.md) — requisitos do sistema sob teste (fonte da verdade)

### Entregáveis por tarefa

| Tarefa | Arquivo / diretório | Descrição |
|---|---|---|
| T1 | [entrega/01_analise_especificacao.md](entrega/01_analise_especificacao.md) | Análise de ambiguidades, lacunas e premissas (`AMB-01`–`AMB-17`) |
| T2 | [entrega/02_plano_de_testes.md](entrega/02_plano_de_testes.md) | Estratégia, riscos (`R-01`–`R-13`), cronograma e métricas |
| T3 | [entrega/03_casos_de_teste.md](entrega/03_casos_de_teste.md) | Projeto de 50 casos (`CT-01`–`CT-50`) e matriz de rastreabilidade |
| T4 | `tests/` | Suíte automatizada `pytest` (9 módulos + `conftest.py` + `helpers.py`) |
| T5 | [entrega/04_defeitos.md](entrega/04_defeitos.md) | Relatórios dos 17 defeitos reproduzidos (`DEF-01`–`DEF-17`) e observações `AMB-*` |
| T6 | [entrega/05_revisao_testes_ia.md](entrega/05_revisao_testes_ia.md) | Revisão crítica estilo PR de `revisao_ia/test_gerado_por_ia.py` |
| T7 | [.github/workflows/testes.yml](.github/workflows/testes.yml) e `README.md` | Pipeline GitHub Actions e instruções de execução local |
| T8 | [entrega/06_relatorio_final.md](entrega/06_relatorio_final.md) e [entrega/07_uso_de_ia.md](entrega/07_uso_de_ia.md) | Relatório executivo (≤ 2 páginas) e declaração de uso de IA |

### Módulos da suíte em `tests/`

- `conftest.py` e `helpers.py` — `TestClient`, reset via API, relógio congelado e construtores de payload
- `test_contrato_erros.py` — obrigatoriedade, tipos e agregação de erros `422`
- `test_cotacao_calculos.py` — frete, desconto, pedágio, precisão decimal e paridade
- `test_datas_fuso.py` — janela de agendamento e fuso `America/Recife`
- `test_disponibilidade_motorista.py` — conflitos `409`, liberação e precedência `422 → 409`
- `test_estados_viagem.py` — máquina de estados, transições proibidas e `404`/`422`
- `test_listagem_consulta_apoio.py` — filtros, ordenação, paginação, consulta e `/health` / `/_teste/reset`
- `test_placa_cpf.py` — normalização/validação de placa e dígitos verificadores de CPF
- `test_validacoes_fronteiras.py` — limites de distância, praças, nomes e origem/destino
- `test_veiculos_mopp.py` — capacidades por veículo e exigência de MOPP

### Diretórios preservados

- `app/` — código do sistema sob teste (**não alterado**)
- `revisao_ia/` — testes gerados por IA avaliados na T6 (**não alterado**)
