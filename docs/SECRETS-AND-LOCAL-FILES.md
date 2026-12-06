# Secrets Management and Repository Security

## Overview

The UWC SCC26 project separates sensitive credentials from version-controlled infrastructure configuration and application source code.

Our security approach supports reproducible deployments while limiting credential exposure across GitHub, Kubernetes, OpenStack and external services.

## Secrets management architecture

The project uses Kubernetes Sealed Secrets to support declarative GitOps deployment without storing plaintext application credentials in the repository.

```mermaid
flowchart LR
    A[Local Secret] --> B[kubeseal]
    C[Cluster Public Certificate] --> B
    B --> D[Encrypted SealedSecret]
    D --> E[Git Repository]
    E --> F[Argo CD]
    F --> G[Sealed Secrets Controller]
    G --> H[Kubernetes Secret]
    H --> I[Application Workload]
```

The Sealed Secrets controller decrypts encrypted resources inside the Kubernetes environment. Its private key must remain protected.

## Application credentials

The repository contains Sealed Secrets manifests associated with the following components:

| Component | Purpose |
|---|---|
| Discord liaison | Application authentication credentials |
| Agent Control Plane | Database authentication |
| Student Project Platform | Application and service credentials |
| Grafana | Administrative authentication |
| Wazuh | Indexer authentication |

Encrypted manifests can be maintained in Git as part of the declarative deployment configuration. Their corresponding plaintext credentials must never be committed.

## Credential handling policy

The following files and values must remain outside version control:

- OpenStack credentials and application secrets.
- Terraform state and sensitive environment variables.
- Private Terraform variable files.
- SSH and WireGuard private keys.
- Kubernetes configuration files containing credentials.
- Unsealed Kubernetes Secret manifests.
- Sealed Secrets controller private keys.
- Database passwords.
- Discord bot tokens.
- Model-serving and external API credentials.
- Private A100/H200 provider credentials.
- Local `.env` files containing sensitive information.

Use approved local credential storage, Ansible Vault where provided, and the cluster public certificate when generating Sealed Secrets.

## Repository hygiene

The repository uses `.gitignore` to exclude unnecessary generated files and reduce the risk of accidentally committing sensitive local configuration.

During repository consolidation, the team removed three tracked Python bytecode files and expanded ignore rules for Python caches and local environment files.

These changes improve repository cleanliness without modifying application behaviour.

## Security audit

A repository security inspection was performed on 6 December 2026.

### Tracked-file inspection

The initial inspection searched for common sensitive filenames, private keys, Terraform state, environment files and generated Python bytecode.

No matching tracked files were reported.

### Git history inspection

Gitleaks was used to inspect the repository history for potential credential exposure.

```bash
nix shell nixpkgs#gitleaks -c gitleaks git . --redact=100
```

| Audit metric | Result |
|---|---|
| Commits scanned | 73 |
| Data inspected | Approximately 649 KB |
| Potential findings | 16 |
| Detection rule | generic-api-key |
| Affected manifest files | 5 |

All reported findings were associated with Sealed Secrets manifest filenames:

- `discord-liaison-sealed.yaml`
- `wazuh-indexer-auth-sealed.yaml`
- `acp-db-owner-sealed.yaml`
- `grafana-admin-sealed.yaml`
- `sealed-secret.yaml` within the Student Project Platform resources.

The findings are consistent with automated detection of high-entropy encrypted values. However, their classification as false positives requires confirmation that the flagged historical values are encrypted rather than plaintext.

The audit does not establish that the entire repository and all branches are free of credentials.

## Pre-commit verification

Before committing changes, inspect the staged files:

```bash
git status --short
git diff --cached --stat
git diff --cached
git diff --cached --check
```

Periodically inspect Git history using a secret detection tool:

```bash
nix shell nixpkgs#gitleaks -c gitleaks git . --redact=100 --log-opts="--all"
```

Security reports must be sanitised before sharing. Actual credential values must not appear in pull requests, documentation or experimental evidence.

## Incident response

If a genuine credential exposure is identified:

1. Notify the responsible maintainer privately.
2. Revoke or rotate the affected credential.
3. Assess the scope of exposure.
4. Coordinate any required Git history remediation with the repository maintainers.
5. Validate the affected services following remediation.

Deleting a credential from the latest commit does not remove it from earlier Git history.

Unauthorised history rewrites and force pushes are prohibited.

## Security limitations

Automated secret detection supplements manual review but does not replace it.

Final release preparation requires confirmation of outstanding security findings and verification that sensitive credentials remain outside the published repository.

## Related documentation

- [System Architecture](ARCHITECTURE.md)
- [Repository Model](REPOSITORY-MODEL.md)
- [Deployment Guide](DEPLOYMENT.md)
- [Engineering Handover](HANDOVER.md)
- [Experiment Provenance](EXPERIMENT-PROVENANCE.md)