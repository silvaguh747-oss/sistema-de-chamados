"""Modelo de dados (ver docs/04-modelagem.md)."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base
from .tempo import agora


class Papel(enum.StrEnum):
    SOLICITANTE = "solicitante"
    ATENDENTE = "atendente"
    GESTOR = "gestor"


class Categoria(enum.StrEnum):
    ACESSO = "acesso"
    HARDWARE = "hardware"
    SOFTWARE = "software"
    REDE = "rede"
    OUTROS = "outros"


class Prioridade(enum.StrEnum):
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


class Status(enum.StrEnum):
    ABERTO = "aberto"
    EM_ATENDIMENTO = "em_atendimento"
    AGUARDANDO_SOLICITANTE = "aguardando_solicitante"
    RESOLVIDO = "resolvido"
    FECHADO = "fechado"
    CANCELADO = "cancelado"


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    papel: Mapped[Papel] = mapped_column(Enum(Papel, native_enum=False))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Chamado(Base):
    __tablename__ = "chamados"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(150))
    descricao: Mapped[str] = mapped_column(Text)
    categoria: Mapped[Categoria] = mapped_column(Enum(Categoria, native_enum=False))
    prioridade: Mapped[Prioridade] = mapped_column(Enum(Prioridade, native_enum=False), index=True)
    status: Mapped[Status] = mapped_column(Enum(Status, native_enum=False), default=Status.ABERTO, index=True)
    solicitante_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    atendente_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    prazo: Mapped[datetime] = mapped_column(DateTime, index=True)
    nivel_escalonamento: Mapped[int] = mapped_column(Integer, default=0)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=agora, onupdate=agora)
    resolvido_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    solicitante: Mapped[Usuario] = relationship(foreign_keys=[solicitante_id])
    atendente: Mapped[Usuario | None] = relationship(foreign_keys=[atendente_id])
    comentarios: Mapped[list[Comentario]] = relationship(back_populates="chamado", order_by="Comentario.id", cascade="all, delete-orphan")
    historico: Mapped[list[Historico]] = relationship(back_populates="chamado", order_by="Historico.id", cascade="all, delete-orphan")


class Comentario(Base):
    __tablename__ = "comentarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    chamado_id: Mapped[int] = mapped_column(ForeignKey("chamados.id"), index=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    texto: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)

    chamado: Mapped[Chamado] = relationship(back_populates="comentarios")


class Historico(Base):
    """Trilha de auditoria: toda mudança de status, atribuição ou escalonamento."""

    __tablename__ = "historico"

    id: Mapped[int] = mapped_column(primary_key=True)
    chamado_id: Mapped[int] = mapped_column(ForeignKey("chamados.id"), index=True)
    autor_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)  # None = automação
    evento: Mapped[str] = mapped_column(String(40))
    descricao: Mapped[str] = mapped_column(String(300))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)

    chamado: Mapped[Chamado] = relationship(back_populates="historico")
