terraform {
  backend "gcs" {
    bucket = "nexus-dev-platform-01-tf-state" # MUST match the bucket name from bootstrap.sh
    prefix = "terraform/state/dev"             # Path inside the bucket
  }
}