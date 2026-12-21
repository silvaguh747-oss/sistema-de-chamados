from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from .. import regras, servicos
from ..database import get_db
from ..esquemas import (
    AtribuicaoEntrada,
    ChamadoDetalhe,
    ChamadoEntrada,
    ChamadoResumo,
    ComentarioEntrada,
    ComentarioSaida,
    Pagina,
    StatusEntrada,
)
from ..modelos import Chamado, Prioridade, Status
from ..tempo import agora

router = APIRouter(prefix="/chamados", tags=["Chamados"])


def _com_atraso(chamado: Chamado, esquema=ChamadoResumo):
    saida = esquema.model_validate(chamado)
    saida.atrasado = regras.esta_atrasado(chamado.status, chamado.prazo, agora())
    return saida


@router.post("", response_model=ChamadoDetalhe, status_code=status.HTTP_201_CREATED, summary="Abrir chamado")
def abrir(dados: ChamadoEntrada, db: Session = Depends(get_db)):
    """Experimente trocar “Erro ao salvar a ordem de serviço” por “Sistema fora do ar” e compare os prazos sem informar a prioridade."""
    return _com_atraso(servicos.abrir_chamado(db, dados), ChamadoDetalhe)


@router.get("", response_model=Pagina, summary="Listar chamados")
def listar(
    status_: Status | None = Query(None, alias="status"),
    prioridade: Prioridade | None = None,
    atendente_id: int | None = None,
    atrasados: bool = Query(False, description="Somente chamados com SLA estourado"),
    limite: int = Query(20, ge=1, le=100),
    deslocamento: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    total, itens = servicos.listar_chamados(db, status_, prioridade, atendente_id, atrasados, limite, deslocamento)
    return Pagina(total=total, itens=[_com_atraso(c) for c in itens])


@router.get("/{chamado_id}", response_model=ChamadoDetalhe, summary="Detalhar chamado")
def detalhar(chamado_id: int, db: Session = Depends(get_db)):
    return _com_atraso(servicos.buscar_chamado(db, chamado_id), ChamadoDetalhe)


@router.post("/{chamado_id}/atribuir", response_model=ChamadoDetalhe, summary="Atribuir a um atendente")
def atribuir(chamado_id: int, dados: AtribuicaoEntrada, db: Session = Depends(get_db)):
    return _com_atraso(servicos.atribuir(db, chamado_id, dados.atendente_id, dados.autor_id), ChamadoDetalhe)


@router.post("/{chamado_id}/status", response_model=ChamadoDetalhe, summary="Mudar status")
def mudar_status(chamado_id: int, dados: StatusEntrada, db: Session = Depends(get_db)):
    """Atribua o chamado a um atendente antes de marcar como resolvido. Uma transição inválida retorna HTTP 422."""
    return _com_atraso(servicos.mudar_status(db, chamado_id, dados.status, dados.autor_id, dados.observacao), ChamadoDetalhe)


@router.post("/{chamado_id}/comentarios", response_model=ComentarioSaida, status_code=status.HTTP_201_CREATED, summary="Comentar")
def comentar(chamado_id: int, dados: ComentarioEntrada, db: Session = Depends(get_db)):
    return servicos.comentar(db, chamado_id, dados.autor_id, dados.texto)
