# GCP Infrastructure Automation Platform

This repository defines foundational Google Cloud Platform (GCP) infrastructure in Terraform. The dev environment composes networking, IAM, and GKE in a single GCP project.

## 🧠 Design Philosophy

- **Infrastructure as Code (IaC) First** — Define infrastructure in Terraform and review changes in pull requests.
- **Module Isolation** — Keep networking, IAM, and GKE in modules with explicit inputs and outputs.
- **Shared Environment Inputs** — Set the project, region, environment name, and VPC name in the dev root.
- **Security Controls** — The GKE configuration enables private nodes and Workload Identity at cluster level. The control-plane endpoint remains public.

## 📁 Repository Structure

- `environments/dev/` — Terraform root for the current dev environment.
- `modules/`: Reusable, version-controlled Terraform modules.
- `docs/adr/`: Architecture Decision Records explaining why specific technical choices were made.
- `scripts/`: Utility scripts for bootstrap and operations.

## 🚀 Getting Started

From the repository root, create a local dev input file from the example.

```sh
cp -n environments/dev/terraform.tfvars.example environments/dev/terraform.tfvars
```

Replace `project_id` with the intended dev project ID and review `region`, `environment`, and `vpc_name`. Terraform loads `terraform.tfvars` automatically when run from `environments/dev`. Git ignores the local file and tracks the example. Use a `.tfplan` suffix for saved plans so Git ignores them too. The Google provider remains on major version 5.

For an existing deployment, confirm the target project, region, and resource names before planning. The refactor preserves Terraform resource addresses, but changing a resource's project, region, or name can require replacement.

### Local validation

From the repository root, initialize with the GCS backend disabled, validate, and run the tests. The initial provider download requires access to the Terraform Registry. Subsequent checks use the installed provider, Terraform, and Python 3. The suite was verified with Terraform 1.17.2.

```sh
CHECKPOINT_DISABLE=1 terraform -chdir=environments/dev init -backend=false -lockfile=readonly
CHECKPOINT_DISABLE=1 terraform -chdir=environments/dev validate -no-color
CHECKPOINT_DISABLE=1 python3 environments/dev/tests/check_wiring.py
```

The input suite uses `terraform.tfvars.example` and replaces the child modules to exercise root variable validation. The wiring suite plans the actual dev modules with a mocked Google provider and synthetic values. The runner checks each child resource's project, applicable region, and cross-module references in that plan. Both suites use plan mode and run without GCP credentials.

### Known backend and bootstrap mismatch

[`environments/dev/backend.tf`](environments/dev/backend.tf) targets `gs://nexus-dev-platform-01-tf-state` with prefix `terraform/state/dev`. With its current settings, [`scripts/bootstrap.sh`](scripts/bootstrap.sh) targets `gs://nexus-platform-505300-tf-state`. The dev `project_id` input configures the provider and resource modules. Backend settings are separate from Terraform input variables. Defer bootstrap and backend initialization until the state bucket and prefix are reconciled in the next engineering task.

## 📜 Architecture Decision Records (ADRs)

- [ADR-0001 — Use GCS Backend for Remote State](docs/adr/0001-use-gcs-backend.md)
