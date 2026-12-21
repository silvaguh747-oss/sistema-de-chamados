from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from .. import servicos
from ..database import get_db
from ..esquemas import UsuarioEntrada, UsuarioSaida

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.post("", response_model=UsuarioSaida, status_code=status.HTTP_201_CREATED, summary="Cadastrar usuário")
def criar(dados: UsuarioEntrada, db: Session = Depends(get_db)):
    return servicos.criar_usuario(db, dados)


@router.get("", response_model=list[UsuarioSaida], summary="Listar usuários")
def listar(db: Session = Depends(get_db)):
    return servicos.listar_usuarios(db)
