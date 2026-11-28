# Phase 2: System Architecture

## Overview
A production-oriented intelligent cloud resource allocation platform that continuously balances SLA/performance, cloud cost, energy consumption, and carbon emissions.

## Architecture Diagram
```mermaid
flowchart TD
    UI[User / Admin UI<br/>React / Next.js] -->|REST / WebSocket| API[API Gateway<br/>Auth / RBAC / RateLimit]
    
    API --> Monitor[Monitoring Service]
    API --> Alloc[Allocation Engine]
    API --> Carbon[Carbon Intelligence]
    
    Monitor --> Opt[Optimization Engine<br/>Cost, Energy, Carbon, SLA, Capacity]
    Alloc --> Opt
    Carbon --> Opt
    
    Opt --> CloudAZ[Cloud/Azure Adapter]
    Opt --> CloudAWS[AWS/GCP Adapters]
    Opt --> CloudPriv[Private Cloud Adapter]
    
    CloudAZ --> DB[(PostgreSQL + Timeseries<br/>Redis + Object Storage)]
    CloudAWS --> DB
    CloudPriv --> DB
```

## Recommended Stack
- **Frontend**: React, TypeScript, Tailwind CSS, Recharts/ECharts, Next.js
- **Backend**: Python FastAPI, PostgreSQL, Redis, Celery/RQ (for background jobs)
- **Optimization**: Python, NumPy, Pandas, SciPy, OR-Tools, Pyomo
- **Machine Learning**: Scikit-learn, XGBoost (PyTorch later if required)
- **Infrastructure**: Docker, Kubernetes, Prometheus, Grafana
