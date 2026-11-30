variable "project_id" {
  description = "Google Cloud project ID for the VPC, GKE cluster, and node service account."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.project_id))
    error_message = "The project ID must be 6 to 30 lowercase letters, digits, or hyphens, start with a letter, and end with a letter or digit."
  }
}

variable "region" {
  description = "Google Cloud region for the subnet, router, NAT, and GKE cluster."
  type        = string
  nullable    = false

  validation {
    condition     = can(regex("^[a-z]+-[a-z]+[0-9]+$", var.region))
    error_message = "The region must use a Google Cloud region format such as us-central1."
  }
}

variable "environment" {
  description = "Environment name used in the GKE and node service account names."
  type        = string
  nullable    = false

  validation {
    # Allow room for the prefix and suffix in nexus-<environment>-gke-cluster.
    condition     = can(regex("^[a-z]([a-z0-9-]{0,20}[a-z0-9])?$", var.environment))
    error_message = "The environment must be 1 to 22 lowercase letters, digits, or hyphens, start with a letter, and end with a letter or digit."
  }
}

variable "vpc_name" {
  description = "VPC network name and base name for its subnet, router, and NAT."
  type        = string
  nullable    = false

  validation {
    # Leave seven characters for the longest suffixes, -subnet and -router.
    condition     = can(regex("^[a-z]([a-z0-9-]{0,54}[a-z0-9])?$", var.vpc_name))
    error_message = "The VPC name must be 1 to 56 lowercase letters, digits, or hyphens, start with a letter, and end with a letter or digit."
  }
}
