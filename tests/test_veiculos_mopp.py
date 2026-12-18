"""G2 — Capacidade dos veículos e compliance MOPP (CT-10 a CT-16 · P0)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import (
    CAPACIDADES_VEICULOS,
    assert_erro_padrao,
    payload_cotacao,
    payload_viagem,
)


def _enviar_por_endpoint(client: TestClient, endpoint: str, **overrides):
    if endpoint == "cotacoes":
        return client.post("/api/v1/cotacoes", json=payload_cotacao(**overrides))
    return client.post("/api/v1/viagens", json=payload_viagem(**overrides))


@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
@pytest.mark.parametrize(
    ("peso_carga_kg", "aceito"),
    [
        pytest.param(0, False, id="peso_0"),
        pytest.param(-1, False, id="peso_negativo"),
        pytest.param(1, True, id="peso_1"),
    ],
)
def test_peso_carga_limites_inferiores(
    client: TestClient,
    endpoint: str,
    peso_carga_kg: int,
    aceito: bool,
) -> None:
    """CT-10 (AVL inferiores): peso 0 e -1 rejeitados com 422; peso 1 aceito."""
    resp = _enviar_por_endpoint(client, endpoint, tipo_veiculo="VUC", peso_carga_kg=peso_carga_kg)
    if aceito:
        esperado = 200 if endpoint == "cotacoes" else 201
        assert resp.status_code == esperado
    else:
        assert_erro_padrao(resp, 422, campos_obrigatorios=("peso_carga_kg",))


@pytest.mark.xfail(reason="DEF-05: peso igual à carga máxima do veículo é rejeitado com 422 (usa '>=' em vez de '>')")
@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
@pytest.mark.parametrize(
    ("tipo_veiculo", "carga_maxima"),
    CAPACIDADES_VEICULOS,
    ids=[v for v, _ in CAPACIDADES_VEICULOS],
)
def test_peso_igual_a_carga_maxima_e_aceito(
    client: TestClient,
    endpoint: str,
    tipo_veiculo: str,
    carga_maxima: int,
) -> None:
    """CT-11 (AVL on-point): peso exatamente igual à carga máxima é aceito nos 5 tipos."""
    resp = _enviar_por_endpoint(
        client,
        endpoint,
        tipo_veiculo=tipo_veiculo,
        peso_carga_kg=carga_maxima,
    )
    esperado = 200 if endpoint == "cotacoes" else 201
    assert resp.status_code == esperado, f"{endpoint}/{tipo_veiculo}/{carga_maxima}: {resp.text}"


@pytest.mark.parametrize("endpoint", ["cotacoes", "viagens"])
@pytest.mark.parametrize(
    ("tipo_veiculo", "carga_maxima"),
    CAPACIDADES_VEICULOS,
    ids=[v for v, _ in CAPACIDADES_VEICULOS],
)
def test_peso_acima_da_carga_maxima_e_rejeitado(
    client: TestClient,
    endpoint: str,
    tipo_veiculo: str,
    carga_maxima: int,
) -> None:
    """CT-12 (AVL off-point): peso máx + 1 é rejeitado com 422 nos 5 tipos."""
    resp = _enviar_por_endpoint(
        client,
        endpoint,
        tipo_veiculo=tipo_veiculo,
        peso_carga_kg=carga_maxima + 1,
    )
    erros = assert_erro_padrao(resp, 422)
    assert any(e["campo"] in {"peso_carga_kg", "tipo_veiculo"} for e in erros), (
        f"Esperado erro em peso_carga_kg ou tipo_veiculo, obtido: {erros}"
    )


def test_agendamento_carga_normal_sem_mopp_aceito(client: TestClient) -> None:
    """CT-13 (TD R1): carga_perigosa=false, motorista_mopp=false."""
    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(carga_perigosa=False, motorista_mopp=False),
    )
    assert resp.status_code == 201
    corpo = resp.json()
    assert corpo["carga_perigosa"] is False
    assert corpo["motorista_mopp"] is False
    assert corpo["status"] == "AGENDADA"


def test_agendamento_carga_normal_com_mopp_aceito(client: TestClient) -> None:
    """CT-14 (TD R2): carga_perigosa=false, motorista_mopp=true."""
    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(carga_perigosa=False, motorista_mopp=True),
    )
    assert resp.status_code == 201
    corpo = resp.json()
    assert corpo["carga_perigosa"] is False
    assert corpo["motorista_mopp"] is True
    assert corpo["status"] == "AGENDADA"


def test_agendamento_carga_perigosa_com_mopp_aceito(client: TestClient) -> None:
    """CT-15 (TD R3): carga_perigosa=true, motorista_mopp=true."""
    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(carga_perigosa=True, motorista_mopp=True),
    )
    assert resp.status_code == 201
    corpo = resp.json()
    assert corpo["carga_perigosa"] is True
    assert corpo["motorista_mopp"] is True
    assert corpo["status"] == "AGENDADA"


@pytest.mark.parametrize(
    "mopp_configurado",
    [
        pytest.param(False, id="mopp_false"),
        pytest.param(
            None,
            id="mopp_omitido",
            marks=pytest.mark.xfail(
                reason="DEF-06: carga perigosa é aceita quando motorista_mopp é omitido (default None em vez de False)"
            ),
        ),
    ],
)
def test_agendamento_carga_perigosa_sem_mopp_rejeitado(
    client: TestClient,
    mopp_configurado: bool | None,
) -> None:
    """CT-16 (TD R4): carga_perigosa=true com mopp false ou omitido deve retornar 422."""
    dados = payload_viagem(carga_perigosa=True)
    if mopp_configurado is None:
        dados.pop("motorista_mopp")
    else:
        dados["motorista_mopp"] = mopp_configurado

    resp = client.post("/api/v1/viagens", json=dados)
    assert_erro_padrao(resp, 422)
