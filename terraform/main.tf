locals {
  common_tags = {
    Project     = "cloud-platform-operations-lab"
    Environment = var.environment
    ManagedBy   = "terraform"
  }

  workload_identity_enabled = var.eks_oidc_provider_arn != null && var.eks_oidc_issuer_hostpath != null
}

resource "aws_ecr_repository" "platform_api" {
  name                 = "${var.name_prefix}-api"
  image_tag_mutability = "IMMUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }

  tags = local.common_tags
}

resource "aws_cloudwatch_log_group" "platform_api" {
  name              = "/platform/${var.name_prefix}/api"
  retention_in_days = 30
  tags              = local.common_tags
}

data "aws_iam_policy_document" "workload_assume_role" {
  count = local.workload_identity_enabled ? 1 : 0

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    effect  = "Allow"

    principals {
      type        = "Federated"
      identifiers = [var.eks_oidc_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "${var.eks_oidc_issuer_hostpath}:sub"
      values   = ["system:serviceaccount:${var.service_account_namespace}:${var.service_account_name}"]
    }
  }
}

resource "aws_iam_role" "workload" {
  count              = local.workload_identity_enabled ? 1 : 0
  name               = "${var.name_prefix}-workload"
  assume_role_policy = data.aws_iam_policy_document.workload_assume_role[0].json
  tags               = local.common_tags
}

data "aws_iam_policy_document" "workload_logging" {
  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = ["${aws_cloudwatch_log_group.platform_api.arn}:*"]
  }
}

resource "aws_iam_role_policy" "workload_logging" {
  count  = local.workload_identity_enabled ? 1 : 0
  name   = "${var.name_prefix}-logging"
  role   = aws_iam_role.workload[0].id
  policy = data.aws_iam_policy_document.workload_logging.json
}
