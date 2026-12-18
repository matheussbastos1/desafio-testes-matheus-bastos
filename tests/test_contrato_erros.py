"""G9 (automatizado) — Contrato de erro, tipagem e agregação de violações (CT-44 e CT-45 · P1)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import assert_erro_padrao, payload_cotacao, payload_viagem


def _payload_cotacao_sem_campo(campo: str) -> dict:
    dados = payload_cotacao()
    dados.pop(campo)
    return dados


def _payload_viagem_sem_campo(campo: str) -> dict:
    dados = payload_viagem()
    dados.pop(campo)
    return dados


@pytest.mark.parametrize(
    ("url", "payload"),
    [
        pytest.param("/api/v1/cotacoes", _payload_cotacao_sem_campo("tipo_veiculo"), id="cotacao_sem_tipo"),
        pytest.param("/api/v1/cotacoes", _payload_cotacao_sem_campo("distancia_km"), id="cotacao_sem_dist"),
        pytest.param("/api/v1/cotacoes", _payload_cotacao_sem_campo("peso_carga_kg"), id="cotacao_sem_peso"),
        pytest.param("/api/v1/viagens", _payload_viagem_sem_campo("placa"), id="viagem_sem_placa"),
        pytest.param("/api/v1/viagens", _payload_viagem_sem_campo("motorista_cpf"), id="viagem_sem_cpf"),
        pytest.param("/api/v1/viagens", _payload_viagem_sem_campo("data_partida"), id="viagem_sem_data"),
        pytest.param("/api/v1/cotacoes", payload_cotacao(distancia_km="abc"), id="distancia_texto"),
        pytest.param("/api/v1/cotacoes", payload_cotacao(peso_carga_kg=100.5), id="peso_fracionario"),
        pytest.param("/api/v1/cotacoes", payload_cotacao(pracas_pedagio=1.5), id="pracas_fracionario"),
        pytest.param("/api/v1/cotacoes", payload_cotacao(tipo_veiculo=None), id="tipo_null"),
        pytest.param("/api/v1/viagens", payload_viagem(placa=None), id="placa_null"),
    ],
)
def test_campos_obrigatorios_e_tipos_incompativeis_retornam_422(
    client: TestClient,
    url: str,
    payload: dict,
) -> None:
    """CT-44 (PE): campos obrigatórios ausentes, null ou tipo incompatível retornam 422 padrão."""
    assert_erro_padrao(client.post(url, json=payload), 422)


@pytest.mark.xfail(reason="DEF-14: motorista_cpf='11111111111' (dígitos iguais) é aceito e não aparece em 'erros'")
def test_multiplas_violacoes_independentes_agregadas_no_422(client: TestClient) -> None:
    """CT-45 (Error Guessing): 3 violações independentes retornam 3 entradas distintas em erros."""
    dados = payload_viagem(
        placa="INV",
        motorista_cpf="11111111111",
        distancia_km=0.5,
    )
    erros = assert_erro_padrao(
        client.post("/api/v1/viagens", json=dados),
        422,
        campos_obrigatorios=("placa", "motorista_cpf", "distancia_km"),
    )
    assert len(erros) == 3, f"Esperadas 3 entradas distintas em 'erros', obtidas {len(erros)}: {erros}"


def test_multiplas_violacoes_independentes_com_cpf_dv_invalido_agregadas_no_422(
    client: TestClient,
) -> None:
    """CT-45 (controle sadio): comprova que a agregação de 3 erros funciona sem o efeito de DEF-14."""
    dados = payload_viagem(
        placa="INV",
        motorista_cpf="52998224715",
        distancia_km=0.5,
    )
    erros = assert_erro_padrao(
        client.post("/api/v1/viagens", json=dados),
        422,
        campos_obrigatorios=("placa", "motorista_cpf", "distancia_km"),
    )
    assert len(erros) == 3, f"Esperadas 3 entradas distintas em 'erros', obtidas {len(erros)}: {erros}"
