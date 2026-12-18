"""G7 — Validação e normalização de placa e CPF (CT-34 a CT-38 · P1)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import assert_erro_padrao, payload_viagem


@pytest.mark.parametrize(
    ("placa_entrada", "placa_esperada"),
    [
        pytest.param("ABC1234", "ABC1234", id="antiga_normalizada"),
        pytest.param(
            "  abc-1234  ",
            "ABC1234",
            id="antiga_hifen_espacos_minuscula",
            marks=pytest.mark.xfail(
                reason="DEF-13: normalizar_placa não converte letras para maiúsculas antes de validar (RN01)"
            ),
        ),
        pytest.param(
            "  abc1d23  ",
            "ABC1D23",
            id="mercosul_espacos_minuscula",
            marks=pytest.mark.xfail(
                reason="DEF-13: normalizar_placa não converte letras para maiúsculas antes de validar (RN01)"
            ),
        ),
    ],
)
def test_placa_valida_normalizada_antiga_e_mercosul(
    client: TestClient,
    placa_entrada: str,
    placa_esperada: str,
) -> None:
    """CT-34 (PE válidas): placas antigas e Mercosul são normalizadas e persistidas."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(placa=placa_entrada))
    assert resp.status_code == 201
    assert resp.json()["placa"] == placa_esperada


@pytest.mark.parametrize(
    "placa_invalida",
    [
        pytest.param("ABC123", id="curta_6_chars"),
        pytest.param("ABC12345", id="longa_8_chars"),
        pytest.param("ABCD123", id="4_letras"),
        pytest.param("ABC12D3", id="mercosul_letra_posicao_errada"),
        pytest.param("1234567", id="apenas_digitos"),
        pytest.param("ABC 1234", id="espaco_interno"),
        pytest.param("ABÇ1234", id="caractere_nao_ascii"),
    ],
)
def test_placa_invalida_rejeitada(client: TestClient, placa_invalida: str) -> None:
    """CT-35 (PE inválidas): placas inequivocamente inválidas retornam 422."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(placa=placa_invalida))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("placa",))


@pytest.mark.parametrize(
    ("cpf_entrada", "cpf_esperado"),
    [
        pytest.param("529.982.247-25", "52998224725", id="pontuado"),
        pytest.param("11144477735", "11144477735", id="sem_pontuacao"),
        pytest.param(
            "39053344705",
            "39053344705",
            id="dv_resto_10_vira_0",
            marks=pytest.mark.xfail(
                reason="DEF-15: cálculo do DV do CPF não converte resto 10 em 0 (RN02)"
            ),
        ),
    ],
)
def test_cpf_valido_armazenado_apenas_digitos(
    client: TestClient,
    cpf_entrada: str,
    cpf_esperado: str,
) -> None:
    """CT-36 (PE válidas): CPFs válidos são armazenados apenas com os 11 dígitos."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_entrada))
    assert resp.status_code == 201
    assert resp.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.parametrize(
    "cpf_invalido",
    [
        pytest.param(
            "111.111.111-11",
            id="digitos_iguais_1_pontuado",
            marks=pytest.mark.xfail(
                reason="DEF-14: validação de CPF aceita 11 dígitos iguais (RN02)"
            ),
        ),
        pytest.param(
            "00000000000",
            id="digitos_iguais_0",
            marks=pytest.mark.xfail(
                reason="DEF-14: validação de CPF aceita 11 dígitos iguais (RN02)"
            ),
        ),
        pytest.param("52998224715", id="dv1_invalido"),
        pytest.param("52998224726", id="dv2_invalido"),
        pytest.param("39053344715", id="erro_regra_resto_10"),
    ],
)
def test_cpf_digitos_iguais_ou_dv_invalido_rejeitado(
    client: TestClient,
    cpf_invalido: str,
) -> None:
    """CT-37 (Error Guessing): CPFs com dígitos repetidos ou DV incorreto retornam 422."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_invalido))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("motorista_cpf",))


@pytest.mark.parametrize(
    "cpf_invalido",
    [
        pytest.param("5299822472", id="10_digitos"),
        pytest.param("529982247250", id="12_digitos"),
        pytest.param("529.982.247-AB", id="com_letras"),
    ],
)
def test_cpf_formato_ou_tamanho_invalido_rejeitado(
    client: TestClient,
    cpf_invalido: str,
) -> None:
    """CT-38 (PE inválidas): tamanho != 11 ou presença de letras retornam 422."""
    resp = client.post("/api/v1/viagens", json=payload_viagem(motorista_cpf=cpf_invalido))
    assert_erro_padrao(resp, 422, campos_obrigatorios=("motorista_cpf",))
