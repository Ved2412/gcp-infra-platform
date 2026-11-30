# ADR-0001 — Use GCS for Terraform state

## Status

Accepted. Task 003 implements the shared backend configuration and baseline bucket controls. CMEK and Data Access audit logging remain accepted requirements with implementation pending.

## Context

Terraform state can contain sensitive infrastructure data. The platform needs a common backend, concurrency control, encryption, and a recoverable history. The initial dev root and bootstrap script hardcoded different bucket names, and the resource project may differ from the state-owning project.

## Decision

- Use a dedicated GCS state bucket per environment. The partial backend and bootstrap read the same local `backend.hcl` for the bucket and prefix. The state project and region are explicit bootstrap inputs. The checked-in example contains placeholders.
- Enable uniform bucket-level access, enforce public access prevention, and enable object versioning. Verify ownership and these settings before reusing a bucket. Bucket retention policies and default event-based holds are incompatible with the bootstrap baseline because they can block lock object deletion.
- Use Terraform’s GCS backend locking. Terraform conditionally creates a separate lock object and uses its generation to release the lock safely. Keep state generations recoverable and use a reviewed backup and restore procedure. See the [Terraform GCS implementation](https://github.com/hashicorp/terraform/blob/main/internal/backend/remote-state/gcs/client.go).
- Require CMEK for state data at rest. Bootstrap does not provision a KMS key, grant key access to the Cloud Storage service agent, or set or verify a CMEK policy. An independently managed key and the state encryption configuration must be verified before claiming compliance. See the [Terraform GCS encryption guidance](https://developer.hashicorp.com/terraform/language/backend/gcs).
- Require Cloud Storage Data Access audit logs for state activity. Bootstrap does not configure project-level audit policy, log routing, or audit log retention. Admin Activity logs are enabled by default. Verifying state data read and write logging remains separate work. See the [Cloud Storage audit logging reference](https://docs.cloud.google.com/storage/docs/audit-logging).

## Consequences

Bootstrap uses a successful project-scoped bucket listing to detect absence, then verifies bucket metadata against the numeric project identity. Global name conflicts and API failures stop execution. The Google Cloud CLI enables versioning separately after a successful create. An incomplete bucket requires explicit review and remediation before reuse. Existing buckets are verified without updates.

Bucket access, encryption, and audit policy are managed separately from bootstrap. An approved migration requires an authoritative source, a protected backup, a verified destination, and a plan to stop and resume writers. The README records the operational procedure.
