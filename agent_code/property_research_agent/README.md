# Property Research Agent

A property research agent that uses AgentCore Browser and Code Interpreter to gather property information from Clark County, Nevada public records.

## Features

- Navigates Clark County property records website automatically
- Extracts structured property data (parcel ID, sizes, values, taxes, etc.)
- Generates browser session replay as animated GIF
- Stores executed code snippets for audit
- Uploads artifacts to S3 bucket
- Returns structured PropertyInfo JSON output

## Usage

### Input Payload

```json
{
  "address": "2928 Coast Line Ct, Las Vegas, NV 89117",
  "bucket_name": "optional-s3-bucket-name"
}
```

### Output

```json
{
  "property_info": {
    "address": "2928 Coast Line Ct, Las Vegas, NV 89117",
    "parcel_identifier": "123-45-678-901",
    "land_size_sqft": 5000,
    "building_size_sqft": 2500,
    "livable_area_sqft": 2200,
    "year_built": 2005,
    "construction_type": "Wood Frame",
    "roof_type": "Composition Shingle",
    "has_pool": true,
    "number_of_fireplaces": 1,
    "assessed_value": 350000.0,
    "taxable_value": 350000.0,
    "annual_property_tax": 1960.0
  },
  "replay_url": "s3://bucket-name/replays/20240309_143022/replay.gif",
  "code_url": "s3://bucket-name/code/20240309_143022/executed_code.py"
}
```

## Deployment

The agent is deployed via Terraform:

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

The agent URL will be output as `property_research_agent_runtime_url`.

## Architecture

- **AgentCore Browser**: Automates web navigation and interaction
- **AgentCore Code Interpreter**: Executes Python code for data extraction
- **Strands Agent**: Orchestrates browser and code interpreter tools
- **S3 Storage**: Stores replay GIFs and code artifacts
- **Bedrock AgentCore**: Provides runtime environment and HTTP endpoint
- **Docker**: Containerization for consistent deployment
- **Terraform**: Infrastructure as code for AWS resources

## S3 Artifacts

The agent stores two types of artifacts in S3:

1. **Browser Replay GIF**: `replays/{session_id}/replay.gif`
   - Animated GIF showing browser interactions
   - Useful for debugging and audit trails

2. **Executed Code**: `code/{session_id}/executed_code.py`
   - Python code executed during property research
   - Includes data extraction and calculation logic
