output "cloudfront_url" {
  value = "https://${aws_cloudfront_distribution.ui.domain_name}"
}

output "lambda_function_url" {
  value = aws_lambda_function_url.ui.function_url
}
