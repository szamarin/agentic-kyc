variable "aws_region" {
  description = "The AWS region to deploy resources in."
  type        = string
  default     = "us-east-1"
}

# variable "gateway_name" {
#   description = "The name of the Bedrock AgentCore Gateway."
#   type        = string
#   default     = "mcp-gateway"
# }

# variable "lambda_function_name" {
#   description = "The name of the Lambda function."
#   type        = string
#   default     = "mcp_gateway_lambda"
# }

variable "ui_lambda_zip_path" {
  description = "Path to the cargo-lambda build zip. Run 'make build-ui' first."
  type        = string
  default     = "../kyc-ui-lambda/target/lambda/bootstrap/bootstrap.zip"
}
