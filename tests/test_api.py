def abrir(cliente, solicitante, **extra):
    dados = {
        "titulo": "Impressora sem toner",
        "descricao": "A impressora do 2º andar está sem toner.",
        "categoria": "hardware",
        "solicitante_id": solicitante,
    }
    dados.update(extra)
    r = cliente.post("/chamados", json=dados)
    assert r.status_code == 201, r.text
    return r.json()


def test_saude(cliente):
    assert cliente.get("/saude").json()["status"] == "ok"


def test_email_duplicado_retorna_409(cliente, equipe):
    r = cliente.post("/usuarios", json={"nome": "Outra Paula", "email": "PAULA@empresa.com", "papel": "solicitante"})
    assert r.status_code == 409


def test_abrir_chamado_define_prioridade_e_prazo(cliente, equipe):
    c = abrir(
        cliente, equipe["solicitante"], titulo="ERP fora do ar", descricao="O ERP parou para todos os usuários.", categoria="software"
    )
    assert c["prioridade"] == "critica"
    assert c["status"] == "aberto"
    assert c["historico"][0]["evento"] == "abertura"
    assert "automaticamente" in c["historico"][0]["descricao"]


def test_prioridade_informada_e_respeitada(cliente, equipe):
    assert abrir(cliente, equipe["solicitante"], prioridade="baixa")["prioridade"] == "baixa"


def test_validacao_de_entrada(cliente, equipe):
    r = cliente.post(
        "/chamados", json={"titulo": "x", "descricao": "curta", "categoria": "inexistente", "solicitante_id": equipe["solicitante"]}
    )
    assert r.status_code == 422


def test_solicitante_inexistente_retorna_404(cliente):
    r = cliente.post(
        "/chamados",
        json={"titulo": "Teste de chamado", "descricao": "Descrição longa o bastante", "categoria": "outros", "solicitante_id": 999},
    )
    assert r.status_code == 404


def test_fluxo_completo_de_atendimento(cliente, equipe):
    c = abrir(cliente, equipe["solicitante"])
    url = f"/chamados/{c['id']}"

    r = cliente.post(f"{url}/atribuir", json={"atendente_id": equipe["atendente"], "autor_id": equipe["gestor"]})
    assert r.json()["status"] == "em_atendimento"

    r = cliente.post(f"{url}/comentarios", json={"autor_id": equipe["atendente"], "texto": "Toner solicitado ao almoxarifado."})
    assert r.status_code == 201

    r = cliente.post(f"{url}/status", json={"status": "resolvido", "autor_id": equipe["atendente"], "observacao": "toner trocado"})
    assert r.json()["status"] == "resolvido" and r.json()["resolvido_em"]

    r = cliente.post(f"{url}/status", json={"status": "fechado", "autor_id": equipe["solicitante"]})
    detalhe = cliente.get(url).json()
    assert detalhe["status"] == "fechado"
    assert [h["evento"] for h in detalhe["historico"]] == ["abertura", "atribuicao", "status", "status", "status"]
    assert len(detalhe["comentarios"]) == 1


def test_nao_pula_etapas(cliente, equipe):
    c = abrir(cliente, equipe["solicitante"])
    r = cliente.post(f"/chamados/{c['id']}/status", json={"status": "resolvido", "autor_id": equipe["atendente"]})
    assert r.status_code == 422
    assert "não é possível" in r.json()["erro"]


def test_solicitante_nao_pode_ser_atendente(cliente, equipe):
    c = abrir(cliente, equipe["solicitante"])
    r = cliente.post(f"/chamados/{c['id']}/atribuir", json={"atendente_id": equipe["solicitante"], "autor_id": equipe["gestor"]})
    assert r.status_code == 422


def test_nao_comenta_em_chamado_cancelado(cliente, equipe):
    c = abrir(cliente, equipe["solicitante"])
    cliente.post(f"/chamados/{c['id']}/status", json={"status": "cancelado", "autor_id": equipe["solicitante"]})
    r = cliente.post(f"/chamados/{c['id']}/comentarios", json={"autor_id": equipe["solicitante"], "texto": "oi"})
    assert r.status_code == 422


def test_filtros_e_paginacao(cliente, equipe):
    for _ in range(3):
        abrir(cliente, equipe["solicitante"])
    abrir(cliente, equipe["solicitante"], titulo="Servidor fora do ar", categoria="rede")
    r = cliente.get("/chamados", params={"prioridade": "critica"}).json()
    assert r["total"] == 1
    r = cliente.get("/chamados", params={"limite": 2}).json()
    assert r["total"] == 4 and len(r["itens"]) == 2


def test_indicadores(cliente, equipe):
    c = abrir(cliente, equipe["solicitante"])
    cliente.post(f"/chamados/{c['id']}/atribuir", json={"atendente_id": equipe["atendente"], "autor_id": equipe["gestor"]})
    cliente.post(f"/chamados/{c['id']}/status", json={"status": "resolvido", "autor_id": equipe["atendente"]})
    abrir(cliente, equipe["solicitante"])
    i = cliente.get("/indicadores").json()
    assert i["total"] == 2
    assert i["por_status"] == {"resolvido": 1, "aberto": 1}
    assert i["resolvidos_no_prazo_pct"] == 100.0


def test_chamado_inexistente(cliente):
    assert cliente.get("/chamados/12345").status_code == 404
