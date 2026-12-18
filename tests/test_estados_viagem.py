"""G4 — Máquina de estados da viagem (CT-19 a CT-24 · P1, matriz TE 4x4 completa)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import assert_erro_padrao


def _levar_para_estado(client: TestClient, viagem_id: int, status_alvo: str) -> None:
    if status_alvo == "AGENDADA":
        return
    if status_alvo == "CANCELADA":
        resp = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": "CANCELADA"})
        assert resp.status_code == 200, resp.text
        return
    resp_em_transito = client.patch(
        f"/api/v1/viagens/{viagem_id}/status",
        json={"status": "EM_TRANSITO"},
    )
    assert resp_em_transito.status_code == 200, resp_em_transito.text
    if status_alvo == "ENTREGUE":
        resp_entregue = client.patch(
            f"/api/v1/viagens/{viagem_id}/status",
            json={"status": "ENTREGUE"},
        )
        assert resp_entregue.status_code == 200, resp_entregue.text


def test_transicao_fluxo_completo_agendada_ate_entregue(client: TestClient, criar_viagem) -> None:
    """CT-19 (TE válidas): AGENDADA -> EM_TRANSITO -> ENTREGUE preservando campos imutáveis."""
    viagem = criar_viagem()
    viagem_id = viagem["id"]
    campos_imutaveis = ("criada_em", "frete_minimo", "pedagio", "valor_total")

    resp_transito = client.patch(
        f"/api/v1/viagens/{viagem_id}/status",
        json={"status": "EM_TRANSITO"},
    )
    assert resp_transito.status_code == 200
    em_transito = resp_transito.json()
    assert em_transito["status"] == "EM_TRANSITO"
    for campo in campos_imutaveis:
        assert em_transito[campo] == viagem[campo]

    resp_entregue = client.patch(
        f"/api/v1/viagens/{viagem_id}/status",
        json={"status": "ENTREGUE"},
    )
    assert resp_entregue.status_code == 200
    entregue = resp_entregue.json()
    assert entregue["status"] == "ENTREGUE"
    for campo in campos_imutaveis:
        assert entregue[campo] == viagem[campo]


def test_transicao_agendada_para_cancelada(client: TestClient, criar_viagem) -> None:
    """CT-20 (TE válida): AGENDADA -> CANCELADA."""
    viagem = criar_viagem()
    resp = client.patch(
        f"/api/v1/viagens/{viagem['id']}/status",
        json={"status": "CANCELADA"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "CANCELADA"


@pytest.mark.parametrize(
    ("origem", "destino"),
    [
        pytest.param("AGENDADA", "AGENDADA", id="agendada_para_agendada"),
        pytest.param("AGENDADA", "ENTREGUE", id="agendada_para_entregue"),
        pytest.param("EM_TRANSITO", "AGENDADA", id="em_transito_para_agendada"),
        pytest.param("EM_TRANSITO", "EM_TRANSITO", id="em_transito_para_em_transito"),
        pytest.param(
            "EM_TRANSITO",
            "CANCELADA",
            id="em_transito_para_cancelada",
            marks=pytest.mark.xfail(
                reason="DEF-07: viagem em EM_TRANSITO permite transição proibida para CANCELADA (RN09)"
            ),
        ),
    ],
)
def test_transicoes_proibidas_estados_ativos_retornam_409(
    client: TestClient,
    criar_viagem,
    origem: str,
    destino: str,
) -> None:
    """CT-21 (TE inválidas — ativos): 5 transições proibidas a partir de AGENDADA/EM_TRANSITO."""
    viagem = criar_viagem()
    viagem_id = viagem["id"]
    _levar_para_estado(client, viagem_id, origem)

    resp = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": destino})
    assert_erro_padrao(resp, 409)

    resp_consulta = client.get(f"/api/v1/viagens/{viagem_id}")
    assert resp_consulta.status_code == 200
    assert resp_consulta.json()["status"] == origem


@pytest.mark.parametrize(
    ("origem", "destino"),
    [
        pytest.param("ENTREGUE", "AGENDADA", id="entregue_para_agendada"),
        pytest.param("ENTREGUE", "EM_TRANSITO", id="entregue_para_em_transito"),
        pytest.param("ENTREGUE", "ENTREGUE", id="entregue_para_entregue"),
        pytest.param("ENTREGUE", "CANCELADA", id="entregue_para_cancelada"),
        pytest.param("CANCELADA", "AGENDADA", id="cancelada_para_agendada"),
        pytest.param("CANCELADA", "EM_TRANSITO", id="cancelada_para_em_transito"),
        pytest.param("CANCELADA", "ENTREGUE", id="cancelada_para_entregue"),
        pytest.param("CANCELADA", "CANCELADA", id="cancelada_para_cancelada"),
    ],
)
def test_transicoes_a_partir_de_estados_finais_retornam_409(
    client: TestClient,
    criar_viagem,
    origem: str,
    destino: str,
) -> None:
    """CT-22 (TE inválidas — finais): todas as 8 saídas de ENTREGUE/CANCELADA devem dar 409."""
    viagem = criar_viagem()
    viagem_id = viagem["id"]
    _levar_para_estado(client, viagem_id, origem)

    resp = client.patch(f"/api/v1/viagens/{viagem_id}/status", json={"status": destino})
    assert_erro_padrao(resp, 409)

    resp_consulta = client.get(f"/api/v1/viagens/{viagem_id}")
    assert resp_consulta.status_code == 200
    assert resp_consulta.json()["status"] == origem


@pytest.mark.xfail(reason="DEF-09: resposta 404 retorna {'detail': ...} nativo em vez do envelope {'erros': [...]}")
def test_alterar_status_viagem_inexistente_retorna_404(client: TestClient) -> None:
    """CT-23 (PE ortogonal): id inexistente com status válido retorna 404."""
    resp = client.patch("/api/v1/viagens/999999/status", json={"status": "EM_TRANSITO"})
    assert_erro_padrao(resp, 404)


@pytest.mark.xfail(reason="DEF-08: status inexistente em PATCH /status gera KeyError (HTTP 500) em vez de 422")
def test_alterar_status_invalido_retorna_422(client: TestClient, criar_viagem) -> None:
    """CT-24 (PE ortogonal): viagem existente com status inexistente retorna 422."""
    viagem = criar_viagem()
    resp = client.patch(
        f"/api/v1/viagens/{viagem['id']}/status",
        json={"status": "CONCLUIDA"},
    )
    assert_erro_padrao(resp, 422)
