# KYC UI - Agent Integration Setup

## Prerequisites

1. Deploy agents using Terraform:
```bash
cd terraform
terraform init
terraform apply
```

2. Get agent ARNs from Terraform outputs:
```bash
terraform output
```

## Configuration

1. Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

2. Update `.env` with your Terraform outputs:
```bash
AWS_REGION=us-east-1
KYC_AGENT_ARN=<kyc_agent_runtime_arn from terraform output>
DOC_EXTRACTION_AGENT_ARN=<doc_extraction_agent_runtime_arn from terraform output>
PROPERTY_RESEARCH_AGENT_ARN=<property_research_agent_runtime_arn from terraform output>
S3_BUCKET_NAME=<bucket name from terraform>
```

## Installation

```bash
make install
```

## Run

```bash
make dev
```

Open `http://127.0.0.1:8000`

## How It Works

The application invokes three agents in parallel:

1. **KYC Agent** - Gathers customer background information (credit, employment, sanctions)
2. **Document Extraction Agent** - Extracts data from uploaded PDFs (ID, W2, bank statements)
3. **Property Research Agent** - Researches property details from Clark County records

Each agent runs independently and reports progress via Server-Sent Events (SSE).
