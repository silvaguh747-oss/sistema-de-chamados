from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import automacao, servicos
from ..database import get_db
from ..esquemas import Indicadores, ResultadoAutomacao

router = APIRouter(tags=["Gestão e automação"])


@router.get("/indicadores", response_model=Indicadores, summary="Indicadores do atendimento")
def indicadores(db: Session = Depends(get_db)):
    """Painel para o gestor: volume, atrasos, % resolvido no prazo e tempo médio de resolução."""
    return servicos.indicadores(db)


@router.post("/automacao/executar", response_model=ResultadoAutomacao, summary="Executar rotina de SLA")
def executar_automacao(db: Session = Depends(get_db)):
    """Escalona chamados atrasados (RN05) e fecha resolvidos sem retorno (RN07)."""
    return automacao.executar(db)
