.PHONY: venv install dev clean generate-pdfs build-ui deploy build-and-deploy watch-ui setup

VENV_DIR = .venv
UV = uv
TERRAFORM_DIR = terraform

venv:
	$(UV) venv $(VENV_DIR)

install: venv
	$(UV) pip install -r requirements.txt

dev:
	$(UV) run uvicorn app.main:app --reload

clean:
	rm -rf $(VENV_DIR)

generate-pdfs:
	typst compile typst_templates/render_consolidated.typ typst_templates/sample_documents.pdf
	typst compile typst_templates/render_consolidated.typ typst_templates/sample_documents-page-{n}.png

setup:
	@if [ ! -d "$(TERRAFORM_DIR)" ]; then \
		echo "Error: terraform directory not found"; \
		echo "Please run this from the kyc-ui root directory"; \
		exit 1; \
	fi
	@if [ ! -d "$(TERRAFORM_DIR)/.terraform" ]; then \
		echo "Terraform not initialized. Running terraform init..."; \
		cd $(TERRAFORM_DIR) && terraform init; \
	fi
	@echo "Fetching terraform outputs..."
	@cd $(TERRAFORM_DIR) && \
	KYC_ARN=$$(terraform output -raw kyc_agent_runtime_arn 2>/dev/null || echo ""); \
	DOC_ARN=$$(terraform output -raw doc_extraction_agent_runtime_arn 2>/dev/null || echo ""); \
	PROP_ARN=$$(terraform output -raw property_research_agent_runtime_arn 2>/dev/null || echo ""); \
	REGION=$$(python -c 'arn="$$KYC_ARN"; print(arn.split(":")[3] if arn else "us-east-1")'); \
	if [ -z "$$KYC_ARN" ] || [ -z "$$DOC_ARN" ] || [ -z "$$PROP_ARN" ]; then \
		echo ""; \
		echo "Error: Could not fetch terraform outputs"; \
		echo "Please ensure terraform has been applied successfully"; \
		echo ""; \
		echo "Run: cd terraform && terraform apply"; \
		exit 1; \
	fi; \
	S3_SUFFIX=$$(echo "$$PROP_ARN" | cut -d_ -f3 | cut -d- -f1); \
	printf '%s\n' \
		'# AWS Configuration' \
		"AWS_REGION=$$REGION" \
		'' \
		'# Agent Runtime ARNs (from terraform outputs)' \
		"KYC_AGENT_ARN=$$KYC_ARN" \
		"DOC_EXTRACTION_AGENT_ARN=$$DOC_ARN" \
		"PROPERTY_RESEARCH_AGENT_ARN=$$PROP_ARN" \
		'' \
		'# S3 Bucket for Property Research Artifacts' \
		"S3_BUCKET_NAME=kyc-artifacts-$$S3_SUFFIX" \
	> ../.env; \
	echo ""; \
	echo "✓ .env file created successfully!"; \
	echo ""; \
	echo "Configuration:"; \
	echo "  Region: $$REGION"; \
	echo "  KYC Agent: $$KYC_ARN..."; \
	echo "  Doc Extraction Agent: $$DOC_ARN..."; \
	echo "  Property Research Agent: $$PROP_ARN..."; \
	echo ""; \
	echo "Next steps:"; \
	echo "  1. Install dependencies: make install"; \
	echo "  2. Run dev server: make dev"; \
	echo "  3. Open http://127.0.0.1:8000"; \
	echo ""

# --- Rust UI Lambda ---

build-ui:
	cd kyc-ui-lambda && cargo lambda build --arm64 --release --output-format zip

watch-ui:
	cd kyc-ui-lambda && RUST_LOG=info cargo run

deploy: build-ui
	cd terraform && terraform apply -auto-approve

build-and-deploy: build-ui deploy
