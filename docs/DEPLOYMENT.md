# Deployment and Reproducibility

[Back to project overview](../README.md) | [System architecture](ARCHITECTURE.md)

## 1. Overview

Collab Agent follows a declarative deployment model in which infrastructure, host configuration and Kubernetes applications are managed through version-controlled sources.

```mermaid
flowchart TD
    A[Private environment configuration] --> B[Terraform]
    B --> C[OpenStack infrastructure]
    C --> D[Ansible host configuration]
    D --> E[Private networking and HAProxy]
    E --> F[Kubernetes and Cilium]
    F --> G[Argo CD and Sealed Secrets]
    G --> H[Cinder persistent storage]
    H --> I[Monitoring and security]
    I --> J[Student Project Platform]
    J --> K[ACP and Hermes]
    K --> L[Discord Liaison]
    L --> M[End-to-end validation]
```

Each layer should be validated before proceeding to the next.

## 2. Prerequisites

### Workstation tools

| Tool | Purpose |
|---|---|
| Git | Repository management |
| OpenStack CLI | Cloud resource inspection |
| Terraform | Infrastructure provisioning |
| Ansible | Host configuration |
| SSH | Remote administration |
| WireGuard | Private network access |
| kubeseal | Secret encryption |

### Required access

- Authorised OpenStack project access.
- Sufficient compute, network and storage quotas.
- SSH authentication material.
- WireGuard configuration.
- GitHub repository and container registry access.
- Discord application credentials.
- ACP signing and database credentials.
- Approved model backend access.

Private configuration must be supplied through protected environment files or approved secret-management mechanisms.

See [Secrets and Local Files](SECRETS-AND-LOCAL-FILES.md).

## 3. Repository Preparation

Clone the repository:

```bash
git clone https://github.com/chpc-tech-eval/collab-agent-scc26.git
cd collab-agent-scc26
```

For active development:

```bash
git switch dev
git pull --ff-only
git rev-parse HEAD
git status --porcelain
```

For reproducibility assessment, use the exact accepted Git commit rather than assuming the latest development branch represents the assessed release.

## 4. Deployment Stages

| Stage | Deployment guide | Acceptance criterion |
|---|---|---|
| Infrastructure | [Week 1](../week1/README.md) | OpenStack resources provisioned |
| Host configuration | [Week 1](../week1/README.md) | Hosts configured and private access operational |
| Kubernetes | [Week 2](../week2/README.md) | Control plane, workers and networking healthy |
| GitOps and storage | [Week 2](../week2/README.md) | Argo CD reconciliation and persistent storage |
| Observability and security | [Week 3](../week3/README.md) | Live monitoring and security evidence |
| Student Project Platform | [Week 3](../week3/README.md) | Authenticated application with persistent state |
| ACP and Hermes | [Week 4](../week4/README.md) | Authorised diagnostic and persistent execution history |
| Discord Liaison | [Week 5](../week5/README.md) | Authenticated Discord-to-ACP request |
| Reproducibility | [Week 6](../week6/README.md) | Reconstruction and accepted project run |
| Release | [Week 7](../week7/README.md) | Reviewed engineering handover |

The linked guides contain the detailed deployment procedures and layer-specific acceptance requirements.

## 5. Infrastructure Provisioning

Terraform configuration is located under:

`infrastructure/terraform/environment/`

Reusable compute, networking and security modules are maintained under:

`infrastructure/terraform/modules/`

Review the Terraform configuration and supply the required private environment inputs before provisioning.

```bash
cd infrastructure/terraform/environment
terraform init
terraform validate
terraform plan
```

Review the proposed infrastructure changes before applying them.

```bash
terraform apply
```

Never apply an unexpected replacement or destruction plan.

Reference: [Terraform environment documentation](../infrastructure/terraform/environment/README.md).

## 6. Host Configuration

Ansible configuration is maintained under:

`infrastructure/ansible/`

The host configuration responsibilities include:

- Operating system bootstrap.
- Edge gateway and private networking.
- HAProxy configuration.
- Kubernetes prerequisites.
- Kubernetes cluster bootstrap.
- Argo CD installation.
- Security monitoring agents.

Use the inventory and playbook execution procedures documented in Weeks 1 and 2.

## 7. Kubernetes and GitOps

Kubernetes administration takes place from `k8s-cp-01`.

Argo CD application definitions are maintained in:

`gitops/applications/`

Application resources are maintained in:

`gitops/resources/`

The root application is defined in:

`gitops/bootstrap/root-application.yaml`

Permanent application changes must be committed to Git and reconciled through Argo CD.

### Non-destructive inspection

Run the following from the Kubernetes administration node:

```bash
kubectl get nodes -o wide
kubectl get pods -A
kubectl get pvc -A
kubectl get storageclass
kubectl get applications -n argocd
```

These commands inspect the deployed state without modifying resources.

Healthy pods and synchronised applications are necessary but insufficient evidence of end-to-end functionality.

## 8. Application Validation

After deployment, validate the following:

- Student Project Platform authentication.
- Database-backed application persistence.
- ACP diagnostic execution.
- Hermes worker availability.
- Configured model backend connectivity.
- Discord liaison connectivity.
- Authorised diagnostic execution through Discord.
- Rejection of unauthorised identities.
- Duplicate request suppression.
- Persistent task and response history.

An authorised Discord user can invoke the supported diagnostic using:

```text
/diag
```

The expected response contains an ACP task identifier, run status and available diagnostic analysis.

Retain the corresponding task and run identifiers as assessment evidence.

## 9. Reproducibility and Recovery

Before an authorised rebuild, preserve the required recovery material:

- Terraform state.
- OpenStack credentials.
- SSH and WireGuard authentication material.
- Sealed Secrets recovery keys or protected re-sealing inputs.
- Required application data.
- Accepted experimental results.

A newly provisioned cluster may generate a different Sealed Secrets encryption key. Existing encrypted secrets must either be restored using the approved recovery key or re-sealed using the new cluster certificate.

Never commit private recovery material to Git.

Follow the complete [Week 6 reproducibility procedure](../week6/README.md) for an authorised rebuild.

## 10. Release Provenance

Every assessed deployment should record:

| Field | Required evidence |
|---|---|
| Source version | Exact Git commit SHA |
| Container versions | Effective image references and digests |
| Infrastructure | Accepted topology and configuration |
| Model backend | Model name, version and execution placement |
| Experimental results | Accepted task and run identifiers |
| Validation | Test outputs and acceptance records |
| Recovery | Rebuild procedure and manual interventions |
| Limitations | Known failures and unresolved issues |

See [Experiment Provenance](EXPERIMENT-PROVENANCE.md).

## 11. Resource Cleanup

Resource destruction must only occur with instructor or authorised team approval.

Before cleanup:

1. Confirm the assessment and demonstration requirements have been satisfied.
2. Preserve required evidence and recovery material.
3. Review the proposed Terraform destruction plan.
4. Remove resources through their declarative management path.
5. Verify that unused OpenStack instances, volumes and floating IPs have been released.

Do not assume that deleting Kubernetes workloads releases every underlying cloud resource. Retained Cinder volumes require particular attention.

## 12. Operational References

- [Command execution locations](COMMAND-LOCATIONS.md)
- [Secrets and local files](SECRETS-AND-LOCAL-FILES.md)
- [Infrastructure documentation](../infrastructure/README.md)
- [GitOps documentation](../gitops/README.md)
- [Contribution workflow](../CONTRIBUTING.md)
- [Upstream reference map](UPSTREAM-REFERENCE-MAP.md)