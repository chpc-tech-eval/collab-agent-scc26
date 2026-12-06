# Technical Poster — Collab Agent

**University of the Western Cape · Team Jargon · CHPC Student Cluster Competition 2026**

**A Persistent and Auditable Control Plane for Bounded Agentic Research Operations on Cloud-Native Infrastructure**

![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?logo=kubernetes&logoColor=white)
![OpenStack](https://img.shields.io/badge/OpenStack-ED1944?logo=openstack&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-844FBA?logo=terraform&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo_CD-EF7B4D?logo=argo&logoColor=white)
![Discord](https://img.shields.io/badge/Discord-5865F2?logo=discord&logoColor=white)

[Poster](#the-poster) · [Question](#research-question) · [Architecture](#2-architecture-and-task-lifecycle) · [Method](#3-method) · [Evidence](#4-evidence-and-metric-sources) · [Results](#6-key-results) · [Limitations](#7-limitations-and-conclusion) · [Reproducibility](#reproducibility-strip) · [Checklist](#poster-review-checklist)

---

## The Poster

<p align="center">
  <a href="Poster_Gradient.pdf">
    <img src="Poster.jpg" alt="Technical poster: A Persistent and Auditable Control Plane for Bounded Agentic Research Operations on Cloud-Native Infrastructure" width="100%">
  </a>
</p>

<p align="center"><em>Click the poster to open the full-resolution PDF.</em></p>

| Resource | Link |
|---|---|
| Print-ready PDF | [`Poster_Gradient.pdf`](Poster_Gradient.pdf) |
| Preview image | [`Poster.jpg`](Poster.jpg) |
| Technical paper | [`../paper/main.tex`](../paper/main.tex) |
| Project README | [`../README.md`](../README.md) |
| Experiment provenance | [`../docs/EXPERIMENT-PROVENANCE.md`](../docs/EXPERIMENT-PROVENANCE.md) |

**Authors:** Maxwell Kei Farouk · Erin Jordan Salo · Ashley Kieran Tom · Pride McPetane Mnisi
**Mentors:** Justin Marc Cheney · Nyameko Lisa

> **Format:** landscape, three-column layout with a reproducibility footer. The source stays editable so it can be resized if the event specifies another size.

## Research Question

> Can chat-driven agents run cluster diagnostics without holding credentials, while every task stays authenticated, audited and recoverable?

The poster is not the paper pasted onto a large page. A technically literate viewer should understand the problem, architecture, method and strongest evidence in roughly **2–3 minutes**, with enough depth left over for conversation.

---

## Storyboard

<details>
<summary><strong>Poster layout (click to expand)</strong></summary>

```text
┌─────────────────────────────────────────────────────────────────────┐
│ TITLE / AUTHORS / AFFILIATION / ONE-SENTENCE RESEARCH QUESTION      │
├──────────────────────┬──────────────────────┬───────────────────────┤
│ 1. PROBLEM & WHY     │ 3. METHOD            │ 6. KEY RESULTS        │
│    IT MATTERS        │                      │                       │
│                      │ 4. EVIDENCE /        │ 1--3 strong figures   │
│ 2. ARCHITECTURE &    │    METRIC SOURCES    │ + compact result table│
│    TASK LIFECYCLE    │                      │                       │
│    (large figures)   │ 5. INTERPRETATION    │ 7. LIMITATIONS &      │
│                      │    & LESSONS         │    CONCLUSION         │
├──────────────────────┴──────────────────────┴───────────────────────┤
│ REPRODUCIBILITY STRIP: repo · Git SHA · image digests · versions    │
└─────────────────────────────────────────────────────────────────────┘
```

</details>

---

## 1. Problem and Why It Matters

- Agents with shell or admin credentials break least privilege and audit.
- Chat names and roles are not identity, so the attack surface must not grow.

> Discord is a conversational interface, not a remote shell or an independent source of platform authority.

## 2. Architecture and Task Lifecycle

Everything except the user runs on Kubernetes on Sebowa OpenStack. Hermes can reach only DNS, PostgreSQL, Prometheus and Ollama.

```mermaid
flowchart TD
    subgraph ID[User-facing identity boundary]
        U[Discord or Browser<br/>authenticated session] --> L[Liaison or Student Platform<br/>identity link, Ed25519 sign]
    end

    subgraph CP[Control plane and canonical state]
        L -->|Ed25519 assertion| API[ACP API<br/>verify claims, enqueue]
        API -->|persist task| DB[(ACP PostgreSQL<br/>schema v8 audit ledger)]
    end

    subgraph EG[Cilium default-deny egress]
        API -->|dispatch| H[Singleton Hermes<br/>no tokens, no shell<br/>Cinder profile PVC]
    end

    H -->|query| P[Prometheus<br/>read-only pod metrics]
    H -->|summarize| O[Inference service<br/>Ollama llama3.2:1b<br/>port 11434 only]
    H -->|persist evidence and summary| API
```

*Privilege separation: authentication, orchestration, state and isolated inference are separate components.*

### Discord `!diag` lifecycle (run `662e614c`)

```mermaid
sequenceDiagram
    participant D as Discord
    participant L as Liaison
    participant A as ACP
    participant H as Hermes
    participant P as Prometheus
    participant O as Ollama

    D->>L: !diag
    L->>A: signed assertion
    A->>H: dispatch (+1.00 s)
    H->>P: query (+57 ms)
    P-->>H: pod readiness evidence
    H->>A: persist evidence (stored before the LLM runs)
    H->>O: summarize (+24.03 s)
    O-->>H: summary
    H->>A: persist summary
    A-->>L: result
    L-->>D: reply
```

Four failure injections are marked **A to D** on the poster:

| Mark | Injection | Observed outcome |
|---|---|---|
| **A** | Unlinked user | Rejected in 0.11 ms |
| **B** | Missing telemetry | `diagnostic_no_data` |
| **C** | Egress blocked | `hermes_timeout`, 180 s |
| **D** | Pods deleted | History kept, rerun OK |

## 3. Method

1. Provision five nodes (Terraform); converge (Ansible).
2. Deploy Cilium, monitoring and security telemetry; reconcile with Argo CD.
3. Inject failures: missing telemetry, blocked egress, pod deletions.
4. Run Discord `!diag` as a linked and an unlinked user.

| | Detail |
|---|---|
| **Held constant** | Node baseline, image digests, `llama3.2:1b`, same query |
| **Varied** | Telemetry on/off, egress policy, pod lifecycle, linked/unlinked user |
| **Success measured by** | Terminal state, durable ledger record, latency |

## 4. Evidence and Metric Sources

| Source | What it gives us |
|---|---|
| Ansible, `chronyc` | Convergence, clock offset |
| Prometheus, liaison | Scrape health, latency, denials |
| ACP PostgreSQL ledger | Task, run and event records |
| Cilium, Wazuh, Suricata | Blocked egress, IDS events |

Provenance chain: `task ID` → `run ID` → `image digest` → `Git SHA`

See the [experiment provenance contract](../docs/EXPERIMENT-PROVENANCE.md).

## 5. Interpretation and Lessons

**Observed**

- Evidence is persisted before the LLM summarises.
- Stored evidence read `true 1, false 0, unknown 0`, yet the 1B model reported "1 of 2 pods" unready.
- Failures ended in explicit states, never invented output.
- Task history survived deleting both the liaison and Hermes pods.

**Likely explanation**

- The query returns three condition series. The small model probably read them as duplicates (not tested with a larger model).

## 6. Key Results

Where the time goes in the Discord `!diag` run (`662e614c`):

| Stage | Time |
|---|---:|
| Queue claim | 1.00 s |
| Prometheus query | 57 ms |
| LLM summary | 24.03 s (96% of total) |
| **Total ACP runtime** | **25.09 s** |

The queue claim and the Prometheus query take about 1 s. The 1B model on CPU takes the rest.

| Scenario | Outcome |
|---|---|
| Host convergence | `ok=5, changed=0`; offset under 0.42 ms |
| Missing telemetry | `diagnostic_no_data` |
| Egress blocked | `hermes_timeout` (180 s) |
| Direct inference | Succeeded, 32.86 s |
| Discord `!diag` | Succeeded, 25.09 s |
| Both pods deleted | Succeeded, 24.66 s |
| Unlinked user | Rejected in 0.11 ms |

### Retained run records (UTC)

Full task and run IDs are in the paper (Table II).

| Scenario | Task | Run | Timestamp |
|---|---|---|---|
| Missing telemetry | `69f726bf` | `86512570` | 2026-12-04T23:28:20Z |
| Egress containment | `2699163a` | `2edea64f` | 2026-12-04T23:53:18Z |
| Direct inference | `628f2872` | `06149af5` | 2026-12-05T01:02:59Z |
| Hermes pod deleted | `12c02f2a` | `ca694e7f` | 2026-12-05T01:17:36Z |
| Discord `!diag` | `ea1d83de` | `662e614c` | 2026-12-05T02:50:22Z |
| Both pods deleted | `881a29b6` | `3c1defb0` | 2026-12-05T02:59:57Z |
| Full-output Discord UI | `1d20295f` | `8998f0d3` | 2026-12-05T03:12:59Z |

### Implementation history

These pull requests document how the system was built. End-to-end acceptance rests on the runs above.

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

## 7. Limitations and Conclusion

### Limitations

- No GPU access: the 1B model runs on CPU as a proof of concept (about 24 s per summary).
- No destructive teardown: reproducibility was verified non-destructively (zero-drift plan, idempotent Ansible, pod deletion).
- Student-scale proof of concept: a single Kubernetes control plane, a singleton Hermes worker and shared virtualised hardware.

### Conclusion

> Separating authentication, orchestration, state and isolated inference gives auditable agent operations without exposing credentials.

### Next steps

- Larger models on accelerators.
- Multi-replica control-plane high availability.
- Per-tool assertion scopes.

---

## Reproducibility Strip

Matches the footer on the poster. Full image digests are in the paper's Reproducibility section. **Never print credentials, internal secrets or unnecessarily sensitive network details.**

| Item | Value |
|---|---|
| Repository | [chpc-tech-eval/collab-agent-scc26](https://github.com/chpc-tech-eval/collab-agent-scc26) |
| `dev` commit | `77f9cfb2` |
| ACP upstream commit | `4bf0a3f2` |
| Student Platform | `sha-d476011` |
| Platform image | `sha256:ff4b60be54d1…` |
| ACP image | `sha256:88286de5de5b…` |
| Hermes image | `sha256:4ef8c30839b7…` |
| Versions | Terraform 1.15.3 · Kubernetes 1.36.4 · Cilium 1.20.1 · Ollama 0.5.7 |
| Runs | `662e614c`, `3c1defb0` |

---

**University of the Western Cape · CHPC SCC 2026 · Collab Agent**
