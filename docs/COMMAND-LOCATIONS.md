# Operational Command Locations

This document describes the administration boundaries and command execution locations used by the UWC SCC26 team.

Our infrastructure separates local development, network administration, Kubernetes management and application execution. This separation limits credential exposure and maintains a consistent operational workflow.

## Administration boundaries

| Location | Tools and responsibilities |
|---|---|
| Team workstation | Git, SSH, OpenStack CLI, Terraform, Ansible and kubeseal |
| GitHub | Source control, pull requests, CI, container builds, GHCR and GitOps configuration |
| `edge-01` | WireGuard, private DNS, Pi-hole, nftables, Wazuh Manager and Suricata |
| `api-lb-01` | HAProxy and Kubernetes API endpoint |
| `k8s-cp-01` | Kubernetes administration, kubectl, Cilium diagnostics and cluster inspection |
| `k8s-worker-01` | Kubernetes workload execution |
| `k8s-worker-02` | Kubernetes workload execution |
| A100/H200 systems | Separately authorised GPU workloads and model-serving experiments |

## Workstation operations

Team members use their workstations to develop infrastructure configuration, manage Git branches and connect to the private infrastructure through WireGuard.

Typical repository operations:

```bash
git fetch origin
git switch dev
git pull --ff-only
git switch -c feature/example
```

Infrastructure planning is performed from the appropriate Terraform environment:

```bash
cd infrastructure/terraform/environment
terraform validate
terraform plan
```

Infrastructure changes require review and authorisation before application.

## Kubernetes administration

Kubernetes administration is performed from `k8s-cp-01`, rather than personal workstations.

Typical inspection commands include:

```bash
kubectl get nodes -o wide
kubectl get pods -A
kubectl get applications -n argocd
kubectl get pvc -A
kubectl get storageclass
```

These commands were used during the December deployment validation to inspect cluster readiness, application health and persistent storage.

Permanent Kubernetes configuration changes are committed to Git and reconciled through Argo CD.

## Application execution

The Kubernetes environment hosts the following platform components:

- Argo CD and GitOps-managed applications.
- Cinder CSI persistent storage.
- Traefik and cert-manager.
- Prometheus and Grafana.
- Wazuh components.
- Student Project Platform.
- Agent Control Plane and Hermes.
- Discord liaison service.
- Ollama model-serving component.

Application containers are managed through their Kubernetes workload definitions rather than manual changes inside running containers.

## Security boundary

The team maintains the original programme requirement that Kubernetes credentials and administrative tools remain inside the designated cluster administration boundary.

Personal workstations are used for infrastructure authoring, automation and secure remote access, not direct Kubernetes administration.

## Related documentation

- [System Architecture](ARCHITECTURE.md)
- [Deployment Guide](DEPLOYMENT.md)
- [System Validation](VALIDATION.md)
- [Engineering Handover](HANDOVER.md)