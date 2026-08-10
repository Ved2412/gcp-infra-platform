terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0" # We pin to v5+ for modern GCP features
    }
  }
}

provider "google" {
  project = "nexus-dev-platform-01" # Replace with your GCP Project ID
  region  = "us-central1"
}