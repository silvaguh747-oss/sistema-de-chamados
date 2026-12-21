"""Formato dos dados de entrada e saída da API (validação com Pydantic)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .modelos import Categoria, Papel, Prioridade, Status


class Saida(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class UsuarioEntrada(BaseModel):
    nome: str = Field(min_length=2, max_length=120, examples=["Ana Souza"])
    email: EmailStr = Field(examples=["ana@empresa.com"])
    papel: Papel


class UsuarioSaida(Saida):
    id: int
    nome: str
    email: str
    papel: Papel
    ativo: bool


class ChamadoEntrada(BaseModel):
    titulo: str = Field(min_length=5, max_length=150, examples=["Sistema de vendas fora do ar"])
    descricao: str = Field(min_length=10, examples=["Desde as 9h ninguém consegue acessar o sistema de vendas."])
    categoria: Categoria
    solicitante_id: int
    prioridade: Prioridade | None = Field(None, description="Se não for informada, é definida automaticamente (RN01)")


class AtribuicaoEntrada(BaseModel):
    atendente_id: int
    autor_id: int


class StatusEntrada(BaseModel):
    status: Status
    autor_id: int
    observacao: str | None = Field(None, max_length=250)


class ComentarioEntrada(BaseModel):
    autor_id: int
    texto: str = Field(min_length=1)


class ComentarioSaida(Saida):
    id: int
    autor_id: int
    texto: str
    criado_em: datetime


class HistoricoSaida(Saida):
    autor_id: int | None
    evento: str
    descricao: str
    criado_em: datetime


class ChamadoResumo(Saida):
    id: int
    titulo: str
    categoria: Categoria
    prioridade: Prioridade
    status: Status
    solicitante_id: int
    atendente_id: int | None
    prazo: datetime
    atrasado: bool = False
    nivel_escalonamento: int
    criado_em: datetime
    resolvido_em: datetime | None


class ChamadoDetalhe(ChamadoResumo):
    descricao: str
    comentarios: list[ComentarioSaida]
    historico: list[HistoricoSaida]


class Pagina(BaseModel):
    total: int
    itens: list[ChamadoResumo]


class Indicadores(BaseModel):
    total: int
    por_status: dict[str, int]
    por_prioridade: dict[str, int]
    atrasados: int
    resolvidos_no_prazo_pct: float | None = Field(description="% de chamados resolvidos dentro do SLA")
    tempo_medio_resolucao_horas: float | None


class ResultadoAutomacao(BaseModel):
    escalonados: list[int]
    fechados_automaticamente: list[int]
