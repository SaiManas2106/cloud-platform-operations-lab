variable "aws_region" {
  description = "AWS region for platform primitives."
  type        = string
  default     = "eu-central-1"
}

variable "name_prefix" {
  description = "Prefix applied to platform resources."
  type        = string
  default     = "platform-operations"
}

variable "environment" {
  description = "Environment tag used for ownership and cost allocation."
  type        = string
  default     = "development"
}

variable "eks_oidc_provider_arn" {
  description = "Optional EKS OIDC provider ARN for workload identity."
  type        = string
  default     = null
}

variable "eks_oidc_issuer_hostpath" {
  description = "Optional OIDC issuer host and path without https prefix."
  type        = string
  default     = null
}

variable "service_account_namespace" {
  description = "Namespace used by the Kubernetes service account."
  type        = string
  default     = "default"
}

variable "service_account_name" {
  description = "Kubernetes service account name for the workload."
  type        = string
  default     = "platform-operations-api"
}
