import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.rate_limit import limit_api_requests
from app.db.session import get_db
from app.main import app

# Remove only the rate-limit middleware from this app.
print(app.user_middleware)
app.user_middleware = []
app.build_middleware_stack()


def _refuse_unless_test_database(url: str) -> None:
    name = make_url(url).database or ""
    if "test" not in name.lower():
        pytest.exit(f"Refusing to run integration tests: database '{name}' does not look like test db")


@pytest.fixture(scope="session")
def engine():
    url = os.environ["DATABASE_URL"]
    _refuse_unless_test_database(url)
    engine = create_engine(url)
    if "alembic_version" not in inspect(engine).get_table_names():
        pytest.exit("The test database has no migrations applied. Run 'alembic upgrade head'")
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(engine):
    """A session whose changes are rolled back after each test.

    The whole test runs inside one outer transaction. Anything the app
    "commits" is only a savepoint inside it, so every test starts from an empty
    database without paying to rebuild the schema each time.
    """
    connection = engine.connect()
    outer = connection.begin()
    session = sessionmaker(bind=connection, join_transaction_mode="create_savepoint")()
    try:
        yield session
    finally:
        session.close()
        outer.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    """A test client whose requests use the same rolled-back session."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)
