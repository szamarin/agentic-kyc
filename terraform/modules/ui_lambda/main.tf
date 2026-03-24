data "aws_caller_identity" "current" {}

# --- IAM Role ---
resource "aws_iam_role" "lambda" {
  name = "kyc-ui-lambda-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

resource "aws_iam_role_policy_attachment" "basic" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "bedrock" {
  name = "kyc-ui-bedrock-invoke"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "bedrock-agentcore:InvokeAgentRuntime",
        "bedrock-agentcore:InvokeAgentRuntimeForUser",
      ]
      Resource = "*"
    }]
  })
}

resource "aws_iam_role_policy" "s3_access" {
  name = "kyc-ui-s3-access"
  role = aws_iam_role.lambda.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "s3:GetObject"
      ]
      Resource = [
        "arn:aws:s3:::${var.s3_bucket_name}/*"
      ]
    }]
  })
}

# --- Build Rust Lambda binary ---
resource "null_resource" "build_ui_lambda" {
  triggers = {
    src_hash = sha1(join("", [for f in fileset("${path.module}/../../../kyc-ui-lambda/src", "**") : filesha1("${path.module}/../../../kyc-ui-lambda/src/${f}")]))
  }

  provisioner "local-exec" {
    command     = "cargo lambda build --arm64 --release --output-format zip"
    working_dir = "${path.module}/../../../kyc-ui-lambda"
  }
}

# --- Lambda ---
resource "aws_lambda_function" "ui" {
  depends_on       = [null_resource.build_ui_lambda]
  function_name    = "kyc-ui"
  role             = aws_iam_role.lambda.arn
  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)
  runtime          = "provided.al2023"
  handler          = "bootstrap"
  architectures    = ["arm64"]
  timeout          = 900
  memory_size      = 512

  environment {
    variables = {
      KYC_AGENT_ARN               = var.kyc_agent_arn
      DOC_EXTRACTION_AGENT_ARN    = var.doc_extraction_agent_arn
      PROPERTY_RESEARCH_AGENT_ARN = var.property_research_agent_arn
      CONSOLIDATION_AGENT_ARN     = var.consolidation_agent_arn
      S3_BUCKET_NAME              = var.s3_bucket_name
      RUST_LOG                    = "info"
    }
  }
}

resource "aws_lambda_function_url" "ui" {
  function_name      = aws_lambda_function.ui.function_name
  authorization_type = "AWS_IAM"
  invoke_mode        = "RESPONSE_STREAM"
}

# --- Static Assets S3 Bucket ---
resource "aws_s3_bucket" "static" {
  bucket_prefix = "kyc-ui-static-"
  force_destroy = true
}

resource "aws_s3_bucket_public_access_block" "static" {
  bucket                  = aws_s3_bucket.static.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Upload static assets
resource "aws_s3_object" "custom_css" {
  bucket       = aws_s3_bucket.static.id
  key          = "static/css/custom.css"
  source       = "${path.module}/../../../kyc-ui-lambda/assets/static/css/custom.css"
  content_type = "text/css"
  etag         = filemd5("${path.module}/../../../kyc-ui-lambda/assets/static/css/custom.css")
}

# --- CloudFront OAC for Lambda ---
resource "aws_cloudfront_origin_access_control" "lambda" {
  name                              = "kyc-ui-lambda-oac"
  origin_access_control_origin_type = "lambda"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

# --- CloudFront OAC for S3 ---
resource "aws_cloudfront_origin_access_control" "s3" {
  name                              = "kyc-ui-s3-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_s3_bucket_policy" "static" {
  bucket = aws_s3_bucket.static.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "cloudfront.amazonaws.com" }
      Action    = "s3:GetObject"
      Resource  = "${aws_s3_bucket.static.arn}/*"
      Condition = {
        StringEquals = {
          "AWS:SourceArn" = aws_cloudfront_distribution.ui.arn
        }
      }
    }]
  })
}

# --- CloudFront Distribution ---
locals {
  lambda_origin_id = "lambda-ui"
  s3_origin_id     = "s3-static"
  # Strip https:// and trailing slash from function URL
  lambda_domain = replace(replace(aws_lambda_function_url.ui.function_url, "https://", ""), "/", "")
}

resource "aws_cloudfront_distribution" "ui" {
  enabled             = true
  default_root_object = ""
  price_class         = "PriceClass_100"

  # Lambda origin (default)
  origin {
    domain_name              = local.lambda_domain
    origin_id                = local.lambda_origin_id
    origin_access_control_id = aws_cloudfront_origin_access_control.lambda.id

    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "https-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  # S3 origin (static assets)
  origin {
    domain_name              = aws_s3_bucket.static.bucket_regional_domain_name
    origin_id                = local.s3_origin_id
    origin_access_control_id = aws_cloudfront_origin_access_control.s3.id
  }

  # /static/* → S3
  ordered_cache_behavior {
    path_pattern           = "/static/*"
    target_origin_id       = local.s3_origin_id
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    cache_policy_id        = "658327ea-f89d-4fab-a63d-7e88639e58f6" # CachingOptimized
    compress               = true
  }

  # /* → Lambda (no caching, forward all headers/body)
  default_cache_behavior {
    target_origin_id       = local.lambda_origin_id
    viewer_protocol_policy = "redirect-to-https"
    allowed_methods        = ["DELETE", "GET", "HEAD", "OPTIONS", "PATCH", "POST", "PUT"]
    cached_methods         = ["GET", "HEAD"]
    cache_policy_id        = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad" # CachingDisabled
    compress               = true
  }

  restrictions {
    geo_restriction { restriction_type = "none" }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }
}

# Grant CloudFront permission to invoke the Lambda URL
resource "aws_lambda_permission" "cloudfront" {
  statement_id  = "AllowCloudFrontServicePrincipal"
  action        = "lambda:InvokeFunctionUrl"
  function_name = aws_lambda_function.ui.function_name
  principal     = "cloudfront.amazonaws.com"
  source_arn    = aws_cloudfront_distribution.ui.arn
}
