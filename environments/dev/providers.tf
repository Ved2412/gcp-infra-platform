terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0" # We pin to v5+ for modern GCP features
    }
  }
}

provider "google" {
  project = "nexus-platform-505300"
  region  = "us-central1"
}