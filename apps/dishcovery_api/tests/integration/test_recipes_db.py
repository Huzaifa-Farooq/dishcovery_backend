import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from dishcovery_core.models import Ingredient, Recipe


PREFIX = "/api/v1/recipes"

# A field that the search endpoint accepts for sorting (see SortField in app/schemas/recipe.py).
SORT_FIELD = "calories_total"


def make_recipe(recipe_id, name, *, continent="Europe", region="Southern Europe",
                country="Italy", cuisine="Italian", dietary_style=["Non Vegetarian"],
                calories=500.0, protein=20.0, fat=15.0, carbs=60.0):
    return Recipe(
        recipe_id=recipe_id,
        recipe_name=name,
        continent=continent,
        region=region,
        country=country,
        cuisine=cuisine,
        dietary_style=dietary_style,
        calories_total=calories,
        protein_g_total=protein,
        fat_g_total=fat,
        carbs_g_total=carbs,
        preparation_time_minutes=10,
        cooking_time_minutes=20,
    )


@pytest.fixture
def seeded(db_session):
    """insert sample data."""
    db_session.add_all([
        make_recipe(1, "Spaghetti Carbonara", calories=500),
        make_recipe(2, "Dal Tadka", continent="Asia", region="Indian Subcontinent",
                    country="India", cuisine="Indian", dietary_style=["Vegetarian"],
                    calories=300, protein=12, fat=8, carbs=40),
        make_recipe(3, "Vegan Ramen", continent="Asia", region="East Asia",
                    country="Japan", cuisine="Japanese", dietary_style=["Vegan"],
                    calories=700, protein=25, fat=20, carbs=90),
    ])
    r = db_session.query(Recipe).all()[-1]
    db_session.flush()


def names(response):
    return [item["recipe_name"] for item in response.json()["items"]]


# search endpoint

def test_search_without_filters_returns_everything(client, seeded):
    response = client.get(f"{PREFIX}/search")
    assert response.status_code == 200
    assert response.json()["total"] == 3


def test_search_by_country(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"country": "Italy"})
    assert response.json()["total"] == 1
    assert names(response) == ["Spaghetti Carbonara"]


def test_search_by_continent_and_region(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"continent": "Asia", "region": "East Asia"})
    assert names(response) == ["Vegan Ramen"]


def test_search_by_dietary_style(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"dietary_style": ["Vegetarian"]})
    assert names(response) == ["Dal Tadka"]


def test_search_by_calorie_range(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"min_calories": 400, "max_calories": 600})
    assert names(response) == ["Spaghetti Carbonara"]


def test_multiple_dietary_styles(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"dietary_style": "Vegetarian, Vegan"})
    assert names(response) == ["Dal Tadka", "Vegan Ramen"]


def test_search_by_part_of_the_name(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"recipe_name": "carbon"})
    assert names(response) == ["Spaghetti Carbonara"]


def test_search_with_no_match_returns_an_empty_page(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"country": "Atlantis"})
    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


def test_combined_filters_must_all_match(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"continent": "Asia", "min_calories": 600})
    assert names(response) == ["Vegan Ramen"]


def test_sorting_descending(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"sort_by": SORT_FIELD, "descending": "true"})
    assert names(response) == ["Vegan Ramen", "Spaghetti Carbonara", "Dal Tadka"]


def test_sorting_ascending(client, seeded):
    response = client.get(f"{PREFIX}/search", params={"sort_by": SORT_FIELD, "descending": "false"})
    assert names(response) == ["Dal Tadka", "Spaghetti Carbonara", "Vegan Ramen"]


def test_pages_do_not_overlap_and_cover_everything(client, seeded):
    """Pagination must be stable: no recipe is repeated or skipped between pages."""
    page_1 = client.get(f"{PREFIX}/search", params={"skip": 0, "limit": 2}).json()
    page_2 = client.get(f"{PREFIX}/search", params={"skip": 2, "limit": 2}).json()
    assert page_1["total"] == page_2["total"] == 3
    assert len(page_1["items"]) == 2
    assert len(page_2["items"]) == 1
    seen = [i["recipe_id"] for i in page_1["items"] + page_2["items"]]
    assert len(set(seen)) == 3


def test_anonymous_results_are_never_marked_as_favourites(client, seeded):
    items = client.get(f"{PREFIX}/search").json()["items"]
    assert all(item["is_favourite"] is False for item in items)


# recipe detail endpoint

def test_detail_includes_ingredients_in_order(client, db_session, seeded):
    db_session.add_all([
        Ingredient(recipe_id=1, ingredient_no=2, ingredient_name="egg"),
        Ingredient(recipe_id=1, ingredient_no=1, ingredient_name="spaghetti"),
    ])
    db_session.flush()

    response = client.get(f"{PREFIX}/by_id/1")
    assert response.status_code == 200
    payload = response.json()
    assert payload["recipe_name"] == "Spaghetti Carbonara"
    assert [i["ingredient_name"] for i in payload["ingredients"]] == ["spaghetti", "egg"]


def test_detail_for_a_missing_recipe_is_404(client, seeded):
    response = client.get(f"{PREFIX}/by_id/999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Recipe not found"


# metadata

def test_continents_come_from_the_data(client, seeded):
    assert set(client.get(f"{PREFIX}/continents").json()) == {"Europe", "Asia"}


def test_regions_come_from_the_data(client, seeded):
    assert set(client.get(f"{PREFIX}/regions").json()) == {
        "Southern Europe", "Indian Subcontinent", "East Asia",
    }


def test_countries_can_be_limited_to_a_region(client, seeded):
    response = client.get(f"{PREFIX}/countries", params={"region": "East Asia"})
    assert response.json() == ["Japan"]


def test_cuisines_can_be_limited_by_continent(client, seeded):
    response = client.get(f"{PREFIX}/cuisines", params={"continent": "Asia"})
    assert set(response.json()) == {"Indian", "Japanese"}


def test_filters_metadata_builds_the_hierarchy(client, seeded):
    payload = client.get(f"{PREFIX}/filters_metadata").json()
    assert payload["regions"]["Asia"]["East Asia"] == ["Japan"]
    assert payload["regions"]["Europe"]["Southern Europe"] == ["Italy"]


def test_dietary_styles_are_listed(client, seeded):
    styles = client.get(f"{PREFIX}/dietary_styles").json()
    assert {"Vegan", "Vegetarian", "Non Vegetarian"} <= set(styles)


# --- database rules (no HTTP involved) --------------------------------------

def test_deleting_a_recipe_deletes_its_ingredients(db_session):
    """ON DELETE CASCADE: the database cleans up, not the application."""
    db_session.add(make_recipe(10, "Temporary"))
    db_session.add(Ingredient(recipe_id=10, ingredient_no=1, ingredient_name="salt"))
    db_session.flush()

    db_session.delete(db_session.get(Recipe, 10))
    db_session.flush()

    remaining = db_session.scalar(
        select(func.count()).select_from(Ingredient).where(Ingredient.recipe_id == 10)
    )
    assert remaining == 0


def test_a_recipe_cannot_have_two_ingredients_with_the_same_number(db_session):
    """The unique constraint the ETL upsert relies on is really enforced."""
    db_session.add(make_recipe(11, "Duplicate test"))
    db_session.add(Ingredient(recipe_id=11, ingredient_no=1, ingredient_name="salt"))
    db_session.flush()

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(Ingredient(recipe_id=11, ingredient_no=1, ingredient_name="pepper"))
            db_session.flush()
