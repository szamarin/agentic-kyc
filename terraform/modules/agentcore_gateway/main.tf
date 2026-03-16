data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

resource "aws_iam_role" "gateway_role" {
  name = "${var.gateway_name}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Action = "sts:AssumeRole"
        Effect = "Allow"
        Principal = {
          Service = "bedrock-agentcore.amazonaws.com"
        }
      },
    ]
  })
}

locals {
  lambda_arns = compact([
    var.target_type == "LAMBDA" ? var.target_lambda_arn : null,
    var.interceptor_lambda_arn
  ])
  has_lambdas = length(local.lambda_arns) > 0
}

resource "aws_iam_role_policy" "gateway_permissions" {
  name = "${var.gateway_name}-permissions"
  role = aws_iam_role.gateway_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = concat(
      [
        {
          Action = [
            "s3:GetObject"
          ]
          Effect = "Allow"
          Resource = [
            "arn:aws:s3:::${var.schema_bucket_id}/*"
          ]
        },
        {
          Action = [
            "iam:PassRole",
            "iam:GetRole"
          ]
          Effect   = "Allow"
          Resource = aws_iam_role.gateway_role.arn
        }
      ],
      local.has_lambdas ? [
        {
          Action = [
            "lambda:InvokeFunction"
          ]
          Effect   = "Allow"
          Resource = local.lambda_arns
        }
      ] : [],
      var.target_type == "OPEN_API_SCHEMA" && var.api_key_secret_arn != null ? [
        {
          Action = [
            "secretsmanager:GetSecretValue"
          ]
          Effect   = "Allow"
          Resource = [var.api_key_secret_arn]
        }
      ] : []
    )
  })
}

resource "aws_bedrockagentcore_gateway" "this" {
  name        = var.gateway_name
  description = "Gateway for MCP communication"
  role_arn    = aws_iam_role.gateway_role.arn

  authorizer_type = "CUSTOM_JWT"
  authorizer_configuration {
    custom_jwt_authorizer {
      discovery_url   = var.cognito_discovery_url
      allowed_clients = var.allowed_clients
    }
  }

  dynamic "interceptor_configuration" {
    for_each = var.interceptor_lambda_arn != null ? [1] : []
    content {
      interception_points = ["REQUEST"]
      interceptor {
        lambda {
          arn = var.interceptor_lambda_arn
        }
      }
      input_configuration {
        pass_request_headers = var.pass_request_headers
      }
    }
  }

  protocol_type = "MCP"
  protocol_configuration {
    mcp {
      instructions       = "Gateway for handling MCP requests"
      search_type        = "SEMANTIC"
      supported_versions = ["2025-03-26", "2025-06-18"]
    }
  }
}

locals {
  # Build JSON objects dynamically to avoid Terraform type checking issues in conditionals
  mcp_target_configuration_json = var.target_type == "LAMBDA" ? jsonencode({
    Lambda = {
      LambdaArn = var.target_lambda_arn
      ToolSchema = {
        S3 = {
          Uri                  = "s3://${var.schema_bucket_id}/${var.schema_object_key}"
          BucketOwnerAccountId = data.aws_caller_identity.current.account_id
        }
      }
    }
    }) : jsonencode({
    OpenApiSchema = {
      S3 = {
        Uri                  = "s3://${var.schema_bucket_id}/${var.schema_object_key}"
        BucketOwnerAccountId = data.aws_caller_identity.current.account_id
      }
    }
  })

  credential_provider_configurations_json = var.target_type == "LAMBDA" ? jsonencode([
    { CredentialProviderType = "GATEWAY_IAM_ROLE" }
    ]) : jsonencode([
    {
      CredentialProviderType = "API_KEY"
      CredentialProvider = {
        ApiKeyCredentialProvider = {
          ProviderArn             = var.api_key_secret_arn
          CredentialParameterName = var.api_key_name
          CredentialLocation      = var.api_key_location
          CredentialPrefix        = var.api_key_prefix
        }
      }
    }
  ])
}

resource "aws_cloudformation_stack" "gateway_target" {
  name = "${var.gateway_name}-target-stack"

  template_body = jsonencode({
    AWSTemplateFormatVersion = "2010-09-09"
    Resources = {
      GatewayTarget = {
        Type = "AWS::BedrockAgentCore::GatewayTarget"
        Properties = {
          Name                             = "${var.gateway_name}-target"
          GatewayIdentifier                = aws_bedrockagentcore_gateway.this.gateway_id
          TargetConfiguration              = { Mcp = jsondecode(local.mcp_target_configuration_json) }
          CredentialProviderConfigurations = jsondecode(local.credential_provider_configurations_json)
          MetadataConfiguration = {
            AllowedRequestHeaders = var.allowed_request_headers
          }
        }
      }
    }
  })
}
