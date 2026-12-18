"""G5 — Disponibilidade do motorista e precedência 422 -> 409 (CT-25 a CT-29 · P1)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import DATA_HOJE, assert_erro_padrao, payload_viagem


def _avancar_status(client: TestClient, viagem_id: int, status_alvo: str) -> None:
    if status_alvo == "AGENDADA":
        return
    if status_alvo == "CANCELADA":
        resp = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "CANCELADA"})
        assert resp.status_code == 200
        return
    resp = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "EM_TRANSITO"})
    assert resp.status_code == 200
    if status_alvo == "ENTREGUE":
        resp = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "ENTREGUE"})
        assert resp.status_code == 200


@pytest.mark.parametrize(
    "status_existente",
    [
        pytest.param("AGENDADA", id="existente_agendada"),
        pytest.param(
            "EM_TRANSITO",
            id="existente_em_transito",
            marks=pytest.mark.xfail(
                reason="DEF-10: verificação de disponibilidade do motorista (RN10) ignora viagens em EM_TRANSITO"
            ),
        ),
    ],
)
def test_conflito_motorista_viagem_ativa_mesma_data_retorna_409(
    client: TestClient,
    criar_viagem,
    status_existente: str,
) -> None:
    """CT-25 (TD R1 + Error Guessing): CPF sem pontuação vs pontuado conflitam na mesma data."""
    primeira = criar_viagem(
        motorista_cpf="52998224725",
        placa="ABC1234",
        data_partida=DATA_HOJE,
    )
    _avancar_status(client, primeira["id"], status_existente)

    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(
            motorista_cpf="529.982.247-25",
            placa="DEF5678",
            data_partida=DATA_HOJE,
        ),
    )
    assert_erro_padrao(resp, 409)


@pytest.mark.parametrize(
    "status_final",
    [
        pytest.param("CANCELADA", id="apos_cancelada"),
        pytest.param("ENTREGUE", id="apos_entregue"),
    ],
)
def test_motorista_liberado_apos_viagem_cancelada_ou_entregue(
    client: TestClient,
    criar_viagem,
    status_final: str,
) -> None:
    """CT-26 (TD R2): viagens CANCELADA ou ENTREGUE liberam o motorista na mesma data."""
    anterior = criar_viagem(
        motorista_cpf="52998224725",
        placa="ABC1234",
        data_partida=DATA_HOJE,
    )
    _avancar_status(client, anterior["id"], status_final)

    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(
            motorista_cpf="52998224725",
            placa="DEF5678",
            data_partida=DATA_HOJE,
        ),
    )
    assert resp.status_code == 201


def test_mesmo_motorista_em_datas_distintas_aceito(client: TestClient, criar_viagem) -> None:
    """CT-27 (TD R3): mesmo motorista em hoje e hoje + 1 é aceito."""
    criar_viagem(motorista_cpf="52998224725", placa="ABC1234", data_partida=DATA_HOJE)

    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(
            motorista_cpf="52998224725",
            placa="ABC1234",
            data_partida="2026-06-16",
        ),
    )
    assert resp.status_code == 201


def test_motoristas_distintos_mesma_data_aceito(client: TestClient, criar_viagem) -> None:
    """CT-28 (TD R4): motoristas distintos e placas distintas na mesma data."""
    criar_viagem(motorista_cpf="52998224725", placa="ABC1234", data_partida=DATA_HOJE)

    resp = client.post(
        "/api/v1/viagens",
        json=payload_viagem(
            motorista_cpf="11144477735",
            placa="DEF5678",
            data_partida=DATA_HOJE,
        ),
    )
    assert resp.status_code == 201


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"carga_perigosa": True, "motorista_mopp": False}, id="violacao_rn11_mopp"),
        pytest.param({"pracas_pedagio": 51}, id="violacao_pracas_pedagio_51"),
    ],
)
def test_precedencia_validacao_422_antes_de_conflito_409(
    client: TestClient,
    criar_viagem,
    overrides: dict,
) -> None:
    """CT-29 (Error Guessing): erros de validação (422) devem preceder conflito RN10 (409)."""
    criar_viagem(motorista_cpf="52998224725", placa="ABC1234", data_partida=DATA_HOJE)

    dados = payload_viagem(
        motorista_cpf="52998224725",
        placa="DEF5678",
        data_partida=DATA_HOJE,
        **overrides,
    )
    resp = client.post("/api/v1/viagens", json=dados)
    assert_erro_padrao(resp, 422)
