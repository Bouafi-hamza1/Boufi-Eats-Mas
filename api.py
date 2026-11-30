"""Dashboard backend: uvicorn api:app --reload  ->  http://localhost:8000"""
from fastapi import FastAPI, Query
from fastapi.staticfiles import StaticFiles

from eats.simulation import simulate

app = FastAPI(title="Boufi Eats MAS")


@app.get("/api/simulate")
def run(customers: int = Query(12, ge=1, le=200), couriers: int = Query(3, ge=1, le=50),
        restaurants: int = Query(3, ge=1, le=20), ticks: int = Query(300, ge=10, le=2000),
        seed: int = Query(0, ge=0)):
    return simulate(customers, couriers, restaurants, ticks, seed=seed)


app.mount("/", StaticFiles(directory="static", html=True), name="static")
