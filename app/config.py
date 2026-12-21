"""Configurações da API e da rotina de SLA."""

import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./chamados.db")
# Horas até o chamado ser fechado automaticamente após ser resolvido (RN07)
HORAS_FECHAMENTO_AUTOMATICO = int(os.getenv("HORAS_FECHAMENTO_AUTOMATICO", "72"))
