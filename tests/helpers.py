"""Constantes, factories de payload e validadores de contrato compartilhados."""
from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any, Iterable

from httpx import Response

DATA_HOJE = "2026-06-15"
INSTANTE_PADRAO_UTC = datetime(2026, 6, 15, 15, 0, 0, tzinfo=timezone.utc)
INSTANTE_VIRADA_UTC = datetime(2026, 6, 16, 1, 30, 0, tzinfo=timezone.utc)

CPFS_VALIDOS = (
    "52998224725",
    "11144477735",
    "74185296355",
    "45678912364",
    "32165498791",
)

PLACAS_VALIDAS = (
    "ABC1234",
    "DEF5678",
    "GHI9012",
    "JKL3M45",
    "MNO6P78",
)

CAPACIDADES_VEICULOS = (
    ("VUC", 3000),
    ("TOCO", 6000),
    ("TRUCK", 14000),
    ("CARRETA", 33000),
    ("BITREM", 45000),
)

CAMPOS_COTACAO_OBRIGATORIOS = (
    "tipo_veiculo",
    "distancia_km",
    "carga_perigosa",
    "pracas_pedagio",
    "frete_minimo",
    "pedagio",
    "valor_total",
)

CAMPOS_VIAGEM_OBRIGATORIOS = (
    "id",
    "status",
    "tipo_veiculo",
    "distancia_km",
    "peso_carga_kg",
    "carga_perigosa",
    "pracas_pedagio",
    "placa",
    "motorista_nome",
    "motorista_cpf",
    "motorista_mopp",
    "origem",
    "destino",
    "data_partida",
    "frete_minimo",
    "pedagio",
    "valor_total",
    "criada_em",
)

_PADRAO_MONETARIO = re.compile(r"^\d+\.\d{2}$")


def payload_cotacao(**overrides: Any) -> dict[str, Any]:
    """Monta payload base válido para POST /api/v1/cotacoes (RF01)."""
    dados: dict[str, Any] = {
        "tipo_veiculo": "VUC",
        "distancia_km": 100,
        "peso_carga_kg": 1000,
        "carga_perigosa": False,
        "pracas_pedagio": 0,
    }
    dados.update(overrides)
    return dados


def payload_viagem(**overrides: Any) -> dict[str, Any]:
    """Monta payload base válido para POST /api/v1/viagens (RF02)."""
    dados = payload_cotacao()
    dados.update({
        "placa": "ABC1234",
        "motorista_nome": "João Silva",
        "motorista_cpf": "52998224725",
        "motorista_mopp": False,
        "origem": "Recife",
        "destino": "Olinda",
        "data_partida": DATA_HOJE,
    })
    dados.update(overrides)
    return dados


def assert_valor_monetario(valor: Any) -> None:
    """Valida string monetária com exatamente duas casas decimais e ponto."""
    assert isinstance(valor, str), f"Valor monetário deveria ser str, veio {type(valor).__name__}: {valor!r}"
    assert _PADRAO_MONETARIO.fullmatch(valor), f"Formato monetário inválido: {valor!r}"


def assert_iso8601(valor: Any) -> None:
    """Valida timestamp ISO 8601 parseável sem acoplar ao sufixo de fuso (AMB-12)."""
    assert isinstance(valor, str) and valor.strip(), f"Timestamp ISO 8601 inválido: {valor!r}"
    normalizado = valor.replace("Z", "+00:00")
    try:
        datetime.fromisoformat(normalizado)
    except ValueError as exc:
        raise AssertionError(f"Timestamp não parseável como ISO 8601: {valor!r}") from exc


def assert_erro_padrao(
    resp: Response,
    status_esperado: int,
    campos_obrigatorios: Iterable[str] | None = None,
) -> list[dict[str, Any]]:
    """Valida status HTTP e envelope padrão de erro da Seção 2 (AMB-03, AMB-06)."""
    assert resp.status_code == status_esperado, (
        f"Esperado status {status_esperado}, obtido {resp.status_code}: {resp.text}"
    )
    corpo = resp.json()
    assert isinstance(corpo, dict), f"Corpo de erro deve ser objeto JSON, veio: {corpo!r}"
    assert "detail" not in corpo, f"Resposta vazou campo nativo 'detail': {corpo!r}"
    assert "erros" in corpo, f"Corpo de erro sem chave 'erros': {corpo!r}"

    erros = corpo["erros"]
    assert isinstance(erros, list) and len(erros) > 0, f"'erros' deve ser lista não vazia: {corpo!r}"

    for erro in erros:
        assert isinstance(erro, dict), f"Item em 'erros' deve ser objeto: {erro!r}"
        campo = erro.get("campo")
        mensagem = erro.get("mensagem")
        assert isinstance(campo, str) and campo.strip(), f"'campo' inválido em erro: {erro!r}"
        assert isinstance(mensagem, str) and mensagem.strip(), f"'mensagem' inválida em erro: {erro!r}"

    if campos_obrigatorios is not None:
        campos_retornados = {e["campo"] for e in erros}
        faltantes = set(campos_obrigatorios) - campos_retornados
        assert not faltantes, (
            f"Campos ausentes em 'erros': {sorted(faltantes)}; retornados: {sorted(campos_retornados)}; corpo: {corpo!r}"
        )

    return erros
