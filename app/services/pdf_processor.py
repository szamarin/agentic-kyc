import base64
import io
from typing import List

import pdfplumber
from PIL import Image


def extract_pages_as_images(pdf_bytes: bytes) -> List[str]:
    """Extract PDF pages as base64-encoded PNG images."""
    images = []
    
    try:
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                # Convert page to PIL Image
                pil_image = page.to_image(resolution=150).original
                
                # Convert to PNG bytes
                img_buffer = io.BytesIO()
                pil_image.save(img_buffer, format="PNG")
                img_buffer.seek(0)
                
                # Encode as base64
                b64_string = base64.b64encode(img_buffer.read()).decode("utf-8")
                images.append(b64_string)
    except Exception:
        return []
    
    return images
