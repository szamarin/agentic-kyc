from bedrock_agentcore.runtime import BedrockAgentCoreApp
from baml_client import b
from baml_client.types import DocumentType
from baml_py import Image

APP = BedrockAgentCoreApp()


def classify_and_extract(image_b64: str) -> dict:
    baml_image = Image.from_base64(media_type="image/png", base64=image_b64)
    
    document_type = b.ClassifyDocument(document=baml_image)
    
    if document_type == DocumentType.Unknown:
        return {
            "document_type": document_type.value,
            "extracted_data": None
        }
    
    extracted_data = b.ExtractDocumentInfo(
        document=baml_image,
        document_type=document_type
    )
    
    return {
        "document_type": document_type.value,
        "extracted_data": extracted_data.model_dump() if hasattr(extracted_data, 'model_dump') else extracted_data
    }


@APP.entrypoint
async def extract_document(payload: dict[str, str]):
    try:
        image_b64 = payload.get("image") or payload.get("image_b64")
        
        if not image_b64:
            return {"error": "Missing 'image' or 'image_b64' in payload"}
        
        result = classify_and_extract(image_b64)
        return result
        
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    APP.run()
