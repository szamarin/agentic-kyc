import asyncio
import base64
from pathlib import Path

from baml_client import b
from baml_client.types import Date, DocumentType, DriverLicense, PayStub, W2Form
from baml_py import Image
from PIL import Image as PILImage


def image_file_to_base64(image_path: str) -> str:
    image_bytes = Path(image_path).read_bytes()
    return base64.b64encode(image_bytes).decode("utf-8")


if __name__ == "__main__":
    async def main():
        # Test ClassifyDocument

        image_path = "./typst_templates/sample_documents-page-2.png"
        image_b64 = image_file_to_base64(image_path)

        baml_image = Image.from_base64(
            media_type="image/png", base64=image_b64)

        classify_result = b.ClassifyDocument(
            document=baml_image
        )
        print("ClassifyDocument result:", classify_result)

        # Test ExtractDocumentInfo
        extract_result = b.ExtractDocumentInfo(
            document=baml_image,
            document_type=DocumentType.W2Form
        )
        print("ExtractDocumentInfo result:", extract_result)
        
        # Test the agent entrypoint
        print("\n--- Testing Agent Entrypoint ---")
        from doc_extraction_agent import classify_and_extract
        
        agent_result = classify_and_extract(image_b64)
        print("Agent result:", agent_result)

    asyncio.run(main())
