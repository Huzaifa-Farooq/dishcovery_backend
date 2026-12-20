# Dishcovery Backend
FastAPI-based backend for **Dishcovery**, a recipe exploration platform. Provides a robust API with PostgreSQL, SQLAlchemy, and Pydantic models.

## Features

* **FastAPI** for high-performance REST APIs.
* **PostgreSQL** database with SQLAlchemy ORM.
* **Pydantic models** for validation & serialization.
* Modular **CRUD operations** for recipes, cuisines, and filters.
* Supports **country & region-based queries**.
* Nutrition & ingredient data exposed via API.
* Ready for **frontend (Next.js) integration**.
* Dockerized for easy deployment.

## Tech Stack

* Python
* FastAPI
* PostgreSQL
* SQLAlchemy
* Pydantic

## Project Structure
```
app/
 ├── main.py          # FastAPI entrypoint
 ├── models/          # SQLAlchemy models
 ├── schemas/         # Pydantic models
 ├── crud/            # Database operations
 ├── api/             # Route definitions
 ├── db/              # Database session
 └── core/            # Configurations
tests/                # Unit tests
```

## TODO

* Authentication & user profiles.
* Recipe ratings & comments.
* Advanced search (by nutrition/ingredients).
* Caching for faster queries.
