#!/bin/bash
# Bootstrap script to provision the initial GCS bucket for Terraform remote state.
# This script bridges the chicken-and-egg problem of IaC state management.

# Exit immediately if a command exits with a non-zero status
set -e

# ==========================================
# Configuration Variables
# ==========================================
# Replace these values with your actual GCP Project ID and desired region
PROJECT_ID="nexus-dev-platform-01" # Replace with your GCP Project ID
REGION="us-central1"
BUCKET_NAME="${PROJECT_ID}-tf-state"

# ==========================================
# Execution
# ==========================================
echo "======================================"
echo "Bootstrapping Terraform State Backend"
echo "======================================"
echo "Project ID:  $PROJECT_ID"
echo "Region:      $REGION"
echo "Bucket Name: $BUCKET_NAME"
echo "======================================"

# 1. Set the GCP Project
echo "Setting GCP project to $PROJECT_ID..."
gcloud config set project "$PROJECT_ID"

# 2. Create the GCS Bucket
# We check if it exists first to make the script idempotent (safe to run multiple times)
if gcloud storage buckets describe "gs://$BUCKET_NAME" --project="$PROJECT_ID" >/dev/null 2>&1; then
    echo "Bucket gs://$BUCKET_NAME already exists. Skipping creation."
else
    echo "Creating GCS bucket gs://$BUCKET_NAME..."
    gcloud storage buckets create "gs://$BUCKET_NAME" \
        --project="$PROJECT_ID" \
        --location="$REGION" \
        --uniform-bucket-level-access
    echo "Bucket created successfully."
fi

# 3. Enable Object Versioning
# This is critical for Terraform state so we can roll back if a state file gets corrupted.
echo "Enabling object versioning on gs://$BUCKET_NAME..."
gcloud storage buckets update "gs://$BUCKET_NAME" --versioning

echo "======================================"
echo "Bootstrap Complete!"
echo "Terraform can now use 'gs://$BUCKET_NAME' as a backend."
echo "======================================"