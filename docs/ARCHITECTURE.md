# System Architecture

[Back to project overview](../README.md)

## 1. Architectural Overview

Collab Agent integrates Discord with a controlled agent execution environment deployed on Kubernetes. The architecture separates infrastructure provisioning, application orchestration, identity verification, persistent state and model execution.

```mermaid
flowchart TD
    User[Discord User]
    Browser[Browser User]

    subgraph Cloud[OpenStack Environment]
        Edge[Edge Gateway - WireGuard and DNS]
        LB[HAProxy API Load Balancer]

        subgraph K8S[Kubernetes Cluster]
            Liaison[Discord Liaison]
            Identity[Account Link Configuration]
            SQLite[(SQLite Request State)]
            Platform[Student Project Platform]
            ACP[Agent Control Plane API]
            DB[(PostgreSQL)]
            Hermes[Hermes Worker]
            Model[Configured Model Backend]
            Cinder[Cinder Persistent Storage]
            Prom[Prometheus]
            Grafana[Grafana]
            Argo[Argo CD]

            Liaison --> Identity
            Liaison --> SQLite
            Liaison -->|Signed JWT| ACP
            Platform --> ACP
            ACP --> DB
            Hermes --> DB
            Hermes --> Model
            SQLite --> Cinder
            DB --> Cinder
            Hermes --> Cinder
            Prom -.->|Scrape metrics| Liaison
            Grafana --> Prom
        end

        Edge --> LB
        LB --> K8S
    end

    User <-->|Commands and responses| Liaison
    Browser --> Platform
    Git[GitHub Repository] --> Argo
    Argo -.->|Reconciliation| K8S
```

The diagram represents logical component relationships rather than individual physical network routes.

## 2. Infrastructure Layer

The baseline infrastructure consists of five OpenStack virtual machines.

| Component | Responsibility |
|---|---|
| edge-01 | Private administrative access, DNS and network security |
| api-lb-01 | Stable Kubernetes API endpoint through HAProxy |
| k8s-cp-01 | Kubernetes control plane and administration |
| k8s-worker-01 | Application workloads |
| k8s-worker-02 | Application workloads |

Terraform manages OpenStack resources. Ansible configures operating systems, networking and Kubernetes prerequisites. Argo CD manages the declared application state after cluster bootstrap.

This separation establishes clear ownership boundaries and supports reproducible deployment.

## 3. Discord Liaison

The liaison is implemented in Python using discord.py, HTTPX, PyJWT, SQLite and the Prometheus Python client.

Source: [liaison/bot.py](../liaison/bot.py)

Deployment: [discord-liaison.yaml](../gitops/resources/agent-control-plane/discord-liaison.yaml)

### Supported operations

The adapter supports `/diag`, `!diag` and `!readiness`, together with supported mention-based commands.

These commands map to a single allowlisted diagnostic:

`quantum-platform-pod-readiness`

The liaison does not expose arbitrary shell execution or unrestricted agent commands.

## 4. Request Lifecycle

```mermaid
sequenceDiagram
    actor User as Discord User
    participant Bot as Discord Liaison
    participant State as SQLite State
    participant ACP as Agent Control Plane
    participant DB as PostgreSQL
    participant H as Hermes
    participant M as Model Backend

    User->>Bot: Diagnostic command
    Bot->>Bot: Validate event and rate limit
    Bot->>Bot: Resolve linked platform identity

    alt Unauthorised identity
        Bot-->>User: Access denied
    else Authorised identity
        Bot->>State: Reserve event and idempotency key

        alt Duplicate event
            State-->>Bot: Existing request
            Bot-->>User: Existing response or task reference
        else New event
            Bot->>ACP: POST task with signed JWT
            ACP->>DB: Persist task
            ACP-->>Bot: Task identifier
            Bot->>State: Store task identifier
            H->>DB: Access queued task
            H->>M: Request model execution
            M-->>H: Model response
            H->>DB: Persist result
            loop Until terminal status or timeout
                Bot->>ACP: Query task status
                ACP-->>Bot: Status and result
            end
            Bot->>State: Persist response
            Bot-->>User: Task ID, run ID, status and analysis
        end
    end
```

## 5. Identity and Authorisation

Discord identities are mapped to platform principals using an explicit account-link configuration.

The adapter validates the linked identity and diagnostic scope before submitting a task.

Authenticated ACP requests use short-lived JWTs signed with EdDSA.

| JWT property | Configuration |
|---|---|
| Issuer | quantum-platform |
| Audience | agent-control-plane |
| Lifetime | 75 seconds |
| Subject | Linked platform principal |
| Scope | Configured principal scopes |
| Token identifier | Unique UUID |

Signing material is mounted from a Kubernetes Secret and is not embedded in the application source.

The current implementation defaults to the `admin:diagnostics` scope when a linked principal has no explicit scope configuration. Explicit scope configuration and review are therefore important operational requirements.

## 6. Idempotency and Persistent State

The liaison generates a deterministic UUIDv5 from the Discord guild, channel and event identifiers.

SQLite enforces uniqueness for event identifiers and idempotency keys. The same idempotency key is forwarded to ACP when submitting a task.

The local request record contains:

- External event and user identifiers.
- Platform principal.
- Idempotency key.
- ACP task and run identifiers.
- Request status.
- Response text.
- Last update timestamp.

SQLite operates in write-ahead logging mode.

### Storage configuration

| Component | Storage | Purpose |
|---|---|---|
| Discord liaison | 1 GiB Cinder PVC | Persistent request and response records |
| Hermes | 10 GiB Cinder PVC | Persistent runtime profile |
| ACP | PostgreSQL-backed state | Canonical task and execution history |
| Ollama | emptyDir | Temporary model storage |

The liaison and Hermes profile volumes use the `cinder-agent-retain` storage class.

Hermes explicitly retains its profile PVC when the StatefulSet is deleted or scaled.

Persistent storage configuration supports recovery following pod replacement. Runtime restart tests are still required to establish actual recovery behaviour.

## 7. Reliability Controls

| Mechanism | Default configuration |
|---|---|
| Rate limiting | 5 requests per user per 60 seconds |
| ACP HTTP timeout | 15 seconds per request |
| Transient retries | 2 retries after the initial attempt |
| Retry backoff | Exponential, starting at 0.25 seconds |
| Task polling interval | 2 seconds |
| Task polling deadline | 210 seconds |
| Liaison replicas | 1 |
| Liaison deployment strategy | Recreate |

Transient transport errors and HTTP 502, 503 and 504 responses are retried.

Duplicate events return existing request information rather than deliberately submitting another task.

## 8. Model Execution

Hermes is deployed as a Kubernetes StatefulSet with persistent profile storage and heartbeat-based health probes.

Source configuration: [hermes.yaml](../gitops/resources/agent-control-plane/hermes.yaml)

The repository also defines an in-cluster Ollama model-serving deployment.

| Property | Declared configuration |
|---|---|
| Ollama image | ollama/ollama:0.5.7 |
| Model | llama3.2:1b |
| Replicas | 1 |
| CPU request | 1 CPU |
| Memory request | 2 GiB |
| Memory limit | 4 GiB |
| Service port | 11434 |

Source configuration: [ollama.yaml](../gitops/resources/model-serving/ollama.yaml)

The presence of the Ollama deployment does not establish that every assessed ACP run used this backend. The active model configuration and accepted run evidence must be recorded separately.

## 9. Observability

The liaison exposes Prometheus metrics on port 9108.

| Metric | Purpose |
|---|---|
| liaison_e2e_response_latency_seconds | Request handling latency |
| liaison_acp_queue_run_latency_seconds | ACP submission and polling latency |
| liaison_model_latency_seconds | Reported inference latency |
| liaison_adapter_errors_total | Adapter errors by reason |
| liaison_adapter_retries_total | Transient ACP retries |
| liaison_duplicate_suppressed_total | Duplicate events suppressed |
| liaison_unauthorised_requests_total | Denied requests |

Model latency is recorded when ACP supplies the corresponding measurement.

The metrics endpoint also serves the liaison readiness and liveness probes. A successful metrics probe confirms endpoint availability, not necessarily successful Discord-to-ACP execution.

## 10. Security Boundaries

The liaison and Hermes deployment configurations include:

- Non-root execution.
- Runtime-default seccomp profiles.
- Disabled automatic service account token mounting.
- Read-only root filesystems.
- Disabled privilege escalation.
- Dropped Linux capabilities.
- Secret-backed sensitive configuration.

Discord tokens, signing keys, database credentials and model credentials must remain outside plaintext Git.

See [Secrets and Local Files](SECRETS-AND-LOCAL-FILES.md).

## 11. Architectural Limitations

The current design intentionally prioritises a bounded proof of concept.

- A single Kubernetes control plane does not provide control-plane high availability.
- The liaison runs as a single replica with a ReadWriteOnce volume.
- Rate-limit state is held in memory and resets when the process restarts.
- SQLite retains user identifiers and response text; an explicit retention policy is required.
- A request interrupted after local reservation may require reconciliation with ACP before recovery.
- Ollama model files use ephemeral storage and may need to be downloaded again after pod replacement.
- The liaison base deployment references a mutable image tag; the effective GitOps image configuration and deployed digest must be verified for release.
- The configured polling deadline is not a strict end-to-end latency guarantee.
- Metrics availability alone does not prove application-level availability.

These limitations identify areas for further engineering and validation rather than invalidating the proof-of-concept architecture.

## 12. Further Documentation

- [Project overview](../README.md)
- [Infrastructure](../infrastructure/README.md)
- [GitOps](../gitops/README.md)
- [Discord integration guide](../week5/README.md)
- [Reproducibility guide](../week6/README.md)
- [Experiment provenance](EXPERIMENT-PROVENANCE.md)