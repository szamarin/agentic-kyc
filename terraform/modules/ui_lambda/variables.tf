variable "kyc_agent_arn" { type = string }
variable "doc_extraction_agent_arn" { type = string }
variable "property_research_agent_arn" { type = string }
variable "consolidation_agent_arn" { type = string }
variable "s3_bucket_name" { type = string }
variable "aws_region" { type = string }
variable "lambda_zip_path" {
  type        = string
  description = "Path to the cargo-lambda build zip (target/lambda/bootstrap/bootstrap.zip)"
}
