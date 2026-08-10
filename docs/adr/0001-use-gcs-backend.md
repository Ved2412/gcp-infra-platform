ADR-0001: Use GCS Backend for Remote State
Status
Accepted

Context
Terraform stores the state of your infrastructure locally by default. In a team environment where multiple engineers (or CI/CD pipelines) might run terraform apply concurrently, local state leads to:

State file conflicts and drift.
Inability to collaborate effectively.
Risk of exposing sensitive data if the local state file is accidentally committed to Git.
We need a remote state management solution that provides locking, encryption, and high availability.

Decision
We will use Google Cloud Storage (GCS) as the backend for Terraform state.

Specifically:

A dedicated GCS bucket will be created per environment (e.g., nexus-tfstate-dev).
Object Versioning will be enabled on the bucket to recover from accidental state corruption.
A Cloud KMS key will be used to encrypt the state file at rest (CMEK).
State locking will be handled automatically by GCS's object locking mechanism.
Consequences
Positive:

Enables safe, concurrent Terraform executions across the platform team.
Centralizes state management, making it accessible to CI/CD pipelines (GitHub Actions).
Provides an audit trail via GCS bucket logs.
Negative:

Requires an initial "bootstrap" process. The GCS bucket itself cannot be created by Terraform if Terraform needs the bucket to store its state. We must use a bootstrap script (scripts/bootstrap.sh) using gcloud CLI to create the initial bucket.
