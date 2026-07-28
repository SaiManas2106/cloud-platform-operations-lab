output "ecr_repository_url" {
  description = "Repository URL used by the delivery pipeline to publish the container image."
  value       = aws_ecr_repository.platform_api.repository_url
}

output "cloudwatch_log_group" {
  description = "Central log-group name for the platform API."
  value       = aws_cloudwatch_log_group.platform_api.name
}

output "workload_role_arn" {
  description = "Workload role created when EKS OIDC inputs are configured."
  value       = try(aws_iam_role.workload[0].arn, null)
}
