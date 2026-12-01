
# SENTINEL – System Architecture

## Overview

SENTINEL is an automated incident response and self-healing
platform designed to demonstrate modern DevOps and Site
Reliability Engineering practices in a staging environment.

## Architecture Diagram

```mermaid
flowchart TD
    A[GitHub Repository] --> B[GitHub Actions CI]
    C[Terraform] --> D
    A --> E[Ansible Deployment]
    E --> D

    subgraph D[AWS EC2 - Docker Compose]
        F[Flask Application]
        G[Prometheus]
        H[Grafana]
        I[Alertmanager]
        J[Python Recovery Engine]

        F -->|Metrics| G
        G -->|Metrics| H
        G -->|Critical Alerts| I
        I -->|Authenticated Webhook| J
        J -->|Automated Recovery| F
    end

    J --> K[JSONL Incident Reports]
    B --> L[Deployment Rollback Validation]
```

## Technology Stack

| Component | Technology |
|---|---|
| Application | Python, Flask, Gunicorn |
| Containerization | Docker, Docker Compose |
| Monitoring | Prometheus |
| Visualization | Grafana |
| Alerting | Alertmanager |
| Recovery | Python Recovery Engine |
| CI | GitHub Actions |
| Infrastructure as Code | Terraform |
| Configuration Management | Ansible |
| Cloud Infrastructure | AWS EC2 |
| Automated Testing | Pytest |
| Deployment Automation | Bash |

## Incident Response Workflow

1. The application exposes health and Prometheus metrics.
2. Prometheus collects metrics every 15 seconds.
3. A simulated failure changes application health to unhealthy.
4. Prometheus evaluates the critical alert rule.
5. Alertmanager sends an authenticated webhook.
6. The Recovery Engine validates the incident.
7. The engine executes the application recovery action.
8. Application health is verified.
9. Incident details are recorded in JSONL format.
10. Prometheus and Alertmanager resolve the alert.

## Recovery Safeguards

- Authenticated recovery webhooks.
- Alert and severity validation.
- Duplicate incident detection.
- Recovery cooldown protection.
- Post-recovery health verification.
- Structured incident reporting.
- No Docker socket access required.

## Infrastructure Design

Terraform provisions an AWS EC2 instance, security group
and SSH key pair.

Ansible installs Docker and deploys the application stack.

Monitoring endpoints are bound to loopback interfaces
and accessed remotely through SSH port forwarding.

The EC2 root volume is encrypted and IMDSv2 is required.

## Validation Results

| Validation | Result |
|---|---|
| Automated tests | 23 passed |
| Local simulated incident recovery | 56 seconds |
| AWS simulated incident recovery | 58 seconds |
| Container restarts during recovery | 0 |
| Terraform validation | Passed |
| Ansible syntax validation | Passed |
| Docker Compose validation | Passed |
| Bash syntax validation | Passed |
| AWS resource cleanup | Completed |

## Limitations

- The platform demonstrates simulated application failures.
- Recovery uses an application recovery endpoint.
- Host-level and container-crash recovery are not implemented.
- Recovery deduplication and cooldown state are in memory.
- The deployment uses a single EC2 instance.
- Recovery timings are individual test observations,
  not statistically measured MTTR.
- Cloud infrastructure was destroyed after validation.

## Conclusion

SENTINEL demonstrates infrastructure automation,
observability, incident detection, automated recovery,
deployment rollback and continuous integration through
a reproducible DevOps portfolio project.
