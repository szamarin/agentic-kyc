import base64
import io

import pdfplumber
from baml_client import b
from baml_client.types import DocumentType
from baml_py import Image
from bedrock_agentcore.runtime import BedrockAgentCoreApp

APP = BedrockAgentCoreApp()


def classify_and_extract(image_b64: str) -> dict:
    baml_image = Image.from_base64(media_type="image/png", base64=image_b64)
    document_type = b.ClassifyDocument(document=baml_image)
    if document_type == DocumentType.Unknown:
        return {"document_type": document_type.value, "extracted_data": None}
    extracted_data = b.ExtractDocumentInfo(document=baml_image, document_type=document_type)
    return {
        "document_type": document_type.value,
        "extracted_data": extracted_data.model_dump() if hasattr(extracted_data, "model_dump") else extracted_data,
    }


def pdf_to_page_images(pdf_bytes: bytes) -> list[str]:
    """Render each PDF page to a base64 PNG using pdfplumber."""
    pages = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            img = page.to_image(resolution=150).original
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            pages.append(base64.b64encode(buf.getvalue()).decode())
    return pages


def is_pdf(data: bytes) -> bool:
    return data[:4] == b"%PDF"


@APP.entrypoint
async def extract_document(payload: dict[str, str]):
    try:
        raw_b64 = payload.get("image") or payload.get("image_b64") or payload.get("pdf")
        if not raw_b64:
            return {"error": "Missing 'image', 'image_b64', or 'pdf' in payload"}

        raw_bytes = base64.b64decode(raw_b64)

        if is_pdf(raw_bytes):
            page_images = pdf_to_page_images(raw_bytes)
            extractions = [classify_and_extract(p) for p in page_images]
            return {"extractions": extractions}

        # Single image — preserve existing behaviour
        result = classify_and_extract(raw_b64)
        return {"extractions": [result]}

    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    APP.run()
