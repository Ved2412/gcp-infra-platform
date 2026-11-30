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

### Remote state configuration

The dev root declares a partial GCS backend. The ignored `environments/dev/backend.hcl` supplies the bucket and state prefix to both bootstrap and Terraform. The file accepts two literal assignments, `bucket` and `prefix`, plus blank lines and whole-line comments. The bootstrap accepts a 3–63 character DNS-style bucket name and a nonempty, slash-separated relative prefix. It takes the bucket-owning project and region as explicit arguments, independently of the resource project and region in `terraform.tfvars`.

**Existing deployments:** Confirm the exact bucket, prefix, and workspace for the authoritative state before using the example or initializing the backend. An empty bucket or prefix can make Terraform propose recreating existing resources. If the state location is uncertain, stop and use the migration checklist below.

### Fresh environment setup

This procedure is for a confirmed fresh environment and requires approval for cloud provisioning. Install Terraform, Bash, Python 3, and the Google Cloud CLI. The state project must already exist with billing and the necessary APIs available. Authenticate `gcloud` as a bootstrap operator with `resourcemanager.projects.get` and the required `storage.buckets.list`, `get`, `create`, and `update` permissions in the owning project. Configure Terraform’s backend identity separately through Application Default Credentials or approved service account impersonation. Keep credentials out of the backend file.

Copy the example and edit the bucket and prefix in the resulting file. Use a globally unique bucket name.

```sh
cp -n environments/dev/backend.hcl.example environments/dev/backend.hcl
bash scripts/bootstrap.sh --project example-state-project --region us-central1 \
  --backend-config environments/dev/backend.hcl --dry-run
```

Replace `example-state-project` and the region with the approved state project and location. After reviewing the dry-run target and obtaining approval, omit `--dry-run` to create or verify the bucket.

```sh
bash scripts/bootstrap.sh --project example-state-project --region us-central1 \
  --backend-config environments/dev/backend.hcl
```

The script verifies the bucket’s project number, location, uniform bucket-level access, public access prevention, versioning, and absence of bucket retention or default event-based holds. A successful project listing can establish absence in that project. A globally occupied name still causes creation to fail. If the post-create versioning step fails, the bucket may exist with incomplete settings. Review it separately before retrying or using it for state.

Before storing state, verify the CMEK and Data Access audit logging requirements in ADR-0001 through the separate platform controls. With the state access grants in place, initialize from the same file. The `-chdir` option resolves `backend.hcl` relative to the dev root.

```sh
terraform -chdir=environments/dev init -backend-config=backend.hcl -lockfile=readonly
```

### State access, locking, and recovery

Grant `roles/storage.objectAdmin` on the state bucket to designated Terraform state writers so they can read and write state and create and remove locks. Scope the role to the bucket and keep operator access separate from deployment permissions in the resource project. Use `roles/storage.objectViewer` for authorized read-only recovery access where sufficient. State and its previous generations can contain secrets. Restrict access to saved plans, state backups, and the local `.terraform/` directory.

Terraform uses a separate lock object for each workspace’s state. Keep locking enabled and investigate the owning run before considering force-unlock. Bucket retention and default object holds can prevent lock deletion. Preserve noncurrent state generations under a reviewed recovery policy and monitor storage growth. Before restoring a generation, stop writers, protect a copy of the current generation, verify workspace, lineage and serial, and obtain approval for the restore. Verify state and a reviewed plan before resuming writers. See the [Terraform GCS backend reference](https://developer.hashicorp.com/terraform/language/backend/gcs).

### State migration checklist

Use this checklist only with explicit approval from the state owner. This repository change has been validated offline. Cloud provisioning and state migration have not been tested.

1. Inventory the authoritative source project, bucket and prefix or local state path, all workspaces, state lineage and serial, and any encryption keys required for access. If keeping the same bucket and prefix, preserve those exact values in `backend.hcl` and review reinitialization separately.
2. Review the destination project, bucket, prefix, access, recovery settings, and whether any state already exists there. Resolve uncertainty or conflicts before proceeding.
3. Agree on a change window and rollback owner. Pause all Terraform writers, verify there is no active lock, and make a protected backup of each workspace state and its source generation.
4. After explicit approval of the source, destination, and backup, migrate from a workspace initialized against the verified source using Terraform’s `init -migrate-state` and the reviewed `-backend-config`. Review prompts and results. Preserve the source and backups. `-reconfigure` skips state copying and is unsuitable for moving state.
5. Verify workspace coverage, state lineage, serial, and resource addresses at the destination. Review a separately approved plan for unexpected changes. Resume writers only after verification, or follow the agreed rollback procedure.

### Local validation

From the repository root, initialize with the GCS backend disabled, validate, and run the tests. The initial provider download requires access to the Terraform Registry. Subsequent checks use the installed provider, Terraform, and Python 3. The suite was verified with Terraform 1.17.2.

```sh
bash -n scripts/bootstrap.sh
python3 -B -m unittest discover -s scripts/tests -v
CHECKPOINT_DISABLE=1 terraform fmt -check -recursive -no-color
CHECKPOINT_DISABLE=1 terraform fmt -check -no-color - < environments/dev/backend.hcl.example
CHECKPOINT_DISABLE=1 terraform -chdir=environments/dev init -backend=false -lockfile=readonly
CHECKPOINT_DISABLE=1 terraform -chdir=environments/dev validate -no-color
CHECKPOINT_DISABLE=1 python3 environments/dev/tests/check_wiring.py
```

The input suite uses `terraform.tfvars.example` and replaces the child modules to exercise root variable validation. The wiring suite plans the actual dev modules with a mocked Google provider and synthetic values. The runner checks each child resource's project, applicable region, and cross-module references in that plan. Both suites use plan mode and run without GCP credentials.

The bootstrap suite runs with an isolated executable search path and a `gcloud` stub that rejects unexpected calls. Its fixtures cover argument validation, the shared backend example, dry runs, creation, verified reuse, and failure paths.

## 📜 Architecture Decision Records (ADRs)

- [ADR-0001 — Use GCS Backend for Remote State](docs/adr/0001-use-gcs-backend.md)
