"""G6 — Datas de partida e fuso America/Recife (CT-30 a CT-33 · P1)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import (
    INSTANTE_VIRADA_UTC,
    assert_erro_padrao,
    assert_iso8601,
    payload_viagem,
)


@pytest.mark.parametrize(
    "data_partida",
    [
        pytest.param("2026-06-15", id="hoje"),
        pytest.param(
            "2026-09-13",
            id="hoje_mais_90",
            marks=pytest.mark.xfail(
                reason="DEF-11: data_partida em hoje + 90 dias é rejeitada com 422 (usa '>=' em vez de '>')"
            ),
        ),
    ],
)
def test_data_partida_limites_validos_hoje_e_90_dias(
    client: TestClient,
    data_partida: str,
) -> None:
    """CT-30 (AVL on-point): hoje e hoje+90 (inclusive) são aceitos com criada_em ISO 8601."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(data_partida=data_partida))
    assert resp.status_code == 201
    corpo = resp.json()
    assert corpo["data_partida"] == data_partida
    assert_iso8601(corpo["criada_em"])


@pytest.mark.parametrize(
    "data_partida",
    [
        pytest.param("2026-06-14", id="hoje_menos_1"),
        pytest.param("2026-09-14", id="hoje_mais_91"),
    ],
)
def test_data_partida_fora_da_janela_rejeitada(
    client: TestClient,
    data_partida: str,
) -> None:
    """CT-31 (AVL off-point): hoje-1 e hoje+91 são rejeitados com 422."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(data_partida=data_partida))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("data_partida",))


@pytest.mark.parametrize(
    ("data_partida", "status_esperado"),
    [
        pytest.param(
            "2026-06-15",
            201,
            id="hoje_em_recife_ontem_em_utc",
            marks=pytest.mark.xfail(
                reason="DEF-12: cálculo de 'hoje' usa data UTC em vez do fuso America/Recife (RN08)"
            ),
        ),
        pytest.param("2026-09-14", 422, id="mais_91_em_recife_mais_90_em_utc"),
    ],
)
def test_data_partida_respeita_fuso_america_recife_na_virada_utc(
    client: TestClient,
    congelar_relogio,
    data_partida: str,
    status_esperado: int,
) -> None:
    """CT-32 (Error Guessing): às 01:30Z (22:30 Recife do dia anterior), vale a data de Recife."""
    congelar_relogio(INSTANTE_VIRADA_UTC)
    resp = client.post("/api/v1/viagens", json=payload_viagem(data_partida=data_partida))
    if status_esperado == 201:
        assert resp.status_code == 201
    else:
        assert_erro_padrao(resp, 422, campos_obrigatorios=("data_partida",))


@pytest.mark.parametrize(
    "data_partida",
    [
        pytest.param("15/06/2026", id="formato_br"),
        pytest.param("2026-02-30", id="data_inexistente"),
        pytest.param("invalida", id="texto_invalido"),
    ],
)
def test_data_partida_formato_ou_calendario_invalido_rejeitado(
    client: TestClient,
    data_partida: str,
) -> None:
    """CT-33 (PE): formatos não ISO e datas inválidas retornam 422."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(data_partida=data_partida))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("data_partida",))
