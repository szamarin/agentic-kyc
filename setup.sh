#!/bin/bash
# Quick setup script to extract terraform outputs and create .env file

set -e

echo "KYC UI - Agent Integration Setup"
echo "================================="
echo ""

# Check if terraform directory exists
if [ ! -d "terraform" ]; then
    echo "Error: terraform directory not found"
    echo "Please run this script from the kyc-ui root directory"
    exit 1
fi

# Check if terraform is initialized
if [ ! -d "terraform/.terraform" ]; then
    echo "Terraform not initialized. Running terraform init..."
    cd terraform
    terraform init
    cd ..
fi

echo "Fetching terraform outputs..."
cd terraform

# Get outputs
KYC_ARN=$(terraform output -raw kyc_agent_runtime_arn 2>/dev/null || echo "")
DOC_ARN=$(terraform output -raw doc_extraction_agent_runtime_arn 2>/dev/null || echo "")
PROP_ARN=$(terraform output -raw property_research_agent_runtime_arn 2>/dev/null || echo "")
REGION=$(terraform output -json | jq -r '.kyc_agent_runtime_arn.value' | cut -d: -f4 || echo "us-east-1")

cd ..

if [ -z "$KYC_ARN" ] || [ -z "$DOC_ARN" ] || [ -z "$PROP_ARN" ]; then
    echo ""
    echo "Error: Could not fetch terraform outputs"
    echo "Please ensure terraform has been applied successfully"
    echo ""
    echo "Run: cd terraform && terraform apply"
    exit 1
fi

# Create .env file
echo "Creating .env file..."
cat > .env << EOF
# AWS Configuration
AWS_REGION=$REGION

# Agent Runtime ARNs (from terraform outputs)
KYC_AGENT_ARN=$KYC_ARN
DOC_EXTRACTION_AGENT_ARN=$DOC_ARN
PROPERTY_RESEARCH_AGENT_ARN=$PROP_ARN

# S3 Bucket for Property Research Artifacts
S3_BUCKET_NAME=kyc-artifacts-$(echo $PROP_ARN | cut -d_ -f3 | cut -d- -f1)
EOF

echo ""
echo "✓ .env file created successfully!"
echo ""
echo "Configuration:"
echo "  Region: $REGION"
echo "  KYC Agent: ${KYC_ARN:0:50}..."
echo "  Doc Extraction Agent: ${DOC_ARN:0:50}..."
echo "  Property Research Agent: ${PROP_ARN:0:50}..."
echo ""
echo "Next steps:"
echo "  1. Install dependencies: make install"
echo "  2. Run dev server: make dev"
echo "  3. Open http://127.0.0.1:8000"
echo ""
