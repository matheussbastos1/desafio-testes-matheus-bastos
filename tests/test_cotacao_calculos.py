"""G1 — Cálculos financeiros de cotação e paridade com agendamento (CT-01 a CT-09 · P0)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import (
    CAMPOS_COTACAO_OBRIGATORIOS,
    assert_valor_monetario,
    payload_cotacao,
    payload_viagem,
)


def _assert_valores_cotacao(
    corpo: dict,
    frete_minimo: str,
    pedagio: str,
    valor_total: str,
) -> None:
    for campo in CAMPOS_COTACAO_OBRIGATORIOS:
        assert campo in corpo, f"Campo obrigatório ausente na resposta de cotação: {campo}"
    assert_valor_monetario(corpo["frete_minimo"])
    assert_valor_monetario(corpo["pedagio"])
    assert_valor_monetario(corpo["valor_total"])
    assert corpo["frete_minimo"] == frete_minimo
    assert corpo["pedagio"] == pedagio
    assert corpo["valor_total"] == valor_total


def test_cotacao_frete_normal_sem_desconto(client: TestClient) -> None:
    """CT-01 (TD R1): VUC, 100 km, sem carga perigosa, 0 praças."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="VUC",
            distancia_km=100,
            peso_carga_kg=1000,
            carga_perigosa=False,
            pracas_pedagio=0,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "290.00", "0.00", "290.00")


@pytest.mark.xfail(reason="DEF-01: acréscimo de 20% de carga perigosa incide sobre o frete total em vez de apenas sobre a distância")
def test_cotacao_frete_carga_perigosa_sem_desconto(client: TestClient) -> None:
    """CT-02 (TD R2): TOCO, 100 km, carga perigosa (+20% só na distância), 1 praça."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="TOCO",
            distancia_km=100,
            peso_carga_kg=2000,
            carga_perigosa=True,
            pracas_pedagio=1,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "456.00", "14.80", "470.80")


@pytest.mark.xfail(reason="DEF-02: desconto de 10% não é aplicado em 1000 km exatos (usa '>' em vez de '>=')")
def test_cotacao_frete_fronteira_desconto_1000km(client: TestClient) -> None:
    """CT-03 (TD R3 + AVL on-point): VUC, 1000 km exatos (-10% só no frete), 2 praças."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="VUC",
            distancia_km=1000,
            peso_carga_kg=1000,
            carga_perigosa=False,
            pracas_pedagio=2,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "1962.00", "29.60", "1991.60")


@pytest.mark.xfail(reason="DEF-01/DEF-02: combina acréscimo de 20% na taxa fixa e ausência de desconto em 1000 km exatos")
def test_cotacao_frete_perigosa_com_desconto_e_eixos(client: TestClient) -> None:
    """CT-04 (TD R4): TRUCK (3 eixos), 1000 km, carga perigosa, 5 praças."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="TRUCK",
            distancia_km=1000,
            peso_carga_kg=5000,
            carga_perigosa=True,
            pracas_pedagio=5,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "3942.00", "111.00", "4053.00")


@pytest.mark.parametrize(
    ("distancia_km", "frete_minimo", "pedagio", "valor_total"),
    [
        pytest.param(999.9, "2179.79", "29.60", "2209.39", id="999.9km_sem_desconto"),
        pytest.param(1000.1, "1962.19", "29.60", "1991.79", id="1000.1km_com_desconto"),
    ],
)
def test_cotacao_frete_vizinhos_fronteira_1000km(
    client: TestClient,
    distancia_km: float,
    frete_minimo: str,
    pedagio: str,
    valor_total: str,
) -> None:
    """CT-05 (AVL off-point e vizinho): 999.9 km e 1000.1 km."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="VUC",
            distancia_km=distancia_km,
            peso_carga_kg=1000,
            carga_perigosa=False,
            pracas_pedagio=2,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), frete_minimo, pedagio, valor_total)


@pytest.mark.xfail(reason="DEF-05: peso igual à carga máxima (45000 kg) é rejeitado com 422 (usa '>=' em vez de '>')")
def test_cotacao_frete_limites_maximos_bitrem(client: TestClient) -> None:
    """CT-06 (AVL máximos): BITREM (7 eixos), 3000 km, 45000 kg, perigosa, 50 praças."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="BITREM",
            distancia_km=3000,
            peso_carga_kg=45000,
            carga_perigosa=True,
            pracas_pedagio=50,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "20394.00", "2590.00", "22984.00")


@pytest.mark.xfail(reason="DEF-04: pedágio de BITREM cobra 6 eixos em vez de 7 eixos especificados na RN04")
def test_cotacao_pedagio_bitrem_sete_eixos(client: TestClient) -> None:
    """CT-06 (isolamento de RN07): BITREM com peso válido deve cobrar pedágio por 7 eixos (7,40 × 7 × 50 = 2590.00)."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="BITREM",
            distancia_km=100,
            peso_carga_kg=10000,
            carga_perigosa=False,
            pracas_pedagio=50,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "960.00", "2590.00", "3550.00")


def test_cotacao_arredondamento_half_up_vs_bancario(client: TestClient) -> None:
    """CT-07 (Error Guessing): frete bruto 4646,205 deve arredondar para 4646.21."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="CARRETA",
            distancia_km=1000.5,
            peso_carga_kg=10000,
            carga_perigosa=False,
            pracas_pedagio=3,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), "4646.21", "111.00", "4757.21")


@pytest.mark.parametrize(
    ("distancia_km", "carga_perigosa", "frete_minimo", "pedagio", "valor_total"),
    [
        pytest.param(
            1007.5,
            False,
            "1976.18",
            "0.00",
            "1976.18",
            id="ieee754_1976_175",
            marks=pytest.mark.xfail(
                reason="DEF-03: cálculo usa float e round() bancário em vez de Decimal com ROUND_HALF_UP"
            ),
        ),
        pytest.param(
            1000.7,
            True,
            "2341.59",
            "0.00",
            "2341.59",
            id="sem_arred_intermediario",
            marks=pytest.mark.xfail(
                reason="DEF-01: acréscimo de 20% de carga perigosa incide sobre o frete total em vez de apenas sobre a distância"
            ),
        ),
    ],
)
def test_cotacao_precisao_decimal_sem_arredondamento_intermediario(
    client: TestClient,
    distancia_km: float,
    carga_perigosa: bool,
    frete_minimo: str,
    pedagio: str,
    valor_total: str,
) -> None:
    """CT-08 (Error Guessing): precisão decimal exata e sem arredondamento intermediário."""
    resp = client.post(
        "/api/v1/cotacoes",
        json=payload_cotacao(
            tipo_veiculo="VUC",
            distancia_km=distancia_km,
            peso_carga_kg=1000,
            carga_perigosa=carga_perigosa,
            pracas_pedagio=0,
        ),
    )
    assert resp.status_code == 200
    _assert_valores_cotacao(resp.json(), frete_minimo, pedagio, valor_total)


def test_paridade_financeira_cotacao_e_agendamento(client: TestClient) -> None:
    """CT-09 (Contrato): cotação e agendamento produzem exatamente os mesmos valores."""
    dados_cotacao = payload_cotacao(
        tipo_veiculo="CARRETA",
        distancia_km=1000.5,
        peso_carga_kg=10000,
        carga_perigosa=False,
        pracas_pedagio=3,
    )
    resp_cot = client.post("/api/v1/cotacoes", json=dados_cotacao)
    assert resp_cot.status_code == 200
    cot = resp_cot.json()
    _assert_valores_cotacao(cot, "4646.21", "111.00", "4757.21")

    resp_via = client.post("/api/v1/viagens", json=payload_viagem(**dados_cotacao))
    assert resp_via.status_code == 201
    via = resp_via.json()
    for campo in ("frete_minimo", "pedagio", "valor_total"):
        assert_valor_monetario(via[campo])
        assert via[campo] == cot[campo]
