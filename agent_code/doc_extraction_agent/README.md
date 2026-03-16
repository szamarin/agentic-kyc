# Document Extraction Agent

A document classification and extraction agent using AWS Bedrock AgentCore and BAML.

## Features

- Classifies documents into: W2Form, PayStub, DriverLicense, or Unknown
- Extracts structured data from classified documents
- Uses AWS Bedrock Nova 2 Lite for vision-based classification and extraction
- Deployed as a containerized HTTP service on AWS Bedrock AgentCore Runtime

## Usage

### Input Payload

```json
{
  "image": "<base64-encoded-image>"
}
```

or

```json
{
  "image_b64": "<base64-encoded-image>"
}
```

### Output

```json
{
  "document_type": "W2Form",
  "extracted_data": {
    "employer_name": "Acme Corp",
    "employee_name": "John Doe",
    "wages": 50000.0,
    ...
  }
}
```

For unknown documents:

```json
{
  "document_type": "Unknown",
  "extracted_data": null
}
```

## Local Testing

```bash
cd agent_code/doc_extraction_agent
python doc_extraction_test.py
```

## Deployment

The agent is deployed via Terraform:

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

The agent URL will be output as `doc_extraction_agent_runtime_url`.

## Architecture

- **BAML Client**: Handles LLM prompting and structured output parsing
- **Bedrock AgentCore**: Provides the runtime environment and HTTP endpoint
- **AWS Bedrock Nova 2 Lite**: Vision model for document understanding
- **Docker**: Containerization for consistent deployment
- **Terraform**: Infrastructure as code for AWS resources
