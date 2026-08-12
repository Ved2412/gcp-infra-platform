# GCP Infrastructure Automation Platform

This repository serves as the single source of truth for provisioning and managing foundational Google Cloud Platform (GCP) infrastructure. It is designed using a modular, environment-agnostic approach to ensure parity across dev, staging, and prod environments.

## 🧠 Design Philosophy

- **Infrastructure as Code (IaC) First:** No infrastructure is provisioned via the GCP Console. All resources are defined in Terraform and reviewed via Pull Requests.
- **Module Isolation:** Resources are grouped into logical modules (e.g., `networking`, `gke`, `iam`) with strict inputs and outputs. This allows independent versioning and testing.
- **Environment Parity:** Environments are composed of the same modules; only the `tfvars` (instance size, count, strictness) change between dev and prod.
- **Security by Default:** Private GKE clusters, Workload Identity, and uniform bucket-level access are default, not afterthoughts.

## 📁 Repository Structure

- `environments/`: Root configuration files for each specific environment (dev, staging, prod).
- `modules/`: Reusable, version-controlled Terraform modules.
- `docs/adr/`: Architecture Decision Records explaining why specific technical choices were made.
- `scripts/`: Utility scripts for bootstrap and operations.

## 🚀 Getting Started

*(Note: Detailed setup instructions will be added as the platform is developed. To bootstrap the remote state backend, refer to the `scripts/bootstrap.sh` script).*

## 📜 Architecture Decision Records (ADRs)

We use ADRs to document our engineering decisions.
- **ADR-0001:** Use GCS Backend for Remote State
