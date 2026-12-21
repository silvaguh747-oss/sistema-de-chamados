"""Popula o banco com usuários e chamados fictícios para demonstração.

Uso: python -m scripts.popular_dados
"""

from datetime import timedelta

from app import regras
from app.database import Base, SessionLocal, engine
from app.modelos import Categoria, Chamado, Historico, Papel, Status, Usuario
from app.tempo import agora

USUARIOS = [
    ("Paula Lima", "paula@empresa.com", Papel.SOLICITANTE),
    ("João Pedro", "joao@empresa.com", Papel.SOLICITANTE),
    ("Rafael Costa", "rafael@empresa.com", Papel.ATENDENTE),
    ("Bianca Rocha", "bianca@empresa.com", Papel.ATENDENTE),
    ("Marta Alves", "marta@empresa.com", Papel.GESTOR),
]

CHAMADOS = [
    # titulo, descricao, categoria, status, horas atrás, atendente (índice) ou None
    ("ERP fora do ar", "Desde as 8h ninguém consegue emitir nota fiscal.", Categoria.SOFTWARE, Status.EM_ATENDIMENTO, 6, 2),
    ("Não consigo acessar o e-mail", "Aparece erro de senha expirada.", Categoria.ACESSO, Status.RESOLVIDO, 30, 3),
    ("Wi-fi lento na sala de reunião", "Chamadas de vídeo caindo.", Categoria.REDE, Status.ABERTO, 10, None),
    ("Trocar teclado", "Tecla Enter falhando.", Categoria.HARDWARE, Status.AGUARDANDO_SOLICITANTE, 40, 2),
    ("Instalar Power BI", "Preciso para o relatório do mês.", Categoria.SOFTWARE, Status.ABERTO, 2, None),
    ("Dúvida sobre impressora", "Como digitalizar para o e-mail?", Categoria.OUTROS, Status.FECHADO, 100, 3),
]


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.query(Usuario).count():
            print("Banco já possui dados; nada foi feito.")
            return
        usuarios = [Usuario(nome=n, email=e, papel=p) for n, e, p in USUARIOS]
        db.add_all(usuarios)
        db.flush()
        for titulo, descricao, categoria, status, horas, atendente in CHAMADOS:
            criado = agora() - timedelta(hours=horas)
            prioridade = regras.classificar_prioridade(categoria, titulo, descricao)
            c = Chamado(
                titulo=titulo,
                descricao=descricao,
                categoria=categoria,
                prioridade=prioridade,
                status=status,
                solicitante_id=usuarios[horas % 2].id,
                atendente_id=usuarios[atendente].id if atendente is not None else None,
                prazo=regras.calcular_prazo(prioridade, criado),
                criado_em=criado,
                resolvido_em=criado + timedelta(hours=5) if status in {Status.RESOLVIDO, Status.FECHADO} else None,
            )
            c.historico.append(
                Historico(evento="abertura", descricao=f"chamado aberto com prioridade {prioridade.value}", autor_id=c.solicitante_id)
            )
            db.add(c)
        db.commit()
        print(f"{len(USUARIOS)} usuários e {len(CHAMADOS)} chamados criados.")


if __name__ == "__main__":
    main()
