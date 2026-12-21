"""Casos de uso do sistema: aplicam as regras e gravam no banco."""

from __future__ import annotations

from collections import Counter
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import regras
from .esquemas import ChamadoEntrada, UsuarioEntrada
from .modelos import Chamado, Comentario, Historico, Prioridade, Status, Usuario
from .tempo import agora


class NaoEncontrado(LookupError):
    pass


class Conflito(ValueError):
    pass


def _usuario(db: Session, usuario_id: int) -> Usuario:
    usuario = db.get(Usuario, usuario_id)
    if usuario is None or not usuario.ativo:
        raise NaoEncontrado(f"usuário {usuario_id} não encontrado")
    return usuario


def buscar_chamado(db: Session, chamado_id: int) -> Chamado:
    chamado = db.get(Chamado, chamado_id)
    if chamado is None:
        raise NaoEncontrado(f"chamado {chamado_id} não encontrado")
    return chamado


def _registrar(chamado: Chamado, evento: str, descricao: str, autor_id: int | None) -> None:
    chamado.historico.append(Historico(evento=evento, descricao=descricao, autor_id=autor_id))


# Usuários -------------------------------------------------------------------


def criar_usuario(db: Session, dados: UsuarioEntrada) -> Usuario:
    if db.scalar(select(Usuario).where(Usuario.email == dados.email.lower())):
        raise Conflito(f"já existe usuário com o e-mail {dados.email}")
    usuario = Usuario(nome=dados.nome, email=dados.email.lower(), papel=dados.papel)
    db.add(usuario)
    db.commit()
    return usuario


def listar_usuarios(db: Session) -> list[Usuario]:
    return list(db.scalars(select(Usuario).order_by(Usuario.id)))


# Chamados -------------------------------------------------------------------


def abrir_chamado(db: Session, dados: ChamadoEntrada) -> Chamado:
    _usuario(db, dados.solicitante_id)
    automatica = dados.prioridade is None
    prioridade = dados.prioridade or regras.classificar_prioridade(dados.categoria, dados.titulo, dados.descricao)
    criado = agora()
    chamado = Chamado(
        titulo=dados.titulo,
        descricao=dados.descricao,
        categoria=dados.categoria,
        prioridade=prioridade,
        status=Status.ABERTO,
        solicitante_id=dados.solicitante_id,
        prazo=regras.calcular_prazo(prioridade, criado),
        criado_em=criado,
    )
    origem = "definida automaticamente" if automatica else "informada"
    _registrar(chamado, "abertura", f"chamado aberto com prioridade {prioridade.value} ({origem})", dados.solicitante_id)
    db.add(chamado)
    db.commit()
    return chamado


def listar_chamados(
    db: Session,
    status: Status | None = None,
    prioridade: Prioridade | None = None,
    atendente_id: int | None = None,
    somente_atrasados: bool = False,
    limite: int = 20,
    deslocamento: int = 0,
) -> tuple[int, list[Chamado]]:
    consulta = select(Chamado)
    if status:
        consulta = consulta.where(Chamado.status == status)
    if prioridade:
        consulta = consulta.where(Chamado.prioridade == prioridade)
    if atendente_id:
        consulta = consulta.where(Chamado.atendente_id == atendente_id)
    if somente_atrasados:
        consulta = consulta.where(Chamado.status.in_(regras.STATUS_COM_SLA_ATIVO), Chamado.prazo < agora())

    total = db.scalar(select(func.count()).select_from(consulta.subquery()))
    itens = db.scalars(consulta.order_by(Chamado.prazo).limit(limite).offset(deslocamento))
    return total, list(itens)


def atribuir(db: Session, chamado_id: int, atendente_id: int, autor_id: int) -> Chamado:
    chamado = buscar_chamado(db, chamado_id)
    atendente = _usuario(db, atendente_id)
    _usuario(db, autor_id)
    regras.validar_atendente(atendente.papel)
    if chamado.status in regras.STATUS_ENCERRADOS:
        raise regras.RegraViolada(f"chamado está '{chamado.status.value}' e não pode ser atribuído")

    chamado.atendente_id = atendente.id
    _registrar(chamado, "atribuicao", f"atribuído a {atendente.nome}", autor_id)
    if chamado.status == Status.ABERTO:
        chamado.status = Status.EM_ATENDIMENTO
        _registrar(chamado, "status", "aberto -> em_atendimento", autor_id)
    db.commit()
    return chamado


def mudar_status(db: Session, chamado_id: int, novo: Status, autor_id: int, observacao: str | None = None) -> Chamado:
    chamado = buscar_chamado(db, chamado_id)
    _usuario(db, autor_id)
    regras.validar_transicao(chamado.status, novo)
    if novo == Status.EM_ATENDIMENTO and chamado.atendente_id is None:
        raise regras.RegraViolada("atribua um atendente antes de iniciar o atendimento")

    anterior = chamado.status
    chamado.status = novo
    if novo == Status.RESOLVIDO:
        chamado.resolvido_em = agora()
    elif anterior == Status.RESOLVIDO:  # reabertura
        chamado.resolvido_em = None
    descricao = f"{anterior.value} -> {novo.value}" + (f": {observacao}" if observacao else "")
    _registrar(chamado, "status", descricao, autor_id)
    db.commit()
    return chamado


def comentar(db: Session, chamado_id: int, autor_id: int, texto: str) -> Comentario:
    chamado = buscar_chamado(db, chamado_id)
    _usuario(db, autor_id)
    if chamado.status in {Status.FECHADO, Status.CANCELADO}:
        raise regras.RegraViolada("não é possível comentar em chamado encerrado")
    comentario = Comentario(autor_id=autor_id, texto=texto)
    chamado.comentarios.append(comentario)
    db.commit()
    return comentario


# Indicadores ----------------------------------------------------------------


def indicadores(db: Session, momento: datetime | None = None) -> dict:
    momento = momento or agora()
    chamados = list(db.scalars(select(Chamado)))
    resolvidos = [c for c in chamados if c.resolvido_em is not None]
    no_prazo = [c for c in resolvidos if c.resolvido_em <= c.prazo]
    horas = [(c.resolvido_em - c.criado_em).total_seconds() / 3600 for c in resolvidos]

    return {
        "total": len(chamados),
        "por_status": dict(Counter(c.status.value for c in chamados)),
        "por_prioridade": dict(Counter(c.prioridade.value for c in chamados)),
        "atrasados": sum(regras.esta_atrasado(c.status, c.prazo, momento) for c in chamados),
        "resolvidos_no_prazo_pct": round(100 * len(no_prazo) / len(resolvidos), 1) if resolvidos else None,
        "tempo_medio_resolucao_horas": round(sum(horas) / len(horas), 1) if horas else None,
    }
