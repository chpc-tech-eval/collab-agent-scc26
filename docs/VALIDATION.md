# System Validation and Deployment Evidence

[Back to project overview](../README.md) | [Architecture](ARCHITECTURE.md) | [Deployment](DEPLOYMENT.md)

## 1. Validation Overview

See [System Validation and Deployment Evidence](docs/VALIDATION.md)
for the observed cluster health, persistent storage,
GitOps reconciliation and running container image digests.

This document records observed deployment state and distinguishes infrastructure availability from application-level acceptance.

**Observation date:** 6 December 2026

**Evidence source:** Kubernetes API inspection from the cluster administration node.

## 2. Kubernetes Environment

| Property | Observed value |
|---|---|
| Kubernetes version | v1.36.4 |
| Operating system | Rocky Linux 9.5 |
| Container runtime | containerd 2.3.4 |
| CPU architecture | amd64 |
| Registered nodes | 3 |
| Ready nodes | 3 |

### Node status

| Node | Role | Status |
|---|---|---|
| k8s-cp-01 | Control plane | Ready |
| k8s-worker-01 | Worker | Ready |
| k8s-worker-02 | Worker | Ready |

All three Kubernetes nodes reported Ready at the time of inspection.

## 3. GitOps Reconciliation

All 14 registered Argo CD applications reported Synced.

| Application | Sync status | Health |
|---|---|---|
| agent-control-plane | Synced | Healthy |
| cert-manager | Synced | Healthy |
| cert-manager-config | Synced | Healthy |
| cinder-csi | Synced | Healthy |
| grafana | Synced | Healthy |
| ingress-smoke-test | Synced | Progressing |
| model-serving | Synced | Healthy |
| monitoring-dashboards | Synced | Healthy |
| prometheus | Synced | Healthy |
| quantum-platform-standin | Synced | Healthy |
| root | Synced | Healthy |
| student-platform | Synced | Progressing |
| traefik | Synced | Healthy |
| wazuh | Synced | Progressing |

**Summary:** 14 of 14 applications synchronised, with 11 reporting Healthy and three reporting Progressing.

The Progressing applications require further investigation before full environment health can be asserted.

## 4. Agent and Model Workloads

| Workload | Ready | Status | Restarts |
|---|---|---|---:|
| ACP API | 1/1 | Running | 0 |
| Hermes worker | 1/1 | Running | 0 |
| ACP PostgreSQL | 1/1 | Running | 0 |
| Discord liaison | 1/1 | Running | 0 |
| Ollama | 1/1 | Running | 0 |

All five inspected workloads were running and ready, with no recorded restarts for their current pod instances.

This establishes workload availability at the observation time, but does not independently prove successful end-to-end diagnostic execution.

## 5. Persistent Storage

All eight observed persistent volume claims were Bound.

| Workload | Capacity | Storage class | Status |
|---|---:|---|---|
| ACP PostgreSQL | 20 GiB | cinder-agent-retain | Bound |
| Discord liaison | 1 GiB | cinder-agent-retain | Bound |
| Hermes profile | 10 GiB | cinder-agent-retain | Bound |
| Cinder validation | 1 GiB | cinder-ssd | Bound |
| Grafana | 10 GiB | cinder-ssd | Bound |
| Prometheus | 10 GiB | cinder-ssd | Bound |
| Student Platform PostgreSQL | 5 GiB | cinder-ssd | Bound |
| Wazuh indexer | 20 GiB | cinder-ssd | Bound |
| **Total** | **77 GiB** | | |

All observed claims use ReadWriteOnce access.

### Storage classes

| Storage class | Reclaim policy | Volume expansion |
|---|---|---|
| cinder-agent-retain | Retain | Enabled |
| cinder-default | Delete | Enabled |
| cinder-hdd | Delete | Enabled |
| cinder-ssd | Delete | Enabled |

All four storage classes use the OpenStack Cinder CSI provisioner and WaitForFirstConsumer volume binding.

The agent workloads have 31 GiB of allocated persistent storage under the Retain reclaim policy.

Bound volumes establish successful storage allocation. Application data recovery following pod replacement requires separate validation.

## 6. Observed Container Image Provenance

The following image references and digests were obtained directly from the running ACP namespace workloads.

### ACP API

Image:

`ghcr.io/nyameko/agent-control-plane:sha-4bf0a3f292ab7750f91afea2f30d9519d1fccb42`

Observed digest:

`sha256:88286de5de5b7c5152115bda926c2e6c54fa218483d9ba9fea27cb42620af3fa`

### Hermes worker

Image:

`ghcr.io/nyameko/agent-control-plane-hermes:sha-4bf0a3f292ab7750f91afea2f30d9519d1fccb42`

Observed digest:

`sha256:4ef8c30839b7065a7a7e52815c4ae2f71df83ca90da8d1d3f65ae217e2d8c445`

### PostgreSQL

Image:

`postgres:18`

Observed digest:

`sha256:64c8b0d31e4ab6ea665e8426ea406a94bf52de3c05b3a4a8bf713704eefa9328`

### Discord liaison

Image:

`ghcr.io/chpc-tech-eval/discord-liaison:latest`

Observed digest:

`sha256:4ef26ddf4e3bb759340833b07e2a8ecf785d2ec2932a3225573b84b0b3850d5d`

The Discord liaison uses a mutable image tag. Its observed digest provides an immutable identifier for the inspected container image. Pinning the accepted image digest should be considered during release preparation.

These are observed deployment versions, not a declaration that the final assessment release has been frozen.

## 7. Validation Summary

| Validation criterion | Evidence status |
|---|---|
| Kubernetes node readiness | Verified |
| GitOps synchronisation | Verified |
| Complete Argo CD application health | Partial |
| ACP workload readiness | Verified |
| Hermes workload readiness | Verified |
| Discord liaison workload readiness | Verified |
| Ollama workload readiness | Verified |
| Cinder volume provisioning | Verified |
| ACP namespace image provenance | Recorded |
| Successful Discord diagnostic | Requires accepted run evidence |
| Unauthorised identity rejection | Requires test evidence |
| Duplicate request suppression | Requires test evidence |
| Persistence following pod replacement | Requires recovery evidence |
| End-to-end latency | Requires measured results |
| Full infrastructure rebuild | Requires rebuild evidence |

Unverified criteria are not necessarily failed criteria. They indicate that the supporting evidence has not been established by this inspection.

## 8. Reproducing the Inspection

Run the following read-only commands from the Kubernetes administration node:

```bash
kubectl get nodes -o wide
kubectl get applications -n argocd
kubectl get pods -n agent-control-plane
kubectl get pods -n model-serving
kubectl get pvc -A
kubectl get storageclass
```

Capture running image identifiers:

```bash
kubectl get pods -n agent-control-plane \
  -o custom-columns='POD:.metadata.name,IMAGE:.spec.containers[*].image,DIGEST:.status.containerStatuses[*].imageID'
```

Record the observation date and relevant Git revision alongside each evidence capture.

## 9. Evidence Limitations

This inspection represents a point-in-time deployment snapshot.

It does not independently establish historical uptime, application correctness, model accuracy, security effectiveness or reproducibility following a complete infrastructure rebuild.

Accepted experimental results should be linked to the corresponding source revision, image digests and task/run identifiers.

See [Experiment Provenance](EXPERIMENT-PROVENANCE.md) for the evidence contract.