from datetime import datetime

import pytest

from app import regras
from app.modelos import Categoria, Papel, Prioridade, Status


@pytest.mark.parametrize(
    "categoria,titulo,descricao,esperada",
    [
        (Categoria.SOFTWARE, "Sistema de vendas fora do ar", "Ninguém consegue acessar", Prioridade.CRITICA),
        (Categoria.OUTROS, "Pedido URGENTE", "Preciso disso hoje", Prioridade.CRITICA),
        (Categoria.ACESSO, "Não consigo entrar no e-mail", "Senha expirou", Prioridade.ALTA),
        (Categoria.REDE, "Wi-fi da sala 3", "Sinal fraco perto da janela", Prioridade.ALTA),
        (Categoria.HARDWARE, "Trocar mouse", "O botão direito está gasto", Prioridade.MEDIA),
        (Categoria.OUTROS, "Dúvida sobre impressão", "Como imprimo frente e verso?", Prioridade.BAIXA),
    ],
)
def test_classificacao_automatica_de_prioridade(categoria, titulo, descricao, esperada):
    assert regras.classificar_prioridade(categoria, titulo, descricao) == esperada


@pytest.mark.parametrize(
    "prioridade,horas", [(Prioridade.CRITICA, 4), (Prioridade.ALTA, 8), (Prioridade.MEDIA, 24), (Prioridade.BAIXA, 72)]
)
def test_prazo_por_prioridade(prioridade, horas):
    inicio = datetime(2026, 12, 1, 9, 0)
    assert (regras.calcular_prazo(prioridade, inicio) - inicio).total_seconds() == horas * 3600


@pytest.mark.parametrize(
    "atual,novo",
    [(Status.ABERTO, Status.EM_ATENDIMENTO), (Status.EM_ATENDIMENTO, Status.RESOLVIDO), (Status.RESOLVIDO, Status.EM_ATENDIMENTO)],
)
def test_transicoes_validas(atual, novo):
    regras.validar_transicao(atual, novo)


@pytest.mark.parametrize(
    "atual,novo",
    [
        (Status.ABERTO, Status.RESOLVIDO),
        (Status.ABERTO, Status.FECHADO),
        (Status.FECHADO, Status.ABERTO),
        (Status.CANCELADO, Status.EM_ATENDIMENTO),
    ],
)
def test_transicoes_invalidas(atual, novo):
    with pytest.raises(regras.RegraViolada):
        regras.validar_transicao(atual, novo)


def test_solicitante_nao_pode_atender():
    with pytest.raises(regras.RegraViolada):
        regras.validar_atendente(Papel.SOLICITANTE)
    regras.validar_atendente(Papel.ATENDENTE)


def test_atraso_nao_conta_quando_aguardando_solicitante():
    prazo, depois = datetime(2026, 12, 1, 9), datetime(2026, 12, 2, 9)
    assert regras.esta_atrasado(Status.EM_ATENDIMENTO, prazo, depois)
    assert not regras.esta_atrasado(Status.AGUARDANDO_SOLICITANTE, prazo, depois)


def test_elevar_prioridade():
    assert regras.elevar(Prioridade.MEDIA) == Prioridade.ALTA
    assert regras.elevar(Prioridade.CRITICA) == Prioridade.CRITICA
