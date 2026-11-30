variable "project_name" {
  description = "Project name"
  type        = string
  default     = "sentinel"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "staging"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "t3.medium"
}

variable "root_volume_size" {
  description = "Root EBS volume size in GiB"
  type        = number
  default     = 20
}

variable "ssh_public_key_path" {
  description = "Path to the SSH public key"
  type        = string
  default     = "~/.ssh/sentinel_ed25519.pub"
}

variable "allowed_ssh_cidr" {
  description = "Trusted public IPv4 address for SSH access"
  type        = string

  validation {
    condition = (
      can(cidrnetmask(var.allowed_ssh_cidr)) &&
      endswith(var.allowed_ssh_cidr, "/32")
    )
    error_message = "Provide a single trusted IPv4 address with /32."
  }
}
