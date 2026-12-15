import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eats.agents import CourierAgent  # noqa: E402
from eats.simulation import simulate  # noqa: E402
from mas import Agent, Environment  # noqa: E402


def test_message_delivery_is_next_tick_and_roles():
    env = Environment()

    class A(Agent):
        role = "x"
        seen = None

        def step(self, tick):
            for m in self.drain():
                self.seen = tick

    a, b = env.register(A("a")), env.register(A("b"))
    a.send("role:x", "inform", hello=1)       # sent at tick 0
    env.step()
    assert b.seen == 1 and a.seen is None     # delivered on tick 1, not to the sender
    with pytest.raises(ValueError):
        env.register(A("a"))


def test_courier_cost_prefers_nearest_and_penalises_load():
    near, far = CourierAgent("n", (1, 1)), CourierAgent("f", (15, 15))
    assert near.proposal_cost((2, 2)) < far.proposal_cost((2, 2))
    near.tasks = [{"dropoff": (1, 1)}] * 2
    assert near.proposal_cost((2, 2)) > CourierAgent("e", (1, 1)).proposal_cost((2, 2))


def test_simulation_delivers_orders_and_is_deterministic():
    r1, r2 = simulate(seed=3), simulate(seed=3)
    assert r1 == r2
    assert r1["orders_placed"] == 12 and r1["orders_delivered"] == 12
    assert r1["avg_delivery_ticks"] > 0


def test_more_couriers_not_slower_on_loaded_system():
    few = simulate(customers=30, couriers=1, ticks=600, seed=5)
    many = simulate(customers=30, couriers=6, ticks=600, seed=5)
    assert many["avg_delivery_ticks"] <= few["avg_delivery_ticks"]


def test_invalid_params():
    with pytest.raises(ValueError):
        simulate(couriers=0)


def test_api():
    from fastapi.testclient import TestClient
    from api import app
    c = TestClient(app)
    assert c.get("/api/simulate?customers=5&ticks=100").json()["orders_placed"] == 5
    assert c.get("/api/simulate?customers=0").status_code == 422
