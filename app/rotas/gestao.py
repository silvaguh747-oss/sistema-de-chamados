from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import automacao, servicos
from ..database import get_db
from ..esquemas import Indicadores, ResultadoAutomacao

router = APIRouter(tags=["Gestão e automação"])


@router.get("/indicadores", response_model=Indicadores, summary="Indicadores do atendimento")
def indicadores(db: Session = Depends(get_db)):
    """O percentual considera os chamados com data de resolução e usa o prazo mais recente de cada um."""
    return servicos.indicadores(db)


@router.post("/automacao/executar", response_model=ResultadoAutomacao, summary="Executar rotina de SLA")
def executar_automacao(db: Session = Depends(get_db)):
    """Recalcula o prazo dos atrasados e fecha os chamados que continuam resolvidos após o período de espera. Altera o banco."""
    return automacao.executar(db)
