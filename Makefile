.PHONY: venv install dev clean generate-pdfs

VENV_DIR = .venv
UV = uv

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
