# Experiment and Run Provenance

## Overview

The UWC SCC26 project investigates whether Discord can provide a useful conversational interface to platform agents while preserving authentication, authorisation, persistent history and auditability.

Our approach follows the provenance principles established by the upstream quantum-workflows project.

> Provenance is part of the result.

## Evidence collection

The project uses multiple sources of engineering evidence:

| Evidence source | Purpose |
|---|---|
| Git commit history | Identify source code and configuration revisions |
| GitHub pull requests | Record implementation decisions and reviews |
| GHCR image digests | Identify deployed container versions |
| ACP PostgreSQL database | Persistent task and run history |
| Discord liaison SQLite database | Request correlation, idempotency and response tracking |
| Prometheus and Grafana | Operational metrics and service monitoring |
| Kubernetes diagnostics | Workload readiness and persistent storage validation |
| Technical paper and poster | Research findings and conclusions |

## Request traceability

The Discord liaison implementation uses deterministic identifiers derived from Discord event information to support request correlation and duplicate handling.

Requests are submitted to the Agent Control Plane through an authenticated interface. Task and run history is maintained by the ACP, while the liaison maintains its own persistent request-tracking state.

This design supports investigation of individual requests without relying exclusively on transient container logs.

## Experimental manifest

Accepted experimental runs should include a machine-readable manifest using the following structure:

```yaml
schema_version: '1.0'
run_id: <unique-run-id>
project: uwc-collab-agent-scc26
experiment: <experiment-name>
status: completed
started_at: <UTC-timestamp>
finished_at: <UTC-timestamp>

source:
  repository: chpc-tech-eval/collab-agent-scc26
  commit: <full-git-sha>
  dirty: false

software:
  images:
    - name: discord-liaison
      ref: <immutable-image-digest>
    - name: agent-control-plane
      ref: <immutable-image-digest>
    - name: hermes
      ref: <immutable-image-digest>

execution:
  location: sebowa-kubernetes
  namespace: <namespace>
  requested_resources: {}

parameters: {}
metrics: {}

artifacts:
  - path: <result-reference>
    sha256: <artifact-digest>

notes: <limitations-and-conditions>
```

This is the required recording format, not a completed experimental result.

## Deployment evidence

The December deployment inspection recorded:

- Three Ready Kubernetes nodes.
- Fourteen synchronised Argo CD applications.
- Eight Bound persistent volume claims.
- Running ACP, Hermes, PostgreSQL, Discord liaison and Ollama workloads.
- Observed container image digests.

The detailed results are available in [VALIDATION.md](VALIDATION.md).

These observations establish infrastructure and workload readiness but do not independently demonstrate successful end-to-end experimental execution.

## Observability and durable results

Prometheus and Grafana provide operational visibility into service behaviour.

Individual request identifiers belong in persistent records, logs and experimental manifests rather than unbounded Prometheus metric labels.

Failed experiments should be retained alongside successful experiments, including sanitised error information, timestamps, configuration and available artifacts.

## Confidentiality

Experimental records must exclude:

- API keys and authentication tokens.
- Discord bot credentials.
- SSH and WireGuard private keys.
- OpenStack credentials and kubeconfigs.
- Database passwords.
- Confidential user or research data.

Only explicitly permitted metadata should be included.

## Reproducibility limitations

The deployment snapshot is not a final release manifest. Accepted experimental run identifiers, final release image references and independent rebuild evidence must be confirmed before claiming full experimental reproducibility.

## Related documentation

- [System Validation](VALIDATION.md)
- [System Architecture](ARCHITECTURE.md)
- [Engineering Handover](HANDOVER.md)
- [Technical Paper](../paper/main.tex)
- [Research Poster](../poster/poster.pdf)