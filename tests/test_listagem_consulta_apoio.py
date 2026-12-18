"""G3 e G10 — Rotas de apoio, consulta, listagem, filtros e paginação (CT-17, CT-18, CT-47–CT-50)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.helpers import (
    CAMPOS_COTACAO_OBRIGATORIOS,
    CAMPOS_VIAGEM_OBRIGATORIOS,
    CPFS_VALIDOS,
    DATA_HOJE,
    PLACAS_VALIDAS,
    assert_erro_padrao,
    payload_cotacao,
)


def test_health_retorna_status_ok_e_versao(client: TestClient) -> None:
    """CT-17 (PE · P2): /health retorna 200, status ok e versao string não vazia."""
    resp = client.get("/health")
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["status"] == "ok"
    assert isinstance(corpo.get("versao"), str) and corpo["versao"].strip()


def test_reset_apaga_todas_as_viagens(client: TestClient, criar_viagem) -> None:
    """CT-18 (PE · P0 go-live): _teste/reset retorna 204 e esvazia listagem."""
    criar_viagem()

    resp_reset = client.post("/api/v1/_teste/reset")
    assert resp_reset.status_code == 204

    resp_lista = client.get("/api/v1/viagens")
    assert resp_lista.status_code == 200
    corpo = resp_lista.json()
    assert corpo["itens"] == []
    assert corpo["total_itens"] == 0
    assert corpo["total_paginas"] == 0


def test_cotacao_sem_efeito_colateral_e_consulta_viagem_por_id(
    client: TestClient,
) -> None:
    """CT-47 (PE/Fluxo · P2): cotação sem efeito colateral, defaults, consulta e 404."""
    resp_cot = client.post("/api/v1/cotacoes", json=payload_cotacao())
    assert resp_cot.status_code == 200
    cot = resp_cot.json()
    for campo in CAMPOS_COTACAO_OBRIGATORIOS:
        assert campo in cot

    resp_lista_apos_cot = client.get("/api/v1/viagens")
    assert resp_lista_apos_cot.status_code == 200
    assert resp_lista_apos_cot.json()["total_itens"] == 0

    payload_minimo = {
        "tipo_veiculo": "VUC",
        "distancia_km": 100,
        "peso_carga_kg": 1000,
        "placa": "ABC1234",
        "motorista_nome": "João Silva",
        "motorista_cpf": CPFS_VALIDOS[0],
        "origem": "Recife",
        "destino": "Olinda",
        "data_partida": DATA_HOJE,
    }
    resp_v1 = client.post("/api/v1/viagens", json=payload_minimo)
    assert resp_v1.status_code == 201
    v1 = resp_v1.json()
    assert isinstance(v1["id"], int) and v1["id"] > 0
    assert v1["status"] == "AGENDADA"
    assert v1["carga_perigosa"] is False
    assert v1["pracas_pedagio"] == 0
    assert v1["motorista_mopp"] is False
    for campo in CAMPOS_VIAGEM_OBRIGATORIOS:
        assert campo in v1

    payload_v2 = dict(payload_minimo, motorista_cpf=CPFS_VALIDOS[1], placa=PLACAS_VALIDAS[1])
    resp_v2 = client.post("/api/v1/viagens", json=payload_v2)
    assert resp_v2.status_code == 201
    assert resp_v2.json()["id"] > v1["id"]

    resp_get = client.get(f"/api/v1/viagens/{v1['id']}")
    assert resp_get.status_code == 200
    assert resp_get.json() == v1


@pytest.mark.xfail(reason="DEF-09: resposta 404 retorna {'detail': ...} nativo em vez do envelope {'erros': [...]}")
def test_consulta_viagem_inexistente_retorna_404_envelope_padrao(client: TestClient) -> None:
    """CT-47d (PE · P2): GET /api/v1/viagens/999999 deve retornar 404 no envelope padrão."""
    assert_erro_padrao(client.get("/api/v1/viagens/999999"), 404)


def test_listagem_vazia_e_ordenacao_com_desempate_por_id(
    client: TestClient,
    criar_viagem,
) -> None:
    """CT-48 (PE · P2): listagem vazia e ordenação data_partida asc, desempate id asc."""
    resp_vazia = client.get("/api/v1/viagens")
    assert resp_vazia.status_code == 200
    vazia = resp_vazia.json()
    assert vazia["itens"] == []
    assert vazia["total_itens"] == 0
    assert vazia["total_paginas"] == 0

    v1 = criar_viagem(motorista_cpf=CPFS_VALIDOS[0], placa=PLACAS_VALIDAS[0], data_partida="2026-06-17")
    v2 = criar_viagem(motorista_cpf=CPFS_VALIDOS[1], placa=PLACAS_VALIDAS[1], data_partida=DATA_HOJE)
    v3 = criar_viagem(motorista_cpf=CPFS_VALIDOS[2], placa=PLACAS_VALIDAS[2], data_partida=DATA_HOJE)

    resp = client.get("/api/v1/viagens")
    assert resp.status_code == 200
    itens = resp.json()["itens"]
    assert [item["id"] for item in itens] == [v2["id"], v3["id"], v1["id"]]
    for item in itens:
        for campo in CAMPOS_VIAGEM_OBRIGATORIOS:
            assert campo in item


def test_listagem_filtros_status_placa_normalizada_e_combinacao_and(
    client: TestClient,
    criar_viagem,
) -> None:
    """CT-49 (PE · P2): filtros status, placa normalizada, AND lógico e placa sem viagens."""
    v_abc_agendada = criar_viagem(
        motorista_cpf=CPFS_VALIDOS[0],
        placa="ABC1234",
        data_partida=DATA_HOJE,
    )
    v_abc_cancelada = criar_viagem(
        motorista_cpf=CPFS_VALIDOS[1],
        placa="ABC1234",
        data_partida="2026-06-16",
    )
    resp_cancel = client.patch(
        f"/api/v1/viagens/{v_abc_cancelada['id']}/status",
        json={"status": "CANCELADA"},
    )
    assert resp_cancel.status_code == 200

    criar_viagem(
        motorista_cpf=CPFS_VALIDOS[2],
        placa="DEF5678",
        data_partida=DATA_HOJE,
    )

    resp_status = client.get("/api/v1/viagens", params={"status": "CANCELADA"})
    assert resp_status.status_code == 200
    assert [i["id"] for i in resp_status.json()["itens"]] == [v_abc_cancelada["id"]]

    resp_and_normalizado = client.get(
        "/api/v1/viagens",
        params={"status": "AGENDADA", "placa": "ABC1234"},
    )
    assert resp_and_normalizado.status_code == 200
    assert [i["id"] for i in resp_and_normalizado.json()["itens"]] == [v_abc_agendada["id"]]

    resp_sem_resultado = client.get("/api/v1/viagens", params={"placa": "ZZZ9999"})
    assert resp_sem_resultado.status_code == 200
    corpo_vazio = resp_sem_resultado.json()
    assert corpo_vazio["itens"] == []
    assert corpo_vazio["total_itens"] == 0
    assert corpo_vazio["total_paginas"] == 0


@pytest.mark.xfail(reason="DEF-16: filtro placa em GET /api/v1/viagens não normaliza a placa informada (RF04, RN01)")
@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"placa": "  abc-1234  "}, id="placa_com_espacos_hifen_minuscula"),
        pytest.param({"status": "AGENDADA", "placa": "abc-1234"}, id="and_status_placa_nao_normalizada"),
    ],
)
def test_listagem_filtro_placa_normalizada(
    client: TestClient,
    criar_viagem,
    params: dict,
) -> None:
    """CT-49 (PE · P2): filtro placa deve normalizar espaços, caixa e hífen conforme RN01."""
    v_abc_agendada = criar_viagem(
        motorista_cpf=CPFS_VALIDOS[0],
        placa="ABC1234",
        data_partida=DATA_HOJE,
    )
    v_abc_cancelada = criar_viagem(
        motorista_cpf=CPFS_VALIDOS[1],
        placa="ABC1234",
        data_partida="2026-06-16",
    )
    resp_cancel = client.patch(
        f"/api/v1/viagens/{v_abc_cancelada['id']}/status",
        json={"status": "CANCELADA"},
    )
    assert resp_cancel.status_code == 200

    resp = client.get("/api/v1/viagens", params=params)
    assert resp.status_code == 200
    esperado = (
        [v_abc_agendada["id"]]
        if "status" in params
        else [v_abc_agendada["id"], v_abc_cancelada["id"]]
    )
    assert [i["id"] for i in resp.json()["itens"]] == esperado


def test_listagem_paginacao_e_limites_parametros(
    client: TestClient,
    criar_viagem,
) -> None:
    """CT-50 (AVL + PE · P2): paginação em 5 itens e validação de pagina/tamanho/status."""
    datas = ("2026-06-15", "2026-06-16", "2026-06-17", "2026-06-18", "2026-06-19")
    criadas = [
        criar_viagem(
            motorista_cpf=CPFS_VALIDOS[i],
            placa=PLACAS_VALIDAS[i],
            data_partida=data,
        )
        for i, data in enumerate(datas)
    ]

    for pagina, qtd_esperada in ((1, 2), (2, 2), (3, 1), (4, 0)):
        resp = client.get("/api/v1/viagens", params={"tamanho": 2, "pagina": pagina})
        assert resp.status_code == 200
        corpo = resp.json()
        assert corpo["pagina"] == pagina
        assert corpo["tamanho"] == 2
        assert corpo["total_itens"] == 5
        assert len(corpo["itens"]) == qtd_esperada

    resp_pag_1 = client.get("/api/v1/viagens", params={"pagina": 1})
    assert resp_pag_1.status_code == 200
    assert len(resp_pag_1.json()["itens"]) == len(criadas)

    resp_tam_1 = client.get("/api/v1/viagens", params={"tamanho": 1})
    assert resp_tam_1.status_code == 200
    assert resp_tam_1.json()["total_paginas"] == 5

    resp_tam_50 = client.get("/api/v1/viagens", params={"tamanho": 50})
    assert resp_tam_50.status_code == 200
    assert len(resp_tam_50.json()["itens"]) == 5


@pytest.mark.xfail(reason="DEF-17: total_paginas usa divisão inteira truncada (//) em vez de teto (ceil) na RF04")
def test_listagem_paginacao_total_paginas_teto(
    client: TestClient,
    criar_viagem,
) -> None:
    """CT-50 (AVL · P2): 5 itens com tamanho=2 devem resultar em total_paginas=3."""
    datas = ("2026-06-15", "2026-06-16", "2026-06-17", "2026-06-18", "2026-06-19")
    for i, data in enumerate(datas):
        criar_viagem(
            motorista_cpf=CPFS_VALIDOS[i],
            placa=PLACAS_VALIDAS[i],
            data_partida=data,
        )

    resp = client.get("/api/v1/viagens", params={"tamanho": 2, "pagina": 1})
    assert resp.status_code == 200
    corpo = resp.json()
    assert corpo["total_itens"] == 5
    assert corpo["total_paginas"] == 3


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"pagina": 0}, id="pagina_0"),
        pytest.param({"tamanho": 0}, id="tamanho_0"),
        pytest.param({"tamanho": 51}, id="tamanho_51"),
        pytest.param({"status": "DESCONHECIDO"}, id="status_desconhecido"),
    ],
)
def test_listagem_parametros_invalidos_retornam_422(
    client: TestClient,
    params: dict,
) -> None:
    """CT-50 (AVL/PE negativos · P2): pagina, tamanho e status inválidos retornam 422 padrão."""
    assert_erro_padrao(client.get("/api/v1/viagens", params=params), 422)
