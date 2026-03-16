# KYC UI - SSR Application with Agent Integration

FastAPI + HTMX application for KYC (Know Your Customer) processing using AWS Bedrock AgentCore.

## Architecture

The application invokes three AI agents in parallel to process mortgage applications:

1. **KYC Agent** - Gathers customer background (credit, employment, sanctions checks)
2. **Document Extraction Agent** - Extracts structured data from uploaded documents (ID, W2, bank statements)
3. **Property Research Agent** - Researches property details from Clark County, NV records

Results stream to the UI in real-time via Server-Sent Events (SSE).

## Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) package manager
- AWS account with Bedrock AgentCore access
- Terraform (for agent deployment)

## Quick Start

### 1. Deploy Agents

```bash
cd terraform
terraform init
terraform apply
```

### 2. Configure Environment

Run the setup script to automatically extract terraform outputs:

```bash
./setup.sh
```

Or manually create `.env` file:

```bash
cp .env.example .env
# Edit .env with terraform output values
```

### 3. Install Dependencies

```bash
make install
```

### 4. Run Development Server

```bash
make dev
```

Open `http://127.0.0.1:8000`

## Manual Configuration

If the setup script doesn't work, manually configure environment variables:

```bash
# Get terraform outputs
cd terraform
terraform output

# Create .env file
cat > .env << EOF
AWS_REGION=us-east-1
KYC_AGENT_ARN=<kyc_agent_runtime_arn from output>
DOC_EXTRACTION_AGENT_ARN=<doc_extraction_agent_runtime_arn from output>
PROPERTY_RESEARCH_AGENT_ARN=<property_research_agent_runtime_arn from output>
S3_BUCKET_NAME=<bucket name from terraform>
EOF
```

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

1. Start dev server: `make dev`
2. Open browser to `http://127.0.0.1:8000`
3. Fill in form:
   - Applicant Name: "John Doe"
   - Work Address: "123 Main St, Las Vegas, NV"
   - Property Address: "2928 Coast Line Ct, Las Vegas, NV 89117"
   - Upload PDF documents (optional)
4. Submit and watch agents process in real-time

## Project Structure

```
kyc-ui/
├── app/
│   ├── models/
│   │   └── schemas.py              # Data models (AgentStatus, ProcessingStage)
│   ├── routes/
│   │   ├── application.py          # Main routes (form, submit, results)
│   │   └── events.py               # SSE streaming endpoint
│   ├── services/
│   │   ├── agent_client.py         # Agent invocation logic (boto3)
│   │   ├── pdf_processor.py        # PDF to image conversion
│   │   ├── processing_client.py    # Orchestrates parallel agent execution
│   │   ├── report_formatter.py     # JSON to HTML conversion
│   │   └── state_manager.py        # In-memory state management
│   ├── templates/                  # Jinja2 templates
│   └── main.py                     # FastAPI app
├── terraform/                      # Infrastructure as code
├── agent_code/                     # Agent implementations
├── .env.example                    # Environment variable template
├── requirements.txt                # Python dependencies
├── Makefile                        # Build commands
├── setup.sh                        # Automated setup script
└── test_agents.py                  # Agent test script
```

## How It Works

### Request Flow

1. **User submits form** → FastAPI receives applicant info + optional PDFs
2. **Background task spawned** → Three agents invoked in parallel via `asyncio.create_task()`
3. **Agents process**:
   - KYC Agent: Streams text responses about applicant background
   - Doc Extraction: Splits PDF into pages, extracts data from each page
   - Property Research: Async task with polling, scrapes Clark County website
4. **Results accumulate** → State manager stores results as agents complete
5. **SSE streams updates** → Frontend receives real-time updates
6. **UI updates** → Spinner → Checkmark for each agent, results displayed

### Agent Invocation

All agents use AWS Bedrock AgentCore runtime API via boto3:

```python
client = boto3.client("bedrock-agentcore", region_name=region)

response = client.invoke_agent_runtime(
    agentRuntimeArn=agent_arn,
    runtimeSessionId=session_id,
    payload=json.dumps(payload),
    qualifier="DEFAULT",
    runtimeUserId=user_id,
)
```

### PDF Processing

1. User uploads PDF via multipart form
2. `pdfplumber` extracts each page as PIL Image
3. Each page converted to base64-encoded PNG
4. Each page sent to doc extraction agent separately
5. Results aggregated and formatted as HTML

## Development

### Available Commands

```bash
make install    # Install dependencies
make dev        # Run dev server with hot reload
make clean      # Remove virtual environment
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

Ensure `.env` file exists and contains terraform outputs. Run `./setup.sh` to auto-generate.

### "Error invoking agent: AccessDeniedException"

Ensure your AWS credentials have permission to invoke bedrock-agentcore agents:

```json
{
  "Effect": "Allow",
  "Action": "bedrock-agentcore:InvokeAgentRuntime",
  "Resource": "*"
}
```

### "No module named 'app'"

Run from project root directory, not from `app/` subdirectory.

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

- [SETUP.md](SETUP.md) - Detailed setup instructions
- [IMPLEMENTATION.md](IMPLEMENTATION.md) - Implementation details and architecture
- [Agent Code](agent_code/) - Individual agent implementations

## License

See LICENSE file for details.
