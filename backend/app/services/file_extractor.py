import io
from typing import Tuple
from pypdf import PdfReader
from docx import Document


class FileExtractor:
    @staticmethod
    def extract_text(file_bytes: bytes, filename: str) -> str:
        ext = filename.lower().split(".")[-1] if "." in filename else ""

        if ext == "txt" or ext == "md":
            return file_bytes.decode("utf-8", errors="replace")

        elif ext == "pdf":
            reader = PdfReader(io.BytesIO(file_bytes))
            text_parts = []
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    text_parts.append(t)
            return "\n\n".join(text_parts).strip()

        elif ext == "docx":
            doc = Document(io.BytesIO(file_bytes))
            text_parts = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(text_parts).strip()

        # Fallback to UTF-8 decoding
        return file_bytes.decode("utf-8", errors="replace")
