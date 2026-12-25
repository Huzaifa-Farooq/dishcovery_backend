import pytest
from fastapi.testclient import TestClient

from app.api.v1 import recipe as recipe_routes
from app.main import app
from app.schemas.recipe import RecipeSummary, RecipeDetail

PREFIX = "/api/v1/recipes"

# One recipe as the service layer returns it. FastAPI validates it against the
# response model, so a wrong or missing field name shows up as a 500 here.
SUMMARY = RecipeSummary.model_validate({
    "recipe_id": "1",
    "recipe_name": "Spaghetti Carbonara",
    "continent": "Europe",
    "region": "Southern Europe",
    "country": "Italy",
    "cuisine": "Italian",
    "dietary_style": ["Non Vegetarian"],
    "primary_image": None,
    "preparation_time_minutes": 10,
    "cooking_time_minutes": 20,
    "serving_quantity_min": 2.0,
    "serving_quantity_max": 2.0,
    "serving_unit": "servings",
    "calories_total": 500.0,
    "protein_g_total": 20.0,
    "fat_g_total": 15.0,
    "carbs_g_total": 60.0,
    "rating": {"total_ratings": 0, "average_rating": 0.0},
    "is_favourite": False,
})

# Detail = summary + the long fields. The lists are empty on purpose, so this
# test does not depend on the exact shape of ingredient and step objects.
DETAIL = RecipeDetail.model_validate({
    **SUMMARY.model_dump(),
    "ingredients": [],
    "instructions": [],
    "nutrition": [],
    "temporal_process": [],
    "utensils": [],
    "source": None,
    "recipedb_url": None,
    "other_images": [],
})


class RecipeServiceStub:
    """Stands in for RecipeService and records how it was called."""

    def __init__(self):
        self.last_filters = None
        self.last_skip = None
        self.last_limit = None
        self.last_region = None
        self.last_cuisine_args = None

    def get_filters_metadata(self, *args, **kwargs):
        return {
            "regions": {"Europe": {"Southern Europe": ["Italy"]}},
            "dietary_styles": ["Vegan", "Vegetarian"],
        }

    def get_continents(self, *args, **kwargs):
        return ["Africa", "Europe"]

    def get_regions(self, *args, **kwargs):
        return ["Southern Europe"]

    def get_countries(self, region=None, *args, **kwargs):
        self.last_region = region
        return ["Italy"] if region == "Southern Europe" else ["Italy", "India"]

    def get_cuisines(self, continent=None, region=None, *args, **kwargs):
        self.last_cuisine_args = (continent, region)
        return ["Italian"]

    def get_dietary_styles(self, *args, **kwargs):
        return ["Vegan", "Vegetarian"]

    def search_recipes(self, filters, skip=0, limit=10, *args, **kwargs):
        self.last_filters = filters
        self.last_skip = skip
        self.last_limit = limit
        return [SUMMARY], 1

    def get_recipe_by_id(self, recipe_id, *args, **kwargs):
        if str(recipe_id) == "999":
            return None
        return DETAIL


@pytest.fixture(autouse=True)
def _clean_overrides():
    app.dependency_overrides = {}
    yield
    app.dependency_overrides = {}


@pytest.fixture
def stub(monkeypatch):
    service = RecipeServiceStub()
    app.dependency_overrides[recipe_routes.get_recipe_service] = lambda: service
    # Skip the cache layer: just run the function it is asked to cache.
    monkeypatch.setattr(recipe_routes, "cached", lambda key, ttl, compute: compute())
    return service


@pytest.fixture
def client():
    return TestClient(app)


# --- operations endpoints ---------------------------------------------------

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_cache_reports_redis_state(client):
    response = client.get("/health/cache")
    assert response.status_code == 200
    assert "redis_reachable" in response.json()


# --- metadata endpoints -----------------------------------------------------

def test_filters_metadata_is_a_continent_region_country_tree(client, stub):
    response = client.get(f"{PREFIX}/filters_metadata")
    assert response.status_code == 200
    payload = response.json()
    assert payload["regions"]["Europe"]["Southern Europe"] == ["Italy"]
    assert payload["dietary_styles"] == ["Vegan", "Vegetarian"]


def test_continents(client, stub):
    response = client.get(f"{PREFIX}/continents")
    assert response.status_code == 200
    assert response.json() == ["Africa", "Europe"]


def test_regions(client, stub):
    response = client.get(f"{PREFIX}/regions")
    assert response.status_code == 200
    assert response.json() == ["Southern Europe"]


def test_countries_passes_the_region_filter_through(client, stub):
    response = client.get(f"{PREFIX}/countries", params={"region": "Southern Europe"})
    assert response.status_code == 200
    assert response.json() == ["Italy"]
    assert stub.last_region == "Southern Europe"


def test_cuisines_passes_continent_and_region_through(client, stub):
    response = client.get(f"{PREFIX}/cuisines", params={"continent": "Europe", "region": "Southern Europe"})
    assert response.status_code == 200
    assert response.json() == ["Italian"]
    assert stub.last_cuisine_args == ("Europe", "Southern Europe")


def test_dietary_styles(client, stub):
    response = client.get(f"{PREFIX}/dietary_styles")
    assert response.status_code == 200
    assert response.json() == ["Vegan", "Vegetarian"]


def test_search_returns_a_paginated_envelope(client, stub):
    response = client.get(f"{PREFIX}/search", params={"skip": 0, "limit": 10})
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["skip"] == 0
    assert payload["limit"] == 10
    assert payload["items"][0]["recipe_name"] == "Spaghetti Carbonara"


def test_search_items_expose_the_fields_the_frontend_reads(client, stub):
    item = client.get(f"{PREFIX}/search").json()["items"][0]
    for field in (
        "recipe_id", "recipe_name", "continent", "region", "country", "cuisine",
        "dietary_style", "calories_total", "protein_g_total", "fat_g_total",
        "carbs_g_total", "cooking_time_minutes", "preparation_time_minutes",
        "rating", "is_favourite",
    ):
        assert field in item, f"search results lost the field '{field}'"


def test_search_hands_filters_and_paging_to_the_service(client, stub):
    response = client.get(
        f"{PREFIX}/search",
        params={
            "country": "Italy",
            "continent": "Europe",
            "dietary_style": "Vegan",
            "min_calories": 400,
            "max_calories": 600,
            "skip": 20,
            "limit": 5,
        },
    )
    assert response.status_code == 200
    assert stub.last_filters.country == "Italy"
    assert stub.last_filters.continent == "Europe"
    assert stub.last_filters.dietary_style == "Vegan"
    assert stub.last_filters.min_calories == 400
    assert stub.last_filters.max_calories == 600
    assert stub.last_skip == 20
    assert stub.last_limit == 5


def test_search_rejects_a_sort_field_that_is_not_whitelisted(client, stub):
    """Sorting only accepts known fields, so a request can't choose arbitrary columns."""
    response = client.get(f"{PREFIX}/search", params={"sort_by": "hashed_password; DROP TABLE recipes"})
    assert response.status_code == 422


def test_search_rejects_a_non_numeric_range(client, stub):
    response = client.get(f"{PREFIX}/search", params={"min_calories": "lots"})
    assert response.status_code == 422


# --- recipe detail ----------------------------------------------------------

def test_get_recipe_by_id(client, stub):
    response = client.get(f"{PREFIX}/by_id/1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["recipe_name"] == "Spaghetti Carbonara"
    for field in ("ingredients", "instructions", "nutrition", "temporal_process", "utensils"):
        assert field in payload


def test_get_recipe_not_found(client, stub):
    response = client.get(f"{PREFIX}/by_id/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"
