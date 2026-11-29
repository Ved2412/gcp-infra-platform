variable "project_id" {
  description = "The GCP project ID"
  type        = string
}

variable "env" {
  description = "Environment name (e.g., dev, prod)"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
}

variable "network_id" {
  description = "Self link of the VPC network"
  type        = string
}

variable "subnetwork_id" {
  description = "Self link of the subnetwork"
  type        = string
}

variable "gke_service_account_email" {
  description = "Email of the least-privilege service account for GKE nodes"
  type        = string
}