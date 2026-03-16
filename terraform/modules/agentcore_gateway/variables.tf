variable "gateway_name" {
  description = "Name of the Bedrock AgentCore Gateway"
  type        = string
}

variable "cognito_discovery_url" {
  description = "Cognito OpenID discovery URL"
  type        = string
}

variable "allowed_clients" {
  description = "List of allowed Cognito client IDs"
  type        = list(string)
}

variable "target_type" {
  description = "The type of target: LAMBDA or OPEN_API_SCHEMA"
  type        = string
  default     = "LAMBDA"

  validation {
    condition     = contains(["LAMBDA", "OPEN_API_SCHEMA"], var.target_type)
    error_message = "The target_type must be either LAMBDA or OPEN_API_SCHEMA."
  }
}

variable "target_lambda_arn" {
  description = "ARN of the target Lambda function (required if target_type is LAMBDA)"
  type        = string
  default     = null
}

variable "schema_bucket_id" {
  description = "ID of the S3 bucket containing the schema"
  type        = string
}

variable "schema_object_key" {
  description = "Key of the schema object in S3"
  type        = string
}

variable "interceptor_lambda_arn" {
  description = "ARN of the interceptor Lambda function (optional)"
  type        = string
  default     = null
}

variable "pass_request_headers" {
  description = "Whether to pass request headers to the interceptor Lambda"
  type        = bool
  default     = true
}

variable "allowed_request_headers" {
  description = "List of allowed request headers for the gateway target"
  type        = list(string)
  default     = ["X-Amzn-Bedrock-AgentCore-Runtime-Custom-Name", "X-Amzn-Bedrock-AgentCore-Runtime-Custom-Email"]
}

variable "api_key_secret_arn" {
  description = "ARN of the Secrets Manager secret containing the API key (used if target_type is OPEN_API_SCHEMA)"
  type        = string
  default     = null
}

variable "api_key_name" {
  description = "The name of the header or query parameter for the API key"
  type        = string
  default     = "x-api-key"
}

variable "api_key_location" {
  description = "Location of the API key: HEADER or QUERY_PARAMETER"
  type        = string
  default     = "HEADER"

  validation {
    condition     = contains(["HEADER", "QUERY_PARAMETER"], var.api_key_location)
    error_message = "The api_key_location must be either HEADER or QUERY_PARAMETER."
  }
}

variable "api_key_prefix" {
  description = "Optional prefix for the API key (e.g., 'Bearer ')"
  type        = string
  default     = ""
}
