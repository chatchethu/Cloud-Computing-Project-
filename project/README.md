# Green Cloud Optimizer

> **Resource Allocation in Cloud Data Centers: Balancing Cost Optimization and Sustainability to Reduce Carbon Footprint**

A production-ready intelligent cloud resource allocation platform that continuously answers:
1. **What resources should be allocated?**
2. **What will that allocation cost?**
3. **What carbon impact will it create?**

---

## Repository Structure

```
green-cloud/
├── backend/                    # FastAPI Python backend
│   ├── app/
│   │   ├── api/v1/             # REST API routers (workloads, servers, optimization, carbon)
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── services/           # Business logic services
│   │   ├── optimization/       # Multi-objective optimizer + 4 baselines
│   │   ├── energy/             # Linear power model (Barroso & Hölzle)
│   │   ├── carbon/             # Carbon intensity calculator + Electricity Maps client
│   │   ├── cost/               # Cloud pricing tables + cost calculator
│   │   ├── prediction/         # Demand forecaster for time-shift scheduling
│   │   └── database/           # SQLAlchemy session + base model
│   └── tests/                  # Pytest test suite
├── frontend/                   # Next.js + TypeScript + Tailwind CSS
│   └── src/
│       ├── types/              # TypeScript types matching backend schemas
│       └── services/           # Typed API client (fetch-based)
├── data/
│   ├── workloads/              # Sample workload definitions (JSON)
│   ├── servers/                # Sample server/infrastructure definitions (JSON)
│   ├── electricity/            # Electricity price data
│   └── carbon/                 # Historical carbon intensity data
├── experiments/                # Research evaluation scripts
├── docs/                       # Phase 1–16 documentation
├── monitoring/
│   └── prometheus.yml          # Prometheus scrape config
├── docker-compose.yml          # Full stack: Postgres, Redis, Backend, Frontend, Prometheus, Grafana
└── README.md
```

---

## Quick Start (Development)

### 1. Backend (without Docker)
```bash
cd backend
python -m venv venv && venv\Scripts\activate   # Windows
pip install -r requirements.txt
python -c "from app.database.session import engine; from app.database.base import Base; import app.models; Base.metadata.create_all(engine)"
uvicorn app.main:app --reload
```
API docs: http://localhost:8000/docs

### 2. Run Tests
```bash
cd backend
pytest tests/ -v
```

### 3. Full Stack (Docker Compose)
```bash
docker-compose up --build
```
| Service    | URL                       |
|------------|---------------------------|
| API        | http://localhost:8000/docs |
| Frontend   | http://localhost:3000     |
| Grafana    | http://localhost:3001     |
| Prometheus | http://localhost:9090     |

---

## Optimization Objective

$$\mathcal{F}(x) = w_c \cdot \hat{C}(x) + w_e \cdot \hat{E}(x) + w_{co2} \cdot \widehat{CO_2}(x) + w_s \cdot \hat{P}_{SLA}(x)$$

| Strategy       | w_cost | w_energy | w_carbon | w_sla |
|----------------|--------|----------|----------|-------|
| Balanced       | 0.25   | 0.25     | 0.25     | 0.25  |
| CostOptimized  | 0.70   | 0.10     | 0.10     | 0.10  |
| CarbonMinimized| 0.10   | 0.20     | 0.60     | 0.10  |
| SLACritical    | 0.10   | 0.10     | 0.10     | 0.70  |

---

## Phase Progress

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Problem Definition & Requirements | ✅ Complete |
| 2 | System Architecture | ✅ Complete |
| 3 | Data Model | 🔄 In Progress |
| 4–16 | See roadmap | ⏳ Upcoming |

---

## Research Questions

| RQ | Question |
|----|----------|
| RQ1 | Joint cost-energy-carbon optimization feasibility |
| RQ2 | Impact of time-varying carbon intensity on scheduling |
| RQ3 | Sustainability without SLA violation |
| RQ4 | Cost–energy–carbon trade-off structure |
| RQ5 | Multi-objective vs. 4 baselines comparison |
