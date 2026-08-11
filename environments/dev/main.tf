module "networking" {
  source     = "../../modules/networking"
  project_id = "nexus-dev-platform-01" # Replace with your GCP Project ID
  vpc_name   = "nexus-dev-vpc"
}

module "iam" {
  source     = "../../modules/iam"
  project_id = "nexus-dev-platform-01" # Replace with your GCP Project ID
  env        = "dev"
}

module "gke" {
  source                      = "../../modules/gke"
  project_id                  = "nexus-dev-platform-01" # Replace with your GCP Project ID
  env                         = "dev"
  region                      = "us-central1"
  network_id                  = module.networking.vpc_id
  subnetwork_id               = module.networking.subnet_id
  gke_service_account_email   = module.iam.gke_service_account_email

  # We have to tell Terraform that GKE depends on IAM being ready first
  depends_on = [module.iam]
}