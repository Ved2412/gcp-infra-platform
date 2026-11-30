module "networking" {
  source     = "../../modules/networking"
  project_id = var.project_id
  region     = var.region
  vpc_name   = var.vpc_name
}

module "iam" {
  source     = "../../modules/iam"
  project_id = var.project_id
  env        = var.environment
}

module "gke" {
  source                    = "../../modules/gke"
  project_id                = var.project_id
  env                       = var.environment
  region                    = var.region
  network_id                = module.networking.vpc_id
  subnetwork_id             = module.networking.subnet_id
  gke_service_account_email = module.iam.gke_service_account_email

  # Wait for the IAM grants as well as the service account.
  depends_on = [module.iam]
}
