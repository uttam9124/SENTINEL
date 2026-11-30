provider "aws" {
  region  = "us-east-1"
  profile = "sentinel"

  default_tags {
    tags = {
      Project     = "SENTINEL"
      Environment = "staging"
      ManagedBy   = "Terraform"
      Purpose     = "DevOps-Portfolio"
    }
  }
}
