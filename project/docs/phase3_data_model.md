# Phase 3: Data Model

## Core Tables

The system uses a relational model for core entities and can leverage timeseries extensions (like TimescaleDB) or separate timeseries databases for metrics.

### Entities
- `users`: User accounts and roles
- `organizations`: Tenant organizations
- `projects`: Grouping for workloads
- `cloud_accounts`: Credentials and configurations for cloud providers
- `regions`: Cloud provider regions
- `data_centers`: Specific data center information
- `cloud_providers`: Metadata about supported cloud providers (AWS, GCP, Azure, etc.)
- `instance_types`: Available instance types per provider/region
- `instance_prices`: Pricing history and current pricing for instance types
- `workloads`: Definition of tasks/services to run
- `workload_requirements`: Resource needs (CPU, memory, storage, network)
- `resource_allocations`: The actual instances allocated to a workload
- `energy_measurements`: Time-series energy consumption data
- `carbon_intensity`: Time-series carbon intensity data by region
- `optimization_runs`: Records of when the optimization engine ran and its parameters
- `optimization_results`: Outputs from the optimization engine
- `sla_policies`: Defined SLAs for projects/workloads
- `constraints`: Specific rules (e.g., must run in EU, must use renewable energy)
- `audit_logs`: Audit trail for actions
- `system_metrics`: General system health and performance

## Example Schema

### workloads
- `id` (UUID, Primary Key)
- `name` (String)
- `project_id` (UUID, Foreign Key to projects)
- `cpu_required` (Float, cores)
- `memory_required` (Float, GB)
- `storage_required` (Float, GB)
- `network_required` (Float, Gbps)
- `priority` (Integer)
- `deadline` (Timestamp)
- `sla_level` (String - Low, Medium, High, Critical)
- `created_at` (Timestamp)
- `updated_at` (Timestamp)
