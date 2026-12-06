# Upstream References and Implementation Mapping

## Overview

The UWC SCC26 project builds upon established infrastructure, agent orchestration and reproducibility principles provided by the upstream reference projects.

Rather than replicating the complete production environment, our team adapted these principles to a smaller, five-node proof-of-concept infrastructure supporting human–agent collaboration through Discord.

This document distinguishes upstream reference material from the team's implementation.

## Upstream reference projects

| Repository | Role |
|---|---|
| `nyameko/infra-hpc-qc-k8s` | Infrastructure architecture and deployment reference |
| `nyameko/quantum-workflows` | Experimental provenance and reproducibility principles |
| `nyameko/quantum-platform` | Student Project Platform architectural reference |
| `nyameko/agent-control-plane` | Agent orchestration and persistent execution infrastructure |

## Infrastructure reference

### infra-hpc-qc-k8s

Programme reference revision:

```text
c493703da5fca804463db444e871c6b64b3141b9
```

The upstream infrastructure project provides reference implementations for networking, infrastructure automation, Kubernetes, persistent storage, observability and security.

Our team adapted these concepts to the SCC26 environment.

| Upstream concept | Team implementation |
|---|---|
| Infrastructure as Code | OpenStack provisioning through Terraform |
| Automated host configuration | Ansible playbooks and inventory |
| Secure network access | WireGuard gateway |
| Private DNS | Pi-hole-based DNS infrastructure |
| Kubernetes API availability | HAProxy API load balancer |
| Container orchestration | One control-plane node and two worker nodes |
| Persistent block storage | OpenStack Cinder CSI |
| Declarative application deployment | Argo CD and GitOps |
| Application ingress | Traefik and cert-manager |
| Infrastructure monitoring | Prometheus and Grafana |
| Security monitoring | Wazuh and Suricata |

### Reference material by implementation phase

| Phase | Upstream reference material |
|---|---|
| Week 1 | `02-networking-and-security.md`, `03-deployment-terraform-ansible.md`, Terraform and Ansible documentation |
| Week 2 | `04-kubernetes-platform-revised.md`, `04a-cinder-csi-and-the-ansible-to-gitops-boundary.md`, `04b-argocd-gitops-secrets-ksops.md` |
| Week 3 | Wazuh and Suricata deployment documentation, Prometheus and Grafana resources |
| Week 4 | `10-agent-control-plane-phase1.md` and ACP GitOps resources |

The upstream environment is larger than the student deployment. Slurm, NFS and Jupyter are not part of this project's baseline infrastructure.

## Experimental reproducibility reference

### quantum-workflows

Programme reference revision:

```text
db43399cc4dcb8ed2c02b5dd9241d106e3d6715d
```

Although our project is not primarily concerned with quantum computation, it adopts the upstream project's engineering principles.

| Principle