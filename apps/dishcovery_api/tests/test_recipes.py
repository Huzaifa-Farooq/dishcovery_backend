import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.session import get_db
from app.db.base_class import Base
from app.main import app
import os
from dishcovery_core.models.recipe import Recipe


# Use environment variable DATABASE_URL if present (set in GitHub Actions)
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/test_db"  # local dev
)

engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override the get_db dependency to use test DB
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_test_data():
    """Setup sample recipes for tests"""
    db = TestingSessionLocal()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    recipe1 = Recipe(
        recipe_id="1",
        title="Spaghetti Carbonara",
        cuisine_group="Italian",
        cuisine_subregion="Italian",
        cuisine_country="Italy",
        ingredients=[{"name": "spaghetti"}, {"name": "egg"}],
        calories=500,
        protein=20,
        fat=15,
    )
    recipe2 = Recipe(
        recipe_id="2",
        title="Dal Tadka",
        cuisine_group="SubContinent",
        ingredients=[{"name": "lentils"}],
        calories=300,
        protein=12,
        fat=8,
    )
    db.add_all([recipe1, recipe2])
    db.commit()
    db.close()
    yield


def test_list_recipes():
    """Check API endpoint returns list"""
    response = client.get("/api/v1/recipes/search?skip=0&limit=10")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, dict)
    assert isinstance(data['items'], list)
    assert "total" in data
    assert data["total"] == 2
    assert len(data["items"]) == 2


def test_get_regions():
    response = client.get("/api/v1/recipes/regions")
    assert response.status_code == 200


def test_get_countries():
    response = client.get("/api/v1/recipes/countries")
    assert response.status_code == 200


def test_get_recipe_invalid():
    response = client.get("/api/v1/recipes/by_id/999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"


def test_search_by_country():
    response = client.get("/api/v1/recipes/search?cuisine_country=Italy")
    data = response.json()
    assert response.status_code == 200
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Spaghetti Carbonara"
    assert data["items"][0]["cuisine_subregion"] == "Italian"


def test_search_by_calories_range():
    response = client.get("/api/v1/recipes/search?min_calories=400&max_calories=600")
    data = response.json()
    assert response.status_code == 200
    assert data["total"] == 1
    assert data["items"][0]["title"] == "Spaghetti Carbonara"


def test_get_recipe_by_id():
    response = client.get("/api/v1/recipes/by_id/1")
    data = response.json()
    assert response.status_code == 200
    assert data["title"] == "Spaghetti Carbonara"
