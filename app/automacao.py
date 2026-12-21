"""Rotina automática de SLA.

Pode ser chamada pela API (POST /automacao/executar) ou agendada no
servidor (cron, Agendador de Tarefas, Kubernetes CronJob):

    python -m app.automacao
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import regras
from .config import HORAS_FECHAMENTO_AUTOMATICO
from .modelos import Chamado, Historico, Prioridade, Status
from .tempo import agora

log = logging.getLogger("automacao")


def escalonar_atrasados(db: Session, momento: datetime) -> list[int]:
    """RN05: chamado que passou do prazo sobe de prioridade e ganha um novo prazo."""
    atrasados = db.scalars(
        select(Chamado).where(Chamado.status.in_(regras.STATUS_COM_SLA_ATIVO), Chamado.prazo < momento).order_by(Chamado.id)
    )
    ids = []
    for chamado in atrasados:
        anterior = chamado.prioridade
        chamado.prioridade = regras.elevar(anterior)
        chamado.nivel_escalonamento += 1
        chamado.prazo = regras.calcular_prazo(chamado.prioridade, momento)
        subiu = (
            f"prioridade {anterior.value} -> {chamado.prioridade.value}" if anterior != Prioridade.CRITICA else "prioridade já era crítica"
        )
        chamado.historico.append(
            Historico(
                evento="escalonamento",
                descricao=f"SLA estourado: escalonado para nível {chamado.nivel_escalonamento}, {subiu}",
                autor_id=None,
            )
        )
        log.warning("Chamado #%d escalonado (nível %d)", chamado.id, chamado.nivel_escalonamento)
        ids.append(chamado.id)
    return ids


def fechar_resolvidos_antigos(db: Session, momento: datetime, horas: int = HORAS_FECHAMENTO_AUTOMATICO) -> list[int]:
    """RN07: chamado resolvido sem retorno do solicitante é fechado após N horas."""
    limite = momento - timedelta(hours=horas)
    antigos = db.scalars(select(Chamado).where(Chamado.status == Status.RESOLVIDO, Chamado.resolvido_em < limite).order_by(Chamado.id))
    ids = []
    for chamado in antigos:
        chamado.status = Status.FECHADO
        chamado.historico.append(
            Historico(evento="status", descricao=f"resolvido -> fechado: fechamento automático após {horas}h sem retorno", autor_id=None)
        )
        log.info("Chamado #%d fechado automaticamente", chamado.id)
        ids.append(chamado.id)
    return ids


def executar(db: Session, momento: datetime | None = None) -> dict[str, list[int]]:
    momento = momento or agora()
    resultado = {
        "escalonados": escalonar_atrasados(db, momento),
        "fechados_automaticamente": fechar_resolvidos_antigos(db, momento),
    }
    db.commit()
    return resultado


if __name__ == "__main__":
    from .database import Base, SessionLocal, engine

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(name)s: %(message)s")
    Base.metadata.create_all(engine)
    with SessionLocal() as sessao:
        r = executar(sessao)
    log.info("Escalonados: %s | Fechados automaticamente: %s", r["escalonados"] or "nenhum", r["fechados_automaticamente"] or "nenhum")
