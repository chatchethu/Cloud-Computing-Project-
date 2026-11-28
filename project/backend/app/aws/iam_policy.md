# GreenCloud OS — Least-Privilege IAM Policy Architecture & Hardening Guide (Phase 11)

## Executive Security Summary

GreenCloud OS is engineered with a **zero-trust, read-mostly, non-mutating architecture**.
It operates across three designated AWS regions:
- `ap-south-2` (Hyderabad) — Instance `i-07cd48c11a85f8c78`
- `ap-south-1` (Mumbai) — Instance `i-01f1e67c6e1719f60`
- `eu-central-1` (Frankfurt) — Instance `i-05d29a9481e8a30c4`

### Non-Negotiable Security Invariants
1. **Zero Mutating Permissions**: GreenCloud OS **never** launches, terminates, resizes, stops, or modifies EC2 instances (`ec2:RunInstances`, `ec2:TerminateInstances`, `ec2:StopInstances` are completely absent).
2. **Zero Embedded Secrets or SSH Keys**: No AWS API keys (`AKIA...`), secret keys, or SSH private keys (`BEGIN RSA PRIVATE KEY`) are embedded anywhere in the frontend or backend repositories. Authentication strictly resolves through the ambient AWS Boto3 credential chain (Environment variables, AWS SSO / config profiles, or EC2 IAM Instance Profiles).
3. **Zero Inbound Open Ports for Workers**: Remote workers listen exclusively on `127.0.0.1:8000`. Workload routing operates over AWS Systems Manager (`ssm:SendCommand` with `AWS-RunShellScript`), eliminating the need for public open ingress ports or SSH access across VPC boundaries.
4. **Historical Workload Protection**: SQLite `greencloud.db` historical workload records are immutable and protected against truncation or drop operations.

---

## IAM Policy Statement Analysis (`iam_policy.json`)

### 1. `GreenCloudEC2ReadOnlyInventory`
- **Actions**:
  - `ec2:DescribeInstances`
  - `ec2:DescribeInstanceStatus`
  - `ec2:DescribeInstanceTypes`
  - `ec2:DescribeRegions`
- **Scope**: Multi-Region (`ap-south-2`, `ap-south-1`, `eu-central-1`).
- **Purpose**: Discovers live running instances, verifies current states (`running`), identifies instance architecture (`t3.micro`, 2 vCPUs, 1.0 GB RAM), and checks hypervisor reachability.
- **Why Safe**: Strictly read-only (`Describe*`). Cannot alter, restart, or terminate any EC2 resource.

### 2. `GreenCloudCloudWatchMetricsReadOnly`
- **Actions**:
  - `cloudwatch:GetMetricData`
  - `cloudwatch:GetMetricStatistics`
  - `cloudwatch:ListMetrics`
- **Scope**: Multi-Region (`ap-south-2`, `ap-south-1`, `eu-central-1`).
- **Purpose**: Retrieves live 5-minute telemetry for `CPUUtilization`, `NetworkIn`, `NetworkOut`, `StatusCheckFailed`, and `CPUCreditBalance`.
- **Why Safe**: Strictly read-only (`Get*`, `List*`). Cannot create, alter, or delete alarms or metric filters.

### 3. `GreenCloudCostExplorerReadOnly`
- **Actions**:
  - `ce:GetCostAndUsage`
  - `ce:GetDimensionValues`
  - `ce:GetCostForecast`
- **Scope**: Global AWS Cost Explorer endpoint (`us-east-1`).
- **Purpose**: Aggregates genuine unblended billing and service cost breakdowns, computes D1–D7 rolling trends, and calculates fleet burn rates.
- **Why Safe**: Strictly read-only (`Get*`). Cannot modify billing preferences, budgets, or purchase savings plans/reserved instances.

### 4. `GreenCloudSustainabilityCarbonReadOnly`
- **Actions**:
  - `sustainability:GetEstimatedCarbonEmissions`
- **Scope**: Global AWS Sustainability endpoint (`us-east-1`).
- **Purpose**: Retrieves official AWS ModelVersion v3.0.1 Scope 2 carbon emissions (MTCO2e) directly from AWS Sustainability API.
- **Why Safe**: Read-only carbon estimation query.

### 5. `GreenCloudSSMWorkloadExecutionZeroTrust`
- **Actions**:
  - `ssm:SendCommand`
  - `ssm:GetCommandInvocation`
  - `ssm:ListCommands`
  - `ssm:ListCommandInvocations`
- **Scope**: Constrained strictly to the 3 target instance ARNs and the official AWS document `arn:aws:ssm:*:*:document/AWS-RunShellScript`.
- **Purpose**: Delivers workload compute instructions to local loopback worker processes without requiring SSH keys or inbound internet-facing ports.
- **Why Safe**: Scoped to explicit EC2 instance ARNs. Cannot execute arbitrary documents or create new automation documents.
