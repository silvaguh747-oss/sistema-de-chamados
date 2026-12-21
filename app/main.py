"""Ponto de entrada da API: uvicorn app.main:app --reload"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from . import __version__
from .database import Base, engine
from .regras import RegraViolada
from .rotas import chamados, gestao, usuarios
from .servicos import Conflito, NaoEncontrado


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Sistema de Chamados",
    version=__version__,
    description=(
        "Use **GET /usuarios** para consultar os IDs da demonstração. Se a lista estiver vazia, "
        "cadastre um solicitante em **POST /usuarios**.\n\n"
        "Em **POST /chamados**, use o ID do solicitante e omita o campo `prioridade` para testar a classificação. "
        "Depois, consulte o histórico em **GET /chamados/{chamado_id}**.\n\n"
        "Os horários estão em UTC. Esta demonstração não tem login. Use dados fictícios."
    ),
    lifespan=ciclo_de_vida,
)
app.include_router(usuarios.router)
app.include_router(chamados.router)
app.include_router(gestao.router)


def _erro(codigo: int):
    async def tratador(_: Request, exc: Exception):
        return JSONResponse(status_code=codigo, content={"erro": str(exc)})

    return tratador


app.add_exception_handler(NaoEncontrado, _erro(404))
app.add_exception_handler(Conflito, _erro(409))
app.add_exception_handler(RegraViolada, _erro(422))


@app.get("/saude", tags=["Infra"], summary="Verificação de saúde")
def saude():
    return {"status": "ok", "versao": __version__}
