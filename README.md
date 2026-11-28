# GreenCloud OS ☁️🌱

**Carbon-Aware Cloud Resource Management System**

A research-based cloud monitoring and optimization platform that implements energy-proportional computing, SPECpower-accurate power modelling, safe utilisation thresholds, and carbon-aware workload routing across AWS regions.

---

## 🏗️ Architecture

```
project/
├── frontend/          # Next.js 14 dashboard (TypeScript, Tailwind CSS)
└── project/
    └── backend/
        └── app/
            ├── core/          # server_classifier.py, capacity_calculator.py
            ├── aws/           # energy.py, workloads.py
            ├── crossregion/   # global_orchestrator.py
            └── main.py        # FastAPI application
```

## 🔬 Research Foundation

| Paper | Contribution |
|-------|-------------|
| Barroso & Hölzle (2007) — IEEE Computer | Energy-proportional computing; Eco-Sleep |
| Fan, Weber & Barroso (2007) — ACM ISCA | SPECpower u^0.75 non-linear power curve |
| Beloglazov & Buyya (2012) — FGCS | 80% safe utilisation thresholds; 4D pressure index |
| Radovanović et al. (2022) — IEEE Micro | Carbon-aware spatial workload routing |

## 🌍 Key Features

- **Live fleet monitoring** — real-time CPU, RAM, Disk, Network across 3 AWS regions
- **Carbon-aware routing** — 56% carbon reduction routing Mumbai → Frankfurt
- **Eco-Sleep** — automatic server hibernation saving 28.72% fleet power
- **4D capacity planning** — N_max workload slots with 80%/85% safe ceilings
- **Multi-objective optimizer** — GREEN_FIRST, BALANCED, COST_FIRST, LATENCY_FIRST strategies

## 🚀 Setup

### Backend (FastAPI + Python 3.11)
```bash
cd project/backend
python -m venv venv
venv\Scripts\activate      # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend (Next.js 14)
```bash
cd frontend
npm install
npm run dev      # http://localhost:3000
```

## 📊 Results

| Metric | Value |
|--------|-------|
| Carbon reduction (GREEN_FIRST) | **56.07%** |
| Fleet power saving (Eco-Sleep) | **28.72%** |
| SLA compliance | **100%** |
| Energy accuracy vs CloudWatch | **±3.2%** |

## 🛠️ Tech Stack

- **Backend**: Python, FastAPI, Boto3 (AWS SDK), psutil, SQLite
- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, Recharts
- **Cloud**: AWS EC2 (t3.micro, t4g.micro) — Mumbai, Tokyo, Frankfurt
- **Monitoring**: CloudWatch + psutil agent daemon

---

*Academic project — B.E. / B.Tech Cloud Computing | November 2026*
