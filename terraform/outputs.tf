output "kyc_agent_runtime_url" {
  value = local.kyc_agent_url
}

output "kyc_agent_runtime_arn" {
  value = module.runtime_kyc_agent.agent_runtime_arn
}

output "kyc_tools_runtime_url" {
  value = local.kyc_tools_url
}

output "doc_extraction_agent_runtime_url" {
  value = local.doc_extraction_agent_url
}

output "doc_extraction_agent_runtime_arn" {
  value = module.runtime_doc_extraction_agent.agent_runtime_arn
}

output "property_research_agent_runtime_url" {
  value = local.property_research_agent_url
}

output "property_research_agent_runtime_arn" {
  value = module.runtime_property_research_agent.agent_runtime_arn
}

output "consolidation_agent_runtime_arn" {
  value = module.runtime_consolidation_agent.agent_runtime_arn
}

output "secrets_manager_secret_arn" {
  value = aws_secretsmanager_secret.client_creds.arn
}


output "ui_cloudfront_url" {
  value = module.ui_lambda.cloudfront_url
}
