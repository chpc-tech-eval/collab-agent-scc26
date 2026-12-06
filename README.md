# Collab Agent — Discord Operations Gateway

**University of the Western Cape | CHPC Student Cluster Competition 2026**

A cloud-native platform for persistent, authenticated and auditable human–agent collaboration through Discord.

![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![OpenStack](https://img.shields.io/badge/OpenStack-ED1944?logo=openstack&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo_CD-EF7B4D?logo=argo&logoColor=white)
![Discord](https://img.shields.io/badge/Discord-5865F2?logo=discord&logoColor=white)

[Overview](#project-overview) · [Architecture](#system-architecture) · [Deployment](#deployment-and-reproducibility) · [Repository](#repository-structure) · [Research](#research-deliverables)

---

## Project Overview

Collab Agent investigates how conversational interfaces can provide controlled access to agentic research infrastructure without compromising identity, authorisation, persistence or auditability.

The project integrates Discord with an Agent Control Plane (ACP), allowing conversational requests to enter a managed agent workflow rather than providing direct access to infrastructure.

### Engineering objectives

- Authenticated human–agent interaction through Discord.
- Explicit identity mapping and controlled access to agent capabilities.
- Persistent task and execution history.
- Duplicate request suppression and reliable response handling.
- Declarative infrastructure provisioning and application deployment.
- Observable, reproducible and auditable operations.

## System Architecture

For the detailed component design, request lifecycle,
authentication model and storage configuration, see
[System Architecture](docs/ARCHITECTURE.md).

The platform combines OpenStack infrastructure, Kubernetes orchestration, GitOps deployment and application-level agent integration.

```mermaid
flowchart TD
    U[Discord User] --> D[Discord Liaison]
    B[Browser User] --> P[Student Project Platform]

    subgraph K8S[Kubernetes Platform]
        D --> A[Agent Control Plane]
        P --> A
        A --> DB[(PostgreSQL)]
        DB --> C[Cinder Persistent Storage]
        A --> H[Hermes Runtime]
        M[Prometheus and Grafana]
        G[Argo CD]
        T[Traefik Ingress]
    end

    H --> I[Configured Model Backend]
    R[GitHub Repository] --> G
    G --> K8S
    T --> P
    O[OpenStack Infrastructure] --> K8S
```

*Logical architecture. Deployment configuration and model backend selection are defined in the GitOps manifests.*

### Infrastructure

The project builds upon a five-node OpenStack proof-of-concept environment.

| Node | vCPU | RAM | Storage | Responsibility |
|---|---:|---:|---:|---|
| `edge-01` | 4 | 10 GiB | 50 GiB | Private access, DNS and network security |
| `api-lb-01` | 2 | 4 GiB | 25 GiB | HAProxy and Kubernetes API endpoint |
| `k8s-cp-01` | 4 | 8 GiB | 30 GiB | Kubernetes control plane |
| `k8s-worker-01` | 8 | 16 GiB | 40 GiB | Application workloads |
| `k8s-worker-02` | 8 | 16 GiB | 40 GiB | Application workloads |
| **Baseline total** | **26** | **54 GiB** | **185 GiB** | |

Separate inference resources are excluded from these baseline totals.

### Technology Stack

| Layer | Technologies |
|---|---|
| Cloud infrastructure | OpenStack, Terraform |
| Configuration management | Ansible |
| Private networking | WireGuard, Pi-hole, HAProxy |
| Container orchestration | Kubernetes, Cilium |
| Persistent storage | OpenStack Cinder, PostgreSQL |
| Continuous delivery | GitHub Actions, GHCR, Argo CD |
| Ingress and certificates | Traefik, cert-manager |
| Secrets management | Sealed Secrets |
| Observability | Prometheus, Grafana |
| Security monitoring | Wazuh, Suricata |
| Agent integration | Agent Control Plane, Hermes |
| Conversational interface | Discord, Python |

## Deployment and Reproducibility

For prerequisites, deployment stages, validation and recovery
procedures, see the [Deployment Guide](docs/DEPLOYMENT.md).

Infrastructure and application deployment are maintained within this repository.

```mermaid
flowchart LR
    A[Terraform] --> B[OpenStack]
    B --> C[Ansible]
    C --> D[Kubernetes]
    D --> E[Argo CD]
    E --> F[Platform Services]
    F --> G[ACP and Hermes]
    G --> H[Discord Liaison]
```

### Deployment sequence

1. Provision OpenStack infrastructure using Terraform.
2. Configure hosts, private networking and HAProxy using Ansible.
3. Bootstrap Kubernetes, Cilium and persistent storage.
4. Configure Argo CD and Sealed Secrets.
5. Reconcile platform, monitoring and security services.
6. Deploy the Agent Control Plane and Hermes runtime.
7. Deploy and validate the Discord liaison.

### Deployment documentation

| Resource | Description |
|---|---|
| [Infrastructure](infrastructure/README.md) | Infrastructure ownership and deployment |
| [Terraform](infrastructure/terraform/environment/README.md) | Cloud provisioning |
| [GitOps](gitops/README.md) | Application deployment and reconciliation |
| [Command locations](docs/COMMAND-LOCATIONS.md) | Correct administrative execution environments |
| [Secrets management](docs/SECRETS-AND-LOCAL-FILES.md) | Protected configuration and credentials |
| [Reproducibility](week6/README.md) | Rebuild procedure and acceptance criteria |

Kubernetes administration is performed from `k8s-cp-01`. Permanent application changes are managed through Git and reconciled by Argo CD.

## Repository Structure

```text
.
├── .github/          # CI/CD workflows and PR templates
├── docs/             # Engineering documentation
├── infrastructure/
│   ├── terraform/   # OpenStack provisioning
│   └── ansible/     # Host configuration and bootstrap
├── gitops/
│   ├── bootstrap/   # Argo CD root application
│   ├── applications/# Application definitions
│   └── resources/   # Kubernetes desired state
├── liaison/          # Discord adapter and tests
├── platform/         # Student Project Platform
├── project/          # Project-specific workspace
├── paper/            # Technical research paper
├── poster/           # Technical poster
└── week1/ ... week7/ # Engineering and validation guides
```

## Engineering Milestones

| Phase | Engineering focus | Documentation |
|---|---|---|
| Week 1 | OpenStack, Terraform, Ansible and private networking | [Guide](week1/README.md) |
| Week 2 | Kubernetes, GitOps, persistent storage and ingress | [Guide](week2/README.md) |
| Week 3 | Observability, security and Student Project Platform | [Guide](week3/README.md) |
| Week 4 | Agent Control Plane and Hermes integration | [Guide](week4/README.md) |
| Week 5 | Discord liaison and persistent collaboration | [Guide](week5/README.md) |
| Week 6 | Reproducibility, technical paper and poster | [Guide](week6/README.md) |
| Week 7 | Consolidation, handover and release | [Guide](week7/README.md) |

### Selected development contributions

| Contribution | Pull request |
|---|---|
| Kubernetes and GitOps infrastructure | [#13](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/13) |
| Hermes model backend integration | [#22](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/22) |
| ACP diagnostic target | [#23](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/23) |
| API load balancer ingress access | [#29](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/29) |
| Discord liaison implementation | [#30](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/30) |
| Liaison persistent storage fix | [#31](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/31) |
| Liaison idempotency fix | [#33](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/33) |
| ACP response rendering | [#34](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/34) |

These contributions document implementation history. End-to-end acceptance requires separate runtime validation.

## Security and Reliability

The platform is designed around controlled access and explicit trust boundaries.

- Private infrastructure administration through WireGuard.
- Explicit account linking rather than trust in Discord display names.
- Protected application credentials and Kubernetes Sealed Secrets.
- Persistent application state independent of individual application pods.
- Network and application monitoring.
- Reviewed changes through protected Git branches.
- Declarative application recovery through GitOps.

Discord is a conversational interface, not a remote shell or an independent source of platform authority.

## Validation and Experimental Evidence

See [System Validation and Deployment Evidence](docs/VALIDATION.md)
for observed cluster health, persistent storage and container image provenance.

The project's acceptance criteria include:

- Successful infrastructure provisioning.
- Kubernetes node and network health.
- Persistent storage provisioning and recovery.
- GitOps reconciliation.
- Application authentication and authorisation.
- Discord-to-ACP request execution.
- Duplicate request suppression.
- Task history persistence following runtime replacement.
- End-to-end latency and error measurements.
- Reproducibility from documented deployment sources.

See the [experiment provenance contract](docs/EXPERIMENT-PROVENANCE.md) and [reproducibility guide](week6/README.md) for evidence requirements.

## Scope and Limitations

This project is a student-scale proof of concept rather than a production research platform.

The baseline uses a single Kubernetes control plane and does not provide control-plane high availability. GPU and model resources may be administered separately from the OpenStack environment.

Telegram integration and broader mutation capabilities are stretch objectives rather than baseline requirements.

## Research Deliverables

**A Persistent and Auditable Discord Gateway for Agentic Research Operations**

- [Technical paper](paper/)
- [Technical poster (PDF)](poster/poster.pdf)
- [Reproducibility methodology](week6/README.md)
- [Experiment provenance](docs/EXPERIMENT-PROVENANCE.md)

## Engineering Handover

The [Engineering Handover Guide](docs/HANDOVER.md)
provides operational references, troubleshooting guidance,
known limitations and the final release checklist.

## Contributing

Development follows a protected branch workflow:

```mermaid
flowchart LR
    A[Feature / Fix / Docs] -->|Reviewed PR| B[dev]
    B -->|Reviewed Release PR| C[main]
```

All changes should include relevant validation evidence and respect the repository's security and deployment boundaries.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full contribution policy.

## Acknowledgements

Developed as part of the CHPC Student Cluster Competition 2026 by the University of the Western Cape team.

The project builds upon the programme's reference infrastructure, Agent Control Plane and reproducible engineering methodologies. See the [upstream reference map](docs/UPSTREAM-REFERENCE-MAP.md) for further information.

---

**University of the Western Cape · CHPC SCC 2026 · Collab Agent**