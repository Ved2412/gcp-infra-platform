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