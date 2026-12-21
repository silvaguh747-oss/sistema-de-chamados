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
    description="API de Help Desk com classificação automática de prioridade, controle de SLA e escalonamento automático.",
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
