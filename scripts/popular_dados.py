"""Popula o banco com usuários e chamados fictícios para demonstração.

Uso: python -m scripts.popular_dados
"""

from datetime import timedelta

from app import regras
from app.database import Base, SessionLocal, engine
from app.modelos import Categoria, Chamado, Historico, Papel, Status, Usuario
from app.tempo import agora

USUARIOS = [
    ("Paula Lima", "paula@example.com", Papel.SOLICITANTE),
    ("João Pedro", "joao@example.com", Papel.SOLICITANTE),
    ("Rafael Costa", "rafael@example.com", Papel.ATENDENTE),
    ("Bianca Rocha", "bianca@example.com", Papel.ATENDENTE),
    ("Marta Alves", "marta@example.com", Papel.GESTOR),
]

CHAMADOS = [
    # titulo, descricao, categoria, status, horas atrás, atendente (índice) ou None
    (
        "ERP fora do ar",
        "Ninguém consegue emitir nota fiscal. Testamos em dois computadores.",
        Categoria.SOFTWARE,
        Status.EM_ATENDIMENTO,
        6,
        2,
    ),
    ("Não consigo acessar o e-mail", "Aparece erro de senha expirada.", Categoria.ACESSO, Status.RESOLVIDO, 30, 3),
    (
        "Wi-Fi lento na sala de reunião",
        "A chamada cai no Wi-Fi da sala. No cabo, a reunião segue normal.",
        Categoria.REDE,
        Status.ABERTO,
        10,
        None,
    ),
    (
        "Trocar teclado",
        "Preciso apertar Enter duas vezes pra confirmar o pedido.",
        Categoria.HARDWARE,
        Status.AGUARDANDO_SOLICITANTE,
        40,
        2,
    ),
    ("Instalar Power BI", "Recebi o arquivo de vendas do mês e preciso abrir o painel no PC.", Categoria.SOFTWARE, Status.ABERTO, 2, None),
    ("Dúvida sobre impressora", "Como mando uma nota digitalizada direto pro meu e-mail?", Categoria.OUTROS, Status.FECHADO, 100, 3),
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
        for indice, (titulo, descricao, categoria, status, horas, atendente) in enumerate(CHAMADOS):
            criado = agora() - timedelta(hours=horas)
            prioridade = regras.classificar_prioridade(categoria, titulo, descricao)
            c = Chamado(
                titulo=titulo,
                descricao=descricao,
                categoria=categoria,
                prioridade=prioridade,
                status=status,
                solicitante_id=usuarios[indice % 2].id,
                atendente_id=usuarios[atendente].id if atendente is not None else None,
                prazo=regras.calcular_prazo(prioridade, criado),
                criado_em=criado,
                resolvido_em=criado + timedelta(hours=5) if status in {Status.RESOLVIDO, Status.FECHADO} else None,
            )
            c.historico.append(
                Historico(
                    evento="abertura",
                    descricao=f"chamado aberto com prioridade {prioridade.value} (definida automaticamente)",
                    autor_id=c.solicitante_id,
                    criado_em=criado,
                )
            )
            if atendente is not None:
                tecnico = usuarios[atendente]
                inicio = criado + timedelta(minutes=15)
                c.historico.extend(
                    [
                        Historico(evento="atribuicao", descricao=f"atribuído a {tecnico.nome}", autor_id=tecnico.id, criado_em=inicio),
                        Historico(evento="status", descricao="aberto -> em_atendimento", autor_id=tecnico.id, criado_em=inicio),
                    ]
                )
                if status == Status.AGUARDANDO_SOLICITANTE:
                    c.historico.append(
                        Historico(
                            evento="status",
                            descricao="em_atendimento -> aguardando_solicitante: pedi o número da estação para levar outro teclado.",
                            autor_id=tecnico.id,
                            criado_em=inicio + timedelta(minutes=10),
                        )
                    )
                if c.resolvido_em:
                    c.historico.append(
                        Historico(evento="status", descricao="em_atendimento -> resolvido", autor_id=tecnico.id, criado_em=c.resolvido_em)
                    )
                if status == Status.FECHADO:
                    c.historico.append(
                        Historico(
                            evento="status",
                            descricao="resolvido -> fechado: consegui enviar a nota.",
                            autor_id=c.solicitante_id,
                            criado_em=criado + timedelta(hours=6),
                        )
                    )
            c.atualizado_em = c.historico[-1].criado_em
            db.add(c)
        db.commit()
        print(f"{len(USUARIOS)} usuários e {len(CHAMADOS)} chamados criados.")


if __name__ == "__main__":
    main()
