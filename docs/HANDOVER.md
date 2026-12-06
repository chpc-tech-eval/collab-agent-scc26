# Engineering Handover

[Project overview](../README.md) | [Architecture](ARCHITECTURE.md) | [Deployment](DEPLOYMENT.md) | [Validation](VALIDATION.md)

## 1. Project Purpose

Collab Agent investigates persistent, authenticated and auditable human–agent collaboration through Discord.

The system combines declarative OpenStack infrastructure, Kubernetes, GitOps, persistent application storage and a controlled interface to the Agent Control Plane.

## 2. Where to Start

| Objective | Documentation |
|---|---|
| Understand the project | [Main README](../README.md) |
| Understand component interactions | [Architecture](ARCHITECTURE.md) |
| Deploy or reconstruct the environment | [Deployment Guide](DEPLOYMENT.md) |
| Review observed deployment evidence | [Validation](VALIDATION.md) |
| Locate administrative commands | [Command Locations](COMMAND-LOCATIONS.md) |
| Manage credentials securely | [Secrets and Local Files](SECRETS-AND-LOCAL-FILES.md) |
| Understand upstream dependencies | [Upstream Reference Map](UPSTREAM-REFERENCE-MAP.md) |
| Contribute changes | [Contribution Guide](../CONTRIBUTING.md) |

## 3. Operational Ownership

| Component | Source of truth |
|---|---|
| OpenStack infrastructure | infrastructure/terraform/ |
| Host configuration | infrastructure/ansible/ |
| Kubernetes applications | gitops/ |
| Discord integration | liaison/ |
| Student Project Platform | platform/ |
| CI/CD pipelines | .github/workflows/ |
| Research deliverables | paper/ and poster/ |

Infrastructure changes should be managed through Terraform and Ansible. Permanent Kubernetes application changes should be managed through GitOps.

## 4. Routine Operational Checks

From the Kubernetes administration node:

```bash
kubectl get nodes
kubectl get pods -A
kubectl get applications -n argocd
kubectl get pvc -A
```

Investigate unhealthy or progressing applications before making changes.

Application health should also be validated through authorised functional requests rather than relying exclusively on Kubernetes readiness.

## 5. Troubleshooting Guide

| Symptom | Initial investigation |
|---|---|
| Private infrastructure inaccessible | WireGuard connectivity, routing and DNS |
| Kubernetes API unavailable | HAProxy and control-plane availability |
| Application not reconciled | Argo CD application status and Git revision |
| Pod unable to start | Kubernetes events, image availability and configuration |
| PVC pending | Cinder CSI, storage class and OpenStack quotas |
| Discord bot unresponsive | Liaison logs, connectivity and configuration |
| Diagnostic rejected | Account linking, scopes and ACP authentication |
| Diagnostic fails or times out | ACP API, Hermes worker and model backend |
| Missing application history | PostgreSQL, PVC availability and recovery configuration |
| Missing monitoring data | Prometheus targets and metrics endpoint availability |

Avoid exposing credentials, private identifiers or sensitive request contents when collecting troubleshooting evidence.

## 6. Known Limitations and Outstanding Work

The following items should be reviewed before the final assessment release:

- Single-control-plane Kubernetes architecture.
- Single-replica Discord liaison.
- Mutable Discord liaison image tag.
- In-memory rate-limit state.
- Ephemeral Ollama model storage.
- Explicit retention policy for persisted liaison request records.
- Final confirmation of accepted experimental runs.
- Confirmation of infrastructure rebuild evidence.

During the 6 December 2026 inspection, the ingress-smoke-test, student-platform and wazuh applications reported Progressing health despite being synchronised.

See [Validation](VALIDATION.md) for the complete observation record.

## 7. Release Preparation

Before merging the final development state into main:

- [ ] Review all outstanding issues and pull requests.
- [ ] Record the accepted Git commit SHA.
- [ ] Record effective container image digests.
- [ ] Confirm the active model backend.
- [ ] Record accepted experiment and diagnostic run identifiers.
- [ ] Confirm application-level acceptance tests.
- [ ] Confirm reproducibility evidence.
- [ ] Review repository documentation and links.
- [ ] Scan the repository and history for exposed credentials.
- [ ] Confirm technical paper and poster availability.
- [ ] Obtain the required release review.

## 8. Recovery and Cleanup

Follow the documented deployment and reproducibility procedures when reconstructing the environment.

Preserve required Terraform state, secret recovery material, application data and experimental evidence before any authorised teardown.

Resource destruction must not be performed without approval. Verify retained Cinder volumes and other cloud resources during final cleanup.

## 9. Research Deliverables

- [Technical paper source](../paper/main.tex)
- [Technical poster](../poster/poster.pdf)
- [Experiment provenance](EXPERIMENT-PROVENANCE.md)
- [Reproducibility methodology](../week6/README.md)

## 10. Release and Maintenance Policy

The dev branch is used for reviewed development changes. The main branch represents the reviewed release state.

New contributors should create dedicated feature, fix or documentation branches and submit changes through pull requests.

The repository should remain the authoritative record of implementation decisions, deployment configuration, validation evidence and known limitations.