"""Fixtures globais da suíte pytest da RotaCerta API."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

import pytest
from fastapi.testclient import TestClient

from app import relogio
from app.main import app
from tests.helpers import INSTANTE_PADRAO_UTC, payload_viagem


@pytest.fixture
def congelar_relogio(monkeypatch: pytest.MonkeyPatch) -> Callable[[datetime], None]:
    """Permite simular qualquer instante UTC em app.relogio.agora_utc()."""

    def definir(instante_utc: datetime) -> None:
        monkeypatch.setattr(relogio, "agora_utc", lambda: instante_utc)

    return definir


@pytest.fixture(autouse=True)
def relogio_padrao(congelar_relogio: Callable[[datetime], None]) -> None:
    """Fixa a data padrão em 2026-06-15 (12:00 Recife) para evitar flakiness temporal."""
    congelar_relogio(INSTANTE_PADRAO_UTC)


@pytest.fixture
def client() -> TestClient:
    """Cliente HTTP em processo com isolamento via POST /api/v1/_teste/reset."""
    with TestClient(app) as c:
        resp_setup = c.post("/api/v1/_teste/reset")
        assert resp_setup.status_code == 204, f"Reset inicial falhou: {resp_setup.status_code} {resp_setup.text}"
        yield c
        resp_teardown = c.post("/api/v1/_teste/reset")
        assert resp_teardown.status_code == 204, (
            f"Reset final falhou: {resp_teardown.status_code} {resp_teardown.text}"
        )


@pytest.fixture
def criar_viagem(client: TestClient) -> Callable[..., dict[str, Any]]:
    """Factory fixture para criar viagens válidas via API em testes dependentes de estado."""

    def _criar(**overrides: Any) -> dict[str, Any]:
        resp = client.post("/api/v1/viagens", json=payload_viagem(**overrides))
        assert resp.status_code == 201, f"Falha ao criar viagem base: {resp.status_code} {resp.text}"
        return resp.json()

    return _criar
