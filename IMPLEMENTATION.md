# KYC UI Implementation Summary

## Overview

This repository is a hybrid system for KYC (Know Your Customer) processing built around:

- a **Rust AWS Lambda UI application** in `kyc-ui-lambda/`
- several **Python-based AgentCore agents** in `agent_code/`
- **Terraform infrastructure** in `terraform/`

The current primary application is the Rust Lambda app. The `app/` directory contains an earlier Python UI prototype and is no longer the main runtime.

At a high level, the system collects applicant and property information, invokes multiple AgentCore agents, and renders results back to the user through the Rust UI.

## Current Architecture

### Main Runtime
The main application lives in:

- `kyc-ui-lambda/`

It is responsible for:

- serving the UI
- accepting form submissions and file uploads
- invoking deployed AgentCore runtimes
- formatting agent results for display
- maintaining in-memory request state during processing

### Agent Implementations
The deployed agents live under:

- `agent_code/kyc_agent`
- `agent_code/doc_extraction_agent`
- `agent_code/property_research_agent`
- `agent_code/consolidation_agent`
- `agent_code/kyc_tools`

These are Python-based components used for agent logic, local testing, packaging, and deployment.

### Infrastructure
Infrastructure is defined in:

- `terraform/`

Terraform provisions the AgentCore runtimes and supporting resources, and exposes runtime ARNs and URLs through outputs used by local setup and deployment workflows.

## Key Implementation Areas

### 1. Terraform Outputs and Infrastructure Wiring

**Directory:** `terraform/`

Terraform outputs now expose the runtime identifiers needed by the UI and setup flow, including:

- `kyc_agent_runtime_arn`
- `doc_extraction_agent_runtime_arn`
- `property_research_agent_runtime_arn`
- `consolidation_agent_runtime_arn`

Additional outputs also exist for runtime URLs and UI deployment resources.

These values are consumed locally through the generated `.env` file produced by `make setup`.

## 2. Rust Lambda UI Application

**Directory:** `kyc-ui-lambda/`

This is the primary application runtime.

### Main files

- `kyc-ui-lambda/src/main.rs`
  - bootstraps AWS SDK clients
  - loads environment variables
  - initializes templates
  - constructs the Axum router
  - runs either in Lambda mode or local server mode

- `kyc-ui-lambda/src/routes.rs`
  - defines the HTTP routes
  - handles multipart form submission
  - spawns background processing
  - streams updates to the client using SSE events

- `kyc-ui-lambda/src/processing.rs`
  - orchestrates the application workflow
  - emits placeholder/loading stages immediately
  - runs KYC, document extraction, and property research in parallel
  - invokes the consolidation agent after the first three complete
  - stores progress and final stages in shared request state

- `kyc-ui-lambda/src/agents.rs`
  - contains the runtime invocation helpers for all agents
  - invokes Bedrock AgentCore using the Rust AWS SDK
  - handles polling for the property research agent when the agent returns `BUSY`

- `kyc-ui-lambda/src/formatter.rs`
  - formats agent output into HTML for display
  - renders markdown-like text for KYC and consolidation output
  - renders tables for extracted document data and property data
  - fetches and embeds S3-hosted replay artifacts for property research results when available

- `kyc-ui-lambda/src/pdf.rs`
  - base64-encodes uploaded PDF bytes
  - passes the encoded PDF to the document extraction agent
  - the agent handles PDF splitting/rendering internally

- `kyc-ui-lambda/src/models.rs`
  - defines request-processing models such as `ProcessingStage`, `RequestStatus`, and `RequestState`

- `kyc-ui-lambda/src/state.rs`
  - provides a simple in-memory state manager keyed by request ID
  - tracks progress and results while a request is in flight

## 3. Agent Invocation Flow

The application currently uses **four agents**:

1. **KYC Agent**
   - gathers applicant background information

2. **Document Extraction Agent**
   - processes uploaded PDFs and extracts structured data

3. **Property Research Agent**
   - researches property information and may return replay/code artifacts

4. **Consolidation Agent**
   - combines the outputs of the first three agents into a final analysis and recommendation

### Invocation pattern

The Rust UI invokes AgentCore runtimes using the AWS Rust SDK.

General invocation flow:

1. Build a JSON payload
2. Call `invoke_agent_runtime`
3. Parse the JSON response
4. Format the results for UI display

The property research agent uses a slightly different pattern:

1. Submit an initial request with address and bucket name
2. If the response is `BUSY`, poll using the returned `task_id`
3. Continue until completion, failure, or timeout

## 4. Request Processing Flow

### End-to-end request flow

1. User submits applicant info, property address, and optional supporting PDFs
2. The Rust route handler parses multipart form data
3. A request ID is created and request state is initialized
4. The app immediately emits loading stages for all agents
5. Three agents are run in parallel:
   - KYC
   - document extraction
   - property research
6. As each result completes, formatted HTML stages are pushed into request state
7. After those three complete, the consolidation agent is invoked
8. Final rendered output is streamed back to the client through SSE events
9. Request state is marked complete

## 5. Document Handling

### Current behavior
Uploaded PDF files are accepted by the Rust UI and passed to the document extraction agent as base64-encoded PDF content.

This is an important change from the earlier Python prototype:

- the old Python UI attempted to split PDF pages locally
- the current Rust app delegates PDF splitting/rendering to the document extraction agent

That means the Rust runtime does **not** perform per-page PDF rendering itself.

## 6. Environment Configuration

The app expects environment variables such as:

- `KYC_AGENT_ARN`
- `DOC_EXTRACTION_AGENT_ARN`
- `PROPERTY_RESEARCH_AGENT_ARN`
- `CONSOLIDATION_AGENT_ARN`
- `S3_BUCKET_NAME`

These are generated locally via:

```sh
make setup
```

`make setup` reads Terraform outputs and writes a local `.env` file at the repository root.

When running locally, the Rust app loads that `.env` file automatically.

## 7. Local Development Workflow

The repository supports two major local workflows:

### Rust UI workflow
Used for the main application:

```sh
make build-ui
make watch-ui
```

### Python environment workflow
Used for Python agent development and local testing:

```sh
make install
```

The Python virtual environment is still needed because the agents are implemented in Python, even though the main UI runtime is Rust.

## 8. Error Handling

The current implementation includes several layers of resilience:

- required form fields are validated before processing starts
- non-PDF uploads are skipped by the document extraction flow
- agent-specific errors are captured and rendered as error stages
- property research polling times out after a fixed wait period
- request state records completion and error conditions for SSE consumers

If an individual agent fails, the request can still continue and produce partial output for the other completed agents.

## 9. Historical Note on the Python UI

The repository still contains:

- `app/`

This directory was an earlier Python UI attempt and includes:

- route handlers
- state management
- formatting logic
- agent client code

It is no longer the primary application path. It remains useful as historical reference and possibly for experimentation, but the active UI implementation is the Rust Lambda app in `kyc-ui-lambda/`.

## Files and Directories of Interest

### Main application
- `kyc-ui-lambda/src/main.rs`
- `kyc-ui-lambda/src/routes.rs`
- `kyc-ui-lambda/src/processing.rs`
- `kyc-ui-lambda/src/agents.rs`
- `kyc-ui-lambda/src/formatter.rs`
- `kyc-ui-lambda/src/pdf.rs`
- `kyc-ui-lambda/src/models.rs`
- `kyc-ui-lambda/src/state.rs`

### Agent implementations
- `agent_code/kyc_agent/`
- `agent_code/doc_extraction_agent/`
- `agent_code/property_research_agent/`
- `agent_code/consolidation_agent/`
- `agent_code/kyc_tools/`

### Infrastructure and setup
- `terraform/`
- `Makefile`
- `SETUP.md`
- `README.md`

## Testing Notes

The current repository structure supports:

- local Rust UI execution
- local Python dependency installation for agent work
- Terraform-based environment generation
- deployed AgentCore runtime invocation

Older references to a standalone `test_agents.py` script are no longer accurate and should not be used as the primary testing path unless such a script is reintroduced.

## Summary

The current implementation is best understood as:

- **Rust for the main UI/runtime**
- **Python for agents**
- **Terraform for deployment and configuration**
- **AgentCore runtimes for KYC, document extraction, property research, and consolidation**

This replaces the earlier Python UI prototype as the main application path while preserving Python as an essential part of the overall system.