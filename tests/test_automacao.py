from datetime import timedelta

from app import automacao
from app.modelos import Categoria, Chamado, Papel, Prioridade, Status, Usuario
from app.tempo import agora


def chamado(db, prioridade=Prioridade.MEDIA, status=Status.ABERTO, horas_atras=0, resolvido_horas_atras=None):
    if not db.get(Usuario, 1):
        db.add(Usuario(id=1, nome="Paula", email="p@empresa.com", papel=Papel.SOLICITANTE))
    criado = agora() - timedelta(hours=horas_atras)
    c = Chamado(
        titulo="Teste",
        descricao="Descrição de teste",
        categoria=Categoria.SOFTWARE,
        prioridade=prioridade,
        status=status,
        solicitante_id=1,
        criado_em=criado,
        prazo=criado + timedelta(hours=24),
        resolvido_em=agora() - timedelta(hours=resolvido_horas_atras) if resolvido_horas_atras is not None else None,
    )
    db.add(c)
    db.commit()
    return c


def test_escalona_chamado_atrasado(db):
    c = chamado(db, horas_atras=30)
    r = automacao.executar(db)
    db.refresh(c)
    assert r["escalonados"] == [c.id]
    assert c.prioridade == Prioridade.ALTA
    assert c.nivel_escalonamento == 1
    assert c.prazo > agora()
    assert c.historico[-1].evento == "escalonamento" and c.historico[-1].autor_id is None


def test_nao_escalona_no_prazo_nem_aguardando_solicitante(db):
    chamado(db, horas_atras=2)
    chamado(db, status=Status.AGUARDANDO_SOLICITANTE, horas_atras=50)
    assert automacao.executar(db)["escalonados"] == []


def test_escalonar_de_novo_aumenta_nivel(db):
    c = chamado(db, prioridade=Prioridade.CRITICA, horas_atras=30)
    automacao.executar(db)
    automacao.executar(db, agora() + timedelta(hours=5))
    db.refresh(c)
    assert c.nivel_escalonamento == 2
    assert c.prioridade == Prioridade.CRITICA


def test_fecha_resolvidos_sem_retorno(db):
    antigo = chamado(db, status=Status.RESOLVIDO, resolvido_horas_atras=80)
    recente = chamado(db, status=Status.RESOLVIDO, resolvido_horas_atras=10)
    r = automacao.executar(db)
    db.refresh(antigo)
    db.refresh(recente)
    assert r["fechados_automaticamente"] == [antigo.id]
    assert antigo.status == Status.FECHADO
    assert recente.status == Status.RESOLVIDO


def test_endpoint_de_automacao(cliente):
    assert cliente.post("/automacao/executar").json() == {"escalonados": [], "fechados_automaticamente": []}
