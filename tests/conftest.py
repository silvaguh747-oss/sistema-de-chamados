import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, criar_engine, get_db
from app.main import app


@pytest.fixture
def sessao_fabrica():
    engine = criar_engine("sqlite://", poolclass=StaticPool)
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def db(sessao_fabrica):
    with sessao_fabrica() as sessao:
        yield sessao


@pytest.fixture
def cliente(sessao_fabrica):
    def _db():
        with sessao_fabrica() as sessao:
            yield sessao

    app.dependency_overrides[get_db] = _db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def equipe(cliente):
    def novo(nome, papel):
        r = cliente.post("/usuarios", json={"nome": nome, "email": f"{nome.lower()}@empresa.com", "papel": papel})
        assert r.status_code == 201, r.text
        return r.json()["id"]

    return {"solicitante": novo("Paula", "solicitante"), "atendente": novo("Rafael", "atendente"), "gestor": novo("Marta", "gestor")}
