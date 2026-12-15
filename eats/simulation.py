from __future__ import annotations

import statistics

from mas import Environment

from .agents import CourierAgent, CustomerAgent, DispatcherAgent, RestaurantAgent


def simulate(customers=12, couriers=3, restaurants=3, ticks=300, grid=20, seed=0) -> dict:
    if min(customers, couriers, restaurants, ticks, grid) < 1:
        raise ValueError("All parameters must be >= 1")
    env = Environment(seed)
    r = env.rng
    pos = lambda: (r.randrange(grid), r.randrange(grid))
    rest = {f"resto{i}": pos() for i in range(restaurants)}
    for n, p in rest.items():
        env.register(RestaurantAgent(n, p, prep_time=r.randint(3, 8)))
    env.register(DispatcherAgent(rest))
    cs = [env.register(CourierAgent(f"courier{i}", pos())) for i in range(couriers)]
    cust = [env.register(CustomerAgent(f"cust{i}", pos(), [(r.randint(1, ticks // 2), r.choice(list(rest)))]))
            for i in range(customers)]
    env.run(ticks)
    times = [c.delivered[o] - t for c in cust for o, t in c.placed.items() if o in c.delivered]
    placed = sum(len(c.placed) for c in cust)
    return {"orders_placed": placed, "orders_delivered": len(times),
            "avg_delivery_ticks": round(statistics.mean(times), 2) if times else None,
            "max_delivery_ticks": max(times) if times else None,
            "courier_utilisation": round(sum(c.moving_ticks for c in cs) / (couriers * ticks), 3),
            "messages_exchanged": len(env.history)}
