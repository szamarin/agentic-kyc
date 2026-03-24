# KYC UI - Rust Lambda UI with Agent Integration

Rust-based AWS Lambda UI for KYC (Know Your Customer) processing using AWS Bedrock AgentCore.

The primary application lives in `kyc-ui-lambda/`. The `app/` directory is an earlier Python prototype and is not the main runtime.

## Architecture

The application invokes three AI agents in parallel to process mortgage applications:

1. **KYC Agent** - Gathers customer background (credit, employment, sanctions checks)
2. **Document Extraction Agent** - Extracts structured data from uploaded documents (ID, W2, bank statements)
3. **Property Research Agent** - Researches property details from Clark County, NV records

Results stream to the UI in real-time via Server-Sent Events (SSE).

## Prerequisites

- Rust
- [Cargo Lambda](https://www.cargo-lambda.info/guide/installation.html)
- AWS account with Bedrock AgentCore access
- Terraform (for infrastructure deployment)

## Quick Start

### 1. Deploy Agents

```bash
cd terraform
terraform init
terraform apply
```

### 2. Configure Environment

Use the setup workflow described in [SETUP.md](SETUP.md).

The recommended command is:

```bash
make setup
```

### 3. Build the Lambda UI

```bash
make build-ui
```

### 4. Run the Rust app locally

```bash
make watch-ui
```

This starts the Rust Lambda application locally for development.

## Testing

### Test Agent Invocations

```bash
# Set environment variables (or source .env)
export AWS_REGION=us-east-1
export KYC_AGENT_ARN=<arn>
export PROPERTY_RESEARCH_AGENT_ARN=<arn>

# Run test script
python test_agents.py
```

### Test Full Application

1. Start the Rust Lambda app locally: `make watch-ui`
2. Open the locally exposed endpoint for the Lambda runtime
3. Fill in the form with applicant and property information
4. Upload PDF documents if needed
5. Submit and watch agents process in real-time

## Project Structure

```
kyc-ui/
├── kyc-ui-lambda/                  # Main Rust Lambda application
│   ├── src/
│   │   ├── main.rs                 # Lambda entrypoint
│   │   ├── routes.rs               # HTTP routing
│   │   ├── processing.rs           # Orchestration for agent execution
│   │   ├── agents.rs               # Agent invocation logic
│   │   ├── pdf.rs                  # PDF processing
│   │   ├── formatter.rs            # Report formatting
│   │   ├── models.rs               # Shared models
│   │   ├── state.rs                # Application state
│   │   └── generic_handler.rs      # Generic Lambda handler support
│   ├── templates/                  # HTML templates
│   ├── assets/                     # Static assets
│   ├── Cargo.toml                  # Rust package manifest
│   └── README.md                   # Rust Lambda project notes
├── terraform/                      # Infrastructure as code
├── agent_code/                     # Agent implementations
├── app/                            # Earlier Python prototype, not main app
├── .env.example                    # Environment variable template
├── Makefile                        # Build and setup commands
├── setup.sh                        # Wrapper for make setup
└── typst_templates/                # Sample and generated document templates
```

## How It Works

### Request Flow

1. **User submits form** → The Rust Lambda UI receives applicant info and optional PDFs
2. **Processing begins** → Three agents are invoked in parallel
3. **Agents process**:
   - KYC Agent: Streams text responses about applicant background
   - Doc Extraction: Splits PDF into pages and extracts structured data
   - Property Research: Polls for property research results
4. **Results accumulate** → Shared application state is updated as agents complete
5. **UI updates** → Status and results are rendered back to the user

### Agent Invocation

The main application invokes AWS Bedrock AgentCore runtimes from the Rust Lambda app in `kyc-ui-lambda/`.

The Python `app/` directory contains an earlier prototype and should not be treated as the primary implementation.

### PDF Processing

1. User uploads PDF via multipart form
2. `pdfplumber` extracts each page as PIL Image
3. Each page converted to base64-encoded PNG
4. Each page sent to doc extraction agent separately
5. Results aggregated and formatted as HTML

## Development

### Available Commands

```bash
make setup        # Generate .env from Terraform outputs
make build-ui     # Build the Rust Lambda UI artifact
make watch-ui     # Run the Rust Lambda app locally
make deploy       # Build and apply Terraform changes
make clean        # Remove the Python virtual environment, if created
```

### Adding New Agents

1. Deploy agent via terraform (add to `terraform/main.tf`)
2. Add agent ARN output to `terraform/outputs.tf`
3. Add environment variable to `.env.example`
4. Create invocation method in `app/services/agent_client.py`
5. Add processing method in `app/services/processing_client.py`
6. Add formatter in `app/services/report_formatter.py`

## Troubleshooting

### "KYC_AGENT_ARN not set"

Ensure `.env` file exists and contains terraform outputs. Run `make setup` to auto-generate.

### "Error invoking agent: AccessDeniedException"

Ensure your AWS credentials have permission to invoke bedrock-agentcore agents:

```json
{
  "Effect": "Allow",
  "Action": "bedrock-agentcore:InvokeAgentRuntime",
  "Resource": "*"
}
```

### Confusion about `app/` vs `kyc-ui-lambda/`

`kyc-ui-lambda/` is the main application. The `app/` directory is an earlier Python attempt and is not the primary runtime.

### PDF processing fails

Ensure uploaded file is valid PDF. Check logs for pdfplumber errors.

### Agents timeout

Property research agent has 300s timeout. Increase in `agent_client.py` if needed:

```python
await self.agent_client.invoke_property_research_agent(address, max_wait=600)
```

## Production Deployment

For production deployment:

1. Use proper secret management (AWS Secrets Manager) for agent ARNs
2. Add authentication/authorization to FastAPI routes
3. Use persistent storage instead of in-memory state manager
4. Add rate limiting and request validation
5. Configure CORS properly
6. Use production ASGI server (gunicorn + uvicorn workers)
7. Set up CloudWatch logging and monitoring
8. Add retry logic for agent invocations

## Documentation

- [SETUP.md](SETUP.md) - Local setup, environment generation, and common commands
- [IMPLEMENTATION.md](IMPLEMENTATION.md) - Implementation details and architecture
- [kyc-ui-lambda/README.md](kyc-ui-lambda/README.md) - Rust Lambda-specific notes
- [Agent Code](agent_code/) - Individual agent implementations

## License

See LICENSE file for details.
