"""Boufi Eats agents. Order allocation uses the Contract Net Protocol (cfp -> propose -> accept/reject)."""
from __future__ import annotations

from mas import Agent

CFP_WINDOW = 2          # ticks the dispatcher waits for proposals
MAX_LOAD = 3            # tasks a courier may hold at once


def dist(a, b) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class CustomerAgent(Agent):
    role = "customer"

    def __init__(self, name, pos, orders):
        super().__init__(name)
        self.pos, self.schedule = pos, sorted(orders)   # [(tick, restaurant_name)]
        self.placed, self.delivered = {}, {}

    def step(self, tick):
        while self.schedule and self.schedule[0][0] <= tick:
            _, rest = self.schedule.pop(0)
            oid = f"{self.name}-{len(self.placed) + 1}"
            self.placed[oid] = tick
            self.send("dispatcher", "request", order_id=oid, restaurant=rest, dropoff=self.pos)
        for m in self.drain():
            if m.performative == "inform" and m.content.get("event") == "delivered":
                self.delivered[m.content["order_id"]] = tick


class RestaurantAgent(Agent):
    role = "restaurant"

    def __init__(self, name, pos, prep_time):
        super().__init__(name)
        self.pos, self.prep_time = pos, prep_time
        self.cooking: list[tuple[int, str]] = []

    def step(self, tick):
        for m in self.drain():
            if m.performative == "request":
                self.cooking.append((tick + self.prep_time, m.content["order_id"]))
        for item in [c for c in self.cooking if c[0] <= tick]:
            self.cooking.remove(item)
            self.send("dispatcher", "inform", event="ready", order_id=item[1])


class CourierAgent(Agent):
    role = "courier"

    def __init__(self, name, pos):
        super().__init__(name)
        self.pos, self.tasks, self.moving_ticks = pos, [], 0   # tasks: dicts, FIFO

    def load(self) -> int:
        return len(self.tasks)

    def _target(self):
        if not self.tasks:
            return None
        t = self.tasks[0]
        return t["dropoff"] if t["picked"] else t["pickup"]

    def proposal_cost(self, pickup) -> int:
        tail = self.tasks[-1]["dropoff"] if self.tasks else self.pos
        return dist(tail, pickup) + 3 * self.load()

    def step(self, tick):
        for m in self.drain():
            c = m.content
            if m.performative == "cfp" and self.load() < MAX_LOAD:
                self.send(m.sender, "propose", order_id=c["order_id"], cost=self.proposal_cost(c["pickup"]))
            elif m.performative == "accept":
                self.tasks.append({"order_id": c["order_id"], "pickup": c["pickup"], "dropoff": c["dropoff"],
                                   "picked": False, "ready": False})
            elif m.performative == "inform" and c.get("event") == "ready":
                for t in self.tasks:
                    if t["order_id"] == c["order_id"]:
                        t["ready"] = True
        tgt = self._target()
        if tgt is None:
            return
        if self.pos != tgt:                       # move one cell (x first, then y)
            dx = (tgt[0] > self.pos[0]) - (tgt[0] < self.pos[0])
            dy = 0 if dx else (tgt[1] > self.pos[1]) - (tgt[1] < self.pos[1])
            self.pos = (self.pos[0] + dx, self.pos[1] + dy)
            self.moving_ticks += 1
            return
        t = self.tasks[0]
        if not t["picked"]:
            if t["ready"]:
                t["picked"] = True
        else:
            self.tasks.pop(0)
            self.send("dispatcher", "inform", event="delivered", order_id=t["order_id"])


class DispatcherAgent(Agent):
    role = "dispatcher"

    def __init__(self, restaurants: dict):
        super().__init__("dispatcher")
        self.restaurants = restaurants           # name -> pos
        self.orders: dict[str, dict] = {}

    def _open_cfp(self, o, tick):
        o.update(status="bidding", cfp_tick=tick, proposals=[])
        self.send("role:courier", "cfp", order_id=o["id"], pickup=o["pickup"], dropoff=o["dropoff"])

    def step(self, tick):
        for m in self.drain():
            c = m.content
            if m.performative == "request":
                o = {"id": c["order_id"], "customer": m.sender, "restaurant": c["restaurant"],
                     "pickup": self.restaurants[c["restaurant"]], "dropoff": c["dropoff"],
                     "courier": None, "ready": False}
                self.orders[o["id"]] = o
                self.send(c["restaurant"], "request", order_id=o["id"])
                self._open_cfp(o, tick)
            elif m.performative == "propose":
                self.orders[c["order_id"]]["proposals"].append((c["cost"], m.sender))
            elif m.performative == "inform" and c["event"] == "ready":
                o = self.orders[c["order_id"]]
                o["ready"] = True
                if o["courier"]:
                    self.send(o["courier"], "inform", event="ready", order_id=o["id"])
            elif m.performative == "inform" and c["event"] == "delivered":
                o = self.orders[c["order_id"]]
                o["status"] = "delivered"
                self.send(o["customer"], "inform", event="delivered", order_id=o["id"])
        for o in self.orders.values():
            if o.get("status") == "bidding" and tick >= o["cfp_tick"] + CFP_WINDOW:
                if not o["proposals"]:
                    self._open_cfp(o, tick)       # nobody available: retry
                    continue
                cost, winner = min(o["proposals"])          # ties broken by courier name
                o["courier"], o["status"] = winner, "assigned"
                for _, other in o["proposals"]:
                    self.send(other, "accept" if other == winner else "reject", order_id=o["id"],
                              pickup=o["pickup"], dropoff=o["dropoff"])
                if o["ready"]:
                    self.send(winner, "inform", event="ready", order_id=o["id"])
