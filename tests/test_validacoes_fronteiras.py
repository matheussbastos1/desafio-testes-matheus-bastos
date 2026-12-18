"""G8 — Fronteiras de distância, pedágio, texto e tipo de veículo (CT-39 a CT-43 · P1)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import assert_erro_padrao, payload_cotacao, payload_viagem


def _enviar_por_endpoint(client: TestClient, endpoint: str, **overrides):
    if endpoint == "cotacoes":
        return client.post("/api/v1/cotacoes", json=payload_cotacao(**overrides))
    return client.post("/api/v1/viagens", json=payload_viagem(**overrides))


@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
@pytest.mark.parametrize(
    ("distancia_km", "aceito"),
    [
        pytest.param(0, False, id="dist_0"),
        pytest.param(0.9, False, id="dist_0.9"),
        pytest.param(3000.1, False, id="dist_3000.1"),
        pytest.param(10.25, False, id="dist_2_casas_decimais"),
        pytest.param(1.001, False, id="dist_3_casas_decimais"),
        pytest.param(1, True, id="dist_1"),
        pytest.param(10.5, True, id="dist_10.5"),
        pytest.param(3000, True, id="dist_3000"),
    ],
)
def test_distancia_km_limites_e_casas_decimais(
    client: TestClient,
    endpoint: str,
    distancia_km: float,
    aceito: bool,
) -> None:
    """CT-39 (AVL faixa e precisão): 1..3000 km inclusive e no máximo 1 casa decimal."""
    resp = _enviar_por_endpoint(client, endpoint, distancia_km=distancia_km)
    if aceito:
        assert resp.status_code == (200 if endpoint == "cotacoes" else 201)
    else:
        assert_erro_padrao(resp, 422, campos_obrigatorios=("distancia_km",))


@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
@pytest.mark.parametrize(
    ("pracas_pedagio", "aceito"),
    [
        pytest.param(-1, False, id="pracas_menos_1"),
        pytest.param(51, False, id="pracas_51"),
        pytest.param(0, True, id="pracas_0"),
        pytest.param(50, True, id="pracas_50"),
    ],
)
def test_pracas_pedagio_limites(
    client: TestClient,
    endpoint: str,
    pracas_pedagio: int,
    aceito: bool,
) -> None:
    """CT-40 (AVL on/off-point): pracas_pedagio entre 0 e 50 inclusive."""
    resp = _enviar_por_endpoint(client, endpoint, pracas_pedagio=pracas_pedagio)
    if aceito:
        assert resp.status_code == (200 if endpoint == "cotacoes" else 201)
    else:
        assert_erro_padrao(resp, 422, campos_obrigatorios=("pracas_pedagio",))


@pytest.mark.parametrize(
    ("motorista_nome", "aceito"),
    [
        pytest.param("", False, id="vazio"),
        pytest.param("   ", False, id="apenas_espacos"),
        pytest.param("A" * 101, False, id="101_chars"),
        pytest.param("A", True, id="1_char"),
        pytest.param("  A  ", True, id="1_char_com_espacos"),
        pytest.param("A" * 100, True, id="100_chars"),
        pytest.param(" " + "A" * 100 + " ", True, id="100_chars_com_espacos"),
    ],
)
def test_motorista_nome_limites_tamanho_util(
    client: TestClient,
    motorista_nome: str,
    aceito: bool,
) -> None:
    """CT-41 (AVL tamanho útil): motorista_nome entre 1 e 100 chars após strip()."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(motorista_nome=motorista_nome))
    if aceito:
        assert resp.status_code == 201
    else:
        assert_erro_padrao(resp, 422, campos_obrigatorios=("motorista_nome",))


@pytest.mark.parametrize(
    ("origem", "destino", "aceito"),
    [
        pytest.param("", "Olinda", False, id="origem_vazia"),
        pytest.param("   ", "Olinda", False, id="origem_espacos"),
        pytest.param("Recife", "", False, id="destino_vazio"),
        pytest.param("Recife", "   ", False, id="destino_espacos"),
        pytest.param("Recife", "Recife", False, id="origem_igual_destino"),
        pytest.param("Recife", "recife", False, id="origem_igual_destino_caixa_diferente"),
        pytest.param("Recife", "Olinda", True, id="cidades_distintas"),
        pytest.param("São Paulo", "Sao Paulo", True, id="acento_diferencia_cidades"),
    ],
)
def test_origem_e_destino_validacao_e_desigualdade(
    client: TestClient,
    origem: str,
    destino: str,
    aceito: bool,
) -> None:
    """CT-42 (PE): origem e destino não vazios e diferentes ignorando caixa."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(origem=origem, destino=destino))
    if aceito:
        assert resp.status_code == 201
    else:
        assert_erro_padrao(resp, 422)


@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
@pytest.mark.parametrize(
    "tipo_veiculo",
    [
        pytest.param("MOTO", id="tipo_inexistente"),
        pytest.param("", id="tipo_vazio"),
    ],
)
def test_tipo_veiculo_invalido_rejeitado(
    client: TestClient,
    endpoint: str,
    tipo_veiculo: str,
) -> None:
    """CT-43 (PE): tipo_veiculo fora da tabela RN04 retorna 422."""
    resp = _enviar_por_endpoint(client, endpoint, tipo_veiculo=tipo_veiculo)
    assert_erro_padrao(resp, 422, campos_obrigatorios=("tipo_veiculo",))
