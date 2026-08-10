# 1. Create a dedicated Service Account for GKE Nodes
resource "google_service_account" "gke_sa" {
  account_id   = "gke-${var.env}-sa"
  display_name = "Service Account for GKE Nodes - ${var.env}"
  project      = var.project_id
}

# 2. Grant necessary roles for GKE nodes to function securely (Least Privilege)
# Role: Allows nodes to write logs to Cloud Logging
resource "google_project_iam_member" "gke_sa_log_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.gke_sa.email}"
}

# Role: Allows nodes to push metrics to Cloud Monitoring
resource "google_project_iam_member" "gke_sa_metric_writer" {
  project = var.project_id
  role    = "roles/monitoring.metricWriter"
  member  = "serviceAccount:${google_service_account.gke_sa.email}"
}

# Role: Allows nodes to pull images from Google Container Registry / Artifact Registry
resource "google_project_iam_member" "gke_sa_artifact_reader" {
  project = var.project_id
  role    = "roles/artifactregistry.reader"
  member  = "serviceAccount:${google_service_account.gke_sa.email}"
}