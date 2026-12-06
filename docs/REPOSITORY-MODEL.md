# Repository Architecture and Development Workflow

## Overview

The UWC SCC26 team maintains a unified repository containing infrastructure configuration, Kubernetes desired state, application source code, technical documentation and research deliverables.

This approach provides a central source of truth for the project and allows implementation decisions, deployment configuration and experimental evidence to be tracked through Git.

## Repository structure

```text
collab-agent-scc26/
├── .github/
│   └── workflows/       # CI and container image builds
├── docs/                # Technical and operational documentation
├── gitops/
│   ├── applications/    # Argo CD application definitions
│   └── resources/       # Kubernetes workload configuration
├── infrastructure/
│   ├── terraform/      # OpenStack infrastructure provisioning
│   └── ansible/         # Host configuration and automation
├── liaison/             # Discord liaison implementation
├── platform/            # Student Project Platform
├── project/             # Project-specific requirements
├── paper/               # Technical research paper
├── poster/              # Research poster
├── week1/               # Infrastructure provisioning
├── week2/               # Kubernetes and GitOps
├── week3/               # Observability and security
├── week4/               # Agent Control Plane integration
├── week5/               # Discord liaison development
├── week6/               # Research and reproducibility
├── week7/               # Consolidation and release
├── CONTRIBUTING.md
└── README.md
```

## Separation of responsibilities

| Directory | Responsibility |
|---|---|
| `infrastructure/terraform/` | Infrastructure provisioning and network resources |
| `infrastructure/ansible/` | Operating system and host-level configuration |
| `gitops/` | Declarative Kubernetes application management |
| `platform/` | Student-facing platform source code |
| `liaison/` | Discord integration, authentication and request tracking |
| `docs/` | Architecture, deployment, validation and operational guidance |
| `paper/` and `poster/` | Academic and research deliverables |

This separation allows individual components to evolve without requiring unrelated infrastructure or application changes.

## GitOps integration

Argo CD reconciles Kubernetes application definitions maintained in this repository.

GitHub Actions provides container build workflows, while GitHub Container Registry (GHCR) distributes application images.

```mermaid
flowchart TD
    A[Developer] --> B[Feature Branch]
    B --> C[Pull Request]
    C --> D[Reviewed Git Revision]
    D --> E[GitHub Actions]
    D --> F[GitOps Configuration]
    E --> G[GHCR]
    F --> H[Argo CD]
    G --> I[Kubernetes Workloads]
    H --> I
```

Permanent Kubernetes configuration changes are maintained in Git rather than applied through undocumented manual edits.

## Application architecture

The team uses a student-sized platform rather than deploying the complete upstream Quantum Platform.

The implemented architecture incorporates:

- Student Project Platform frontend and backend.
- Agent Control Plane API.
- Persistent PostgreSQL task and run history.
- Hermes worker.
- Discord liaison service.
- Persistent SQLite request tracking.
- Ollama model-serving component.

The ACP and Hermes components are deployed using upstream container images, while project-specific Discord integration is maintained within this repository.

See [System Architecture](ARCHITECTURE.md) for implementation details.

## Branching strategy

The team follows a reviewed integration and release workflow.

```mermaid
flowchart LR
    A[Feature Branch] --> D[dev]
    B[Fix Branch] --> D
    C[Documentation Branch] --> D
    D -->|Reviewed Release PR| E[main]
```

| Branch | Purpose |
|---|---|
| `main` | Demonstrable and released project state |
| `dev` | Integration of reviewed development work |
| `feature/*` | New functionality |
| `fix/*` | Defect resolution |
| `documentation/*` | Documentation and repository improvements |

Normal development changes target `dev`. Release changes are promoted to `main` through a reviewed release pull request.

Direct pushes and force pushes to protected branches are prohibited under the programme workflow.

## Development procedure

Run from the team workstation:

```bash
git fetch origin
git switch dev
git pull --ff-only
git switch -c feature/example
```

After implementing and validating a change:

```bash
git status
git add <changed-files>
git diff --cached
git diff --cached --check
git commit -m "feat: describe the implementation"
git push -u origin feature/example
```

Create a pull request targeting `dev` and include:

- Description and motivation.
- Affected infrastructure or application layer.
- Validation evidence.
- Risk and rollback procedure.
- Required review and security checks.

## Implementation history

Selected pull requests demonstrate the development of the project:

| Pull request | Contribution |
|---|---|
| [#22](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/22) | Hermes model backend integration |
| [#23](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/23) | ACP diagnostic target |
| [#29](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/29) | API load balancer and ingress access |
| [#30](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/30) | Discord liaison implementation |
| [#31](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/31) | Discord liaison persistent storage configuration |
| [#33](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/33) | UUID-based idempotency improvements |
| [#34](https://github.com/chpc-tech-eval/collab-agent-scc26/pull/34) | ACP response rendering improvements |

The repository history provides an engineering record of implementation, integration and corrective work.

## Review and release requirements

The programme requires:

- Reviewed pull requests.
- Passing configured CI checks.
- Resolution of review conversations.
- Protection against unauthorised direct pushes.
- Inspection for accidentally committed credentials.
- Traceable source revisions and container images.

Final release preparation additionally requires accepted experimental evidence, documented limitations and reproducibility information.

See [Engineering Handover](HANDOVER.md) for the release checklist.

## Related documentation

- [System Architecture](ARCHITECTURE.md)
- [Deployment Guide](DEPLOYMENT.md)
- [System Validation](VALIDATION.md)
- [Secrets and Local Files](SECRETS-AND-LOCAL-FILES.md)
- [Experiment Provenance](EXPERIMENT-PROVENANCE.md)
- [Contribution Guidelines](../CONTRIBUTING.md)