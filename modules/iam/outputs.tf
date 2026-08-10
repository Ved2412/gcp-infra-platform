output "gke_service_account_email" {
  description = "The email of the service account used by GKE nodes"
  value       = google_service_account.gke_sa.email
}