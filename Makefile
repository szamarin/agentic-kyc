.PHONY: \
	check-prereqs check-terraform check-uv check-typst check-cargo check-cargo-lambda \
	venv install dev clean generate-pdfs build-ui deploy build-and-deploy watch-ui setup

VENV_DIR = .venv
UV = uv
TERRAFORM_DIR = terraform

check-prereqs: check-terraform check-uv check-typst check-cargo check-cargo-lambda
	@echo ""
	@echo "✓ All required tools are available."
	@echo ""

check-terraform:
	@command -v terraform >/dev/null 2>&1 || { \
		echo ""; \
		echo "Error: terraform is not installed or not on PATH."; \
		echo "Install Terraform from: https://developer.hashicorp.com/terraform/install"; \
		echo ""; \
		exit 1; \
	}

check-uv:
	@command -v $(UV) >/dev/null 2>&1 || { \
		echo ""; \
		echo "Error: uv is not installed or not on PATH."; \
		echo "Install uv from: https://docs.astral.sh/uv/getting-started/installation/"; \
		echo ""; \
		exit 1; \
	}

check-typst:
	@command -v typst >/dev/null 2>&1 || { \
		echo ""; \
		echo "Error: typst is not installed or not on PATH."; \
		echo "Install Typst from: https://github.com/typst/typst?tab=readme-ov-file#installation"; \
		echo ""; \
		exit 1; \
	}

check-cargo:
	@command -v cargo >/dev/null 2>&1 || { \
		echo ""; \
		echo "Error: cargo is not installed or not on PATH."; \
		echo "Install Rust and Cargo from: https://www.rust-lang.org/tools/install"; \
		echo ""; \
		exit 1; \
	}

check-cargo-lambda: check-cargo
	@cargo lambda --help >/dev/null 2>&1 || { \
		echo ""; \
		echo "Error: cargo-lambda is not installed."; \
		echo "Install it with:"; \
		echo "  cargo install cargo-lambda"; \
		echo "More info: https://www.cargo-lambda.info/guide/installation.html"; \
		echo ""; \
		exit 1; \
	}

venv: check-uv
	$(UV) venv $(VENV_DIR)

install: check-uv venv
	$(UV) pip install -r requirements.txt

dev: check-uv
	$(UV) run uvicorn app.main:app --reload

clean:
	rm -rf $(VENV_DIR)

generate-pdfs: check-typst
	typst compile typst_templates/render_consolidated.typ typst_templates/sample_documents.pdf
	typst compile typst_templates/render_consolidated.typ typst_templates/sample_documents-page-{n}.png

setup: check-terraform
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
	CONSOLIDATION_ARN=$$(terraform output -raw consolidation_agent_runtime_arn 2>/dev/null || echo ""); \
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
		"CONSOLIDATION_AGENT_ARN=$$CONSOLIDATION_ARN" \
		'' \
		'# S3 Bucket for Property Research Artifacts' \
		"S3_BUCKET_NAME=kyc-artifacts-$$S3_SUFFIX" \
	> .env; \
	echo ""; \
	echo "✓ .env file created successfully!"; \
	echo ""; \
	echo "Configuration:"; \
	echo "  Region: $$REGION"; \
	echo "  KYC Agent: $$KYC_ARN"; \
	echo "  Doc Extraction Agent: $$DOC_ARN"; \
	echo "  Property Research Agent: $$PROP_ARN"; \
	if [ -n "$$CONSOLIDATION_ARN" ]; then \
		echo "  Consolidation Agent: $$CONSOLIDATION_ARN"; \
	fi; \
	echo ""; \
	echo "Next steps:"; \
	echo "  1. Install Python dependencies: make install"; \
	echo "  2. Run Python prototype locally: make dev"; \
	echo "  3. Run Rust Lambda locally: make watch-ui"; \
	echo ""

# --- Rust UI Lambda ---

build-ui: check-cargo-lambda
	cd kyc-ui-lambda && cargo lambda build --arm64 --release --output-format zip

watch-ui: check-cargo
	cd kyc-ui-lambda && RUST_LOG=info cargo run

deploy: check-terraform build-ui
	cd terraform && terraform apply -auto-approve

build-and-deploy: build-ui deploy
