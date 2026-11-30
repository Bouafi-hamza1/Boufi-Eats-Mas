# Boufi Eats — Multi-Agent Delivery Platform

Simulation of a food-delivery platform as a multi-agent system: customers, restaurants, couriers and a dispatcher negotiate order allocation with the Contract Net Protocol. Includes a REST API and a dashboard.

## Problem statement
Assigning orders to couriers in real time is a distributed decision problem: couriers have different positions and loads, and restaurants prepare food at different speeds.

## Objectives
- Model each actor as an autonomous agent communicating by messages.
- Allocate orders with Contract Net (cfp -> propose -> accept/reject).
- Measure delivery time and courier utilisation.
- Expose the simulation through an API and dashboard.

## Technologies used
Python, FastAPI, vanilla JS/CSS dashboard, custom tick-based agent framework (`mas/`), pytest

## System architecture
```
Customer ──request──► Dispatcher ──request──► Restaurant ──inform(ready)──► Dispatcher
                         │ cfp (broadcast)                                     │
                         ▼                                                     ▼
                      Couriers ──propose(cost)──► Dispatcher ──accept/reject──► Couriers ──inform(delivered)──► Dispatcher ──► Customer
```
`mas/core.py`: deterministic environment, FIPA-style performatives, delivery at tick t+1.

## Implementation methodology
The environment is tick-based and seeded, so runs are reproducible. Couriers move on a Manhattan grid, wait for the order to be ready, and deliver. Cost of a proposal = distance from the courier's last drop-off to the pickup + 3 x current load.

## Algorithms explained
- **Contract Net Protocol** for task allocation.
- **Manhattan-distance routing** on a grid.
- Metrics: average / max delivery time, courier utilisation, message count.

## Installation guide
```bash
git clone https://github.com/Bouafi-hamza1/boufi-eats-mas.git
cd boufi-eats-mas
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## How to run
```bash
python run.py --customers 20 --couriers 4          # JSON metrics
uvicorn api:app --reload                           # dashboard on http://localhost:8000
```

Run the tests with `python -m pytest -q`.

## Results and evaluation
6 tests pass (message semantics, bidding cost, determinism, all orders delivered in the default scenario, more couriers not slower, API validation). Reference run `python run.py` (seed 0): 12/12 orders delivered, average 42.75 ticks.

## Future improvements
Real map data, dynamic pricing agents, courier learning (reinforcement learning), multi-order batching, persistence.
