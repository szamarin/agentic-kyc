# KYC UI Setup Guide

This guide focuses on getting the Rust Lambda application running locally with the required Terraform outputs and environment configuration.

The primary application lives in `kyc-ui-lambda/`. The `app/` directory is an earlier Python prototype and is not the main runtime.

For architecture, application behavior, testing details, and project structure, see [README.md](README.md).

## Prerequisites

Before starting, make sure you have:

- Rust
- [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html)
- Terraform
- AWS credentials configured with access to Bedrock AgentCore resources

## 1. Deploy Infrastructure

From the repository root, deploy the required infrastructure and agents:

```bash
cd terraform
terraform init
terraform apply
cd ..
```

This creates the agent runtimes and other supporting infrastructure required by the app.

## 2. Generate Local Environment Configuration

From the repository root, run:

```bash
make setup
```

This command:

- ensures Terraform is initialized
- reads the Terraform outputs
- generates a local `.env` file in the project root

## 3. Build the Lambda UI

```bash
make build-ui
```

## 4. Run the Rust app locally

```bash
make watch-ui
```

This starts the Rust Lambda application locally for development.

## What `make setup` Creates

The generated `.env` file includes values like:

```bash
AWS_REGION=us-east-1
KYC_AGENT_ARN=<terraform output>
DOC_EXTRACTION_AGENT_ARN=<terraform output>
PROPERTY_RESEARCH_AGENT_ARN=<terraform output>
S3_BUCKET_NAME=<derived/generated value>
```

## Manual Environment Setup

If you prefer to configure the environment manually, copy the example file and fill in the values from Terraform:

```bash
cp .env.example .env
```

Then update `.env` with the appropriate Terraform outputs.

To inspect the outputs manually:

```bash
cd terraform
terraform output
cd ..
```

## Common Commands

```bash
make setup        # Generate .env from Terraform outputs
make build-ui     # Build the Rust UI Lambda artifact
make watch-ui     # Run the Rust Lambda app locally
make deploy       # Build and apply Terraform changes
make clean        # Remove the local Python virtual environment, if created
```

## Troubleshooting

### `.env` was not created

Make sure:

- you are running commands from the repository root
- `terraform apply` completed successfully
- the required Terraform outputs exist

Try:

```bash
cd terraform
terraform output
cd ..
make setup
```

### Missing agent ARN environment variables

If the app reports missing values such as `KYC_AGENT_ARN`, regenerate the environment file:

```bash
make setup
```

### AWS permission issues

If agent invocation fails with access errors, verify that your AWS credentials have permission to invoke the deployed Bedrock AgentCore runtimes.

## Notes

- `kyc-ui-lambda/` is the main application
- `app/` is an earlier Python prototype and is not the primary runtime
- `setup.sh` is only a compatibility wrapper around `make setup`
- `.env` is local configuration and should not be committed
- If setup behavior changes, `Makefile` is the primary source of truth