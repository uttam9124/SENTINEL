
# SENTINEL
### Automated Production Incident Response Platform

![CI](https://github.com/uttam9124/SENTINEL/actions/workflows/ci.yml/badge.svg)
![Rollback CI](https://github.com/uttam9124/SENTINEL/actions/workflows/rollback-ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Docker](https://img.shields.io/badge/Docker-Enabled-2496ED)
![AWS](https://img.shields.io/badge/AWS-EC2-orange)
![Tests](https://img.shields.io/badge/Tests-23%20Passed-brightgreen)

## Project Overview

SENTINEL is an automated incident response and self-healing
platform that demonstrates modern DevOps and Site Reliability
Engineering (SRE) practices.

It integrates application monitoring, automated alerting,
incident recovery, deployment rollback, continuous integration,
infrastructure provisioning and cloud deployment.

The platform was successfully deployed and validated on AWS EC2
using Terraform, Ansible and Docker Compose.

## Problem Statement

Application failures can cause service downtime and require
manual intervention from operations teams.

SENTINEL demonstrates how monitoring and automated recovery
can detect and resolve simulated application incidents without
manual intervention.

## Key Features

- Real-time application health monitoring.
- Prometheus metrics collection.
- Automated Grafana dashboard provisioning.
- Critical incident detection using Alertmanager.
- Authenticated webhook-based recovery.
- Automated application health restoration.
- Duplicate incident detection.
- Recovery cooldown protection.
- Structured JSONL incident reports.
- Health-based deployment rollback.
- Automated GitHub Actions CI pipelines.
- AWS infrastructure provisioning using Terraform.
- Automated configuration and deployment using Ansible.
- Automated infrastructure cleanup.

## System Architecture

```mermaid
flowchart TD
    A[GitHub Repository] --> B[GitHub Actions CI]
    B --> C[Automated Tests and Docker Build]
    B --> R[Rollback Validation]

    T[Terraform] --> AWS
    A --> AN[Ansible]
    AN --> AWS

    subgraph AWS[AWS EC2 - Docker Compose]
        APP[Flask Application]
        PROM[Prometheus]
        GRAF[Grafana]
        ALERT[Alertmanager]
        REC[Recovery Engine]

        APP -->|Metrics| PROM
        PROM -->|Metrics| GRAF
        PROM -->|Critical Alert| ALERT
        ALERT -->|Authenticated Webhook| REC
        REC -->|Restore Application Health| APP
    end

    REC --> LOG[Incident Reports]
```

Detailed architecture:
[Architecture Documentation](docs/ARCHITECTURE.md)

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python, Bash |
| Application | Flask, Gunicorn |
| Containerization | Docker, Docker Compose |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Alerting | Alertmanager |
| Continuous Integration | GitHub Actions |
| Infrastructure as Code | Terraform |
| Configuration Management | Ansible |
| Cloud | AWS EC2, EBS, VPC, IAM |
| Testing | Pytest |
| Operating System | Ubuntu Linux |
| Version Control | Git, GitHub |

## Verified Project Results

| Metric | Result |
|---|---|
| Automated tests | 23/23 passed |
| Test success rate | 100% |
| Final test execution | 0.78 seconds |
| Local incident recovery | 56 seconds |
| AWS incident recovery | 58 seconds |
| Container restarts during recovery | 0 |
| Docker Compose services | 5 |
| Grafana dashboard panels | 10 |
| Terraform validation | Passed |
| Ansible syntax validation | Passed |
| Bash syntax validation | Passed |
| AWS infrastructure cleanup | Completed |

Recovery timings represent individual simulated incident tests,
not an average MTTR measurement.

## Incident Response Workflow

1. The application exposes health and metrics endpoints.
2. Prometheus collects metrics every 15 seconds.
3. A simulated application failure is triggered.
4. Application health changes from healthy to unhealthy.
5. Prometheus detects the critical condition.
6. Alertmanager sends an authenticated webhook.
7. The Recovery Engine validates the incident.
8. The engine restores application health.
9. Application health is verified.
10. Incident details are recorded automatically.

## Project Structure

    SENTINEL/
    ├── .github/workflows/
    ├── ansible/
    │   └── playbooks/
    ├── app/
    ├── docs/
    │   ├── ARCHITECTURE.md
    │   └── evidence/
    ├── monitoring/
    │   ├── alertmanager/
    │   ├── grafana/
    │   └── prometheus/
    ├── recovery/
    ├── rollback/
    ├── scripts/
    ├── terraform/
    ├── tests/
    ├── Dockerfile
    ├── compose.yaml
    ├── requirements-dev.txt
    └── README.md

## Local Installation

### Prerequisites

- Linux or WSL2 Ubuntu
- Python 3.12
- Docker
- Docker Compose
- Git

### Clone the Repository

```bash
git clone https://github.com/uttam9124/SENTINEL.git
cd SENTINEL
```

### Configure Local Credentials

Generate local credentials and the Alertmanager webhook token.

Run the following on a fresh clone:

```bash
python3 - <<'PY'
import os
import secrets
from pathlib import Path

os.umask(0o077)

password = secrets.token_hex(24)
token = secrets.token_hex(32)

with open(".env", "x") as file:
    file.write(f"GRAFANA_ADMIN_PASSWORD={password}\n")
    file.write(f"RECOVERY_WEBHOOK_TOKEN={token}\n")

path = Path("monitoring/alertmanager/webhook_token")

with path.open("x") as file:
    file.write(token)
PY

chmod 600 .env
sudo chgrp 65534 monitoring/alertmanager/webhook_token
chmod 640 monitoring/alertmanager/webhook_token
```

Never commit generated credentials or webhook tokens.

### Start SENTINEL

```bash
docker compose up -d --build
docker compose ps
```

### Service Endpoints

| Service | Local URL |
|---|---|
| Application | http://localhost:8000 |
| Application Health | http://localhost:8000/health |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3001 |
| Alertmanager | http://localhost:9093 |
| Recovery Engine | http://localhost:8080 |

Grafana username: `admin`

The Grafana password is stored in the local `.env` file.

## Automated Incident Demonstration

Check application health:

```bash
curl http://localhost:8000/health
```

Trigger a simulated application failure:

```bash
curl -X POST http://localhost:8000/simulate/failure
```

Monitor application health:

```bash
watch -n 2 curl -s http://localhost:8000/health
```

The application should return to a healthy state after
Prometheus detection and automated recovery.

View incident reports:

```bash
docker exec sentinel-recovery \
  cat /app/logs/incidents.jsonl
```

Stop the watch command using Ctrl+C.

## Automated Testing

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -v
```

Verified result:

    23 passed in 0.78s

## Continuous Integration

GitHub Actions validates:

- Python application and recovery tests.
- Python syntax.
- Docker Compose configuration.
- Prometheus alert rules.
- Alertmanager configuration.
- Application and recovery Docker image builds.
- Health-based deployment rollback.

## Automated Deployment Rollback

SENTINEL includes an isolated rollback demonstration using
stable and faulty application versions.

The deployment scripts validate application health and restore
the previous working version when a new release fails.

The rollback demonstration is isolated from the main
monitoring stack.

## AWS Cloud Deployment

Terraform provisions:

- AWS EC2 t3.medium instance.
- Encrypted 20 GB gp3 EBS root volume.
- Restricted SSH security group.
- EC2 SSH key pair.
- IMDSv2 configuration.

Ansible automates:

- Docker installation.
- Docker Compose installation.
- Application repository deployment.
- Runtime credential generation.
- Monitoring stack deployment.
- Application health verification.

Cloud monitoring services are accessed through SSH port
forwarding rather than publicly exposed monitoring ports.

AWS resources were terminated after successful validation
to avoid unnecessary infrastructure costs.

Cloud deployment is optional and may incur AWS charges.

## Cloud Incident Evidence

The AWS staging deployment successfully recovered from a
simulated application failure within 58 seconds without
manual recovery or container restarts.

Recorded incident evidence:

[Cloud Incident Report](docs/evidence/cloud-incidents.jsonl)

## Security and Reliability Practices

- Non-root application containers.
- Authenticated recovery webhooks.
- Restricted SSH access.
- Encrypted cloud storage.
- IMDSv2 enforcement.
- Local-only monitoring port bindings.
- Runtime secret generation.
- Health checks and recovery verification.
- Container resource limits.
- Log rotation.
- Infrastructure cleanup using Terraform.

## Project Limitations

- SENTINEL is a production-style staging demonstration.
- Recovery restores simulated application health.
- Host-level and container-crash recovery are not implemented.
- Recovery deduplication and cooldown state are in memory.
- The cloud deployment uses a single EC2 instance.
- GitHub Actions performs CI validation; cloud deployment
  is performed separately using Ansible.
- The AWS demonstration environment is no longer running.

## Stop Local Services

```bash
docker compose down
```

## Future Enhancements

- Kubernetes-based deployment.
- Persistent incident deduplication.
- Multi-instance high availability.
- Container-crash recovery.
- Automated cloud delivery pipeline.
- Slack and email notifications.
- Historical incident analytics.

## Author

**Uttam Kumar Behera**

DevOps and Cloud Engineering Portfolio Project

GitHub: https://github.com/uttam9124

---

Built to demonstrate practical DevOps, cloud infrastructure,
observability, automation and Site Reliability Engineering.
