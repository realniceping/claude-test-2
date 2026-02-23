"""
AI Analyzer module for document analysis using Claude API
"""
import base64
from pathlib import Path
from typing import Optional, Dict
import os

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

from config import ANTHROPIC_API_KEY, DEFAULT_MODEL, MAX_FILE_SIZE_MB


class DocumentAnalyzer:
    """Analyzes documents using Claude API"""

    def __init__(self, api_key: Optional[str] = None):
        if not Anthropic:
            raise ImportError("anthropic library is required. Install with: pip install anthropic")

        self.api_key = api_key or ANTHROPIC_API_KEY
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found. Please set it in .env file or pass as parameter")

        self.client = Anthropic(api_key=self.api_key)
        self.model = DEFAULT_MODEL
        self.conversation_history = []

    def _is_pdf(self, file_path: Path) -> bool:
        """Check if file is PDF"""
        return file_path.suffix.lower() == ".pdf"

    def _is_image(self, file_path: Path) -> bool:
        """Check if file is image"""
        image_extensions = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".tiff", ".tif"}
        return file_path.suffix.lower() in image_extensions

    def _get_image_data(self, file_path: Path) -> Optional[str]:
        """Read image file and convert to base64"""
        try:
            with open(file_path, "rb") as f:
                data = f.read()
                if len(data) > MAX_FILE_SIZE_MB * 1024 * 1024:
                    return None
                return base64.standard_b64encode(data).decode("utf-8")
        except Exception as e:
            print(f"Error reading image: {e}")
            return None

    def _get_image_media_type(self, file_path: Path) -> str:
        """Get MIME type for image"""
        ext = file_path.suffix.lower()
        mime_types = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".tiff": "image/tiff",
            ".tif": "image/tiff",
        }
        return mime_types.get(ext, "image/jpeg")

    def _extract_pdf_text(self, file_path: Path) -> Optional[str]:
        """Extract text from PDF using pypdf library"""
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text[:8000] if text else None  # Limit to first 8000 chars
        except ImportError:
            return None
        except Exception as e:
            print(f"Error extracting PDF text: {e}")
            return None

    def analyze_document(self, file_path: str | Path, query: str = "") -> Dict:
        """Analyze a document (PDF or image)"""
        file_path = Path(file_path)

        if not file_path.exists():
            return {"success": False, "error": "Файл не найден"}

        if file_path.stat().st_size > MAX_FILE_SIZE_MB * 1024 * 1024:
            return {"success": False, "error": f"Файл слишком большой (макс {MAX_FILE_SIZE_MB}MB)"}

        try:
            if self._is_image(file_path):
                return self._analyze_image(file_path, query)
            elif self._is_pdf(file_path):
                return self._analyze_pdf(file_path, query)
            else:
                return {"success": False, "error": "Неподдерживаемый тип файла"}

        except Exception as e:
            return {"success": False, "error": str(e)}

    def _analyze_image(self, file_path: Path, query: str) -> Dict:
        """Analyze image file"""
        image_data = self._get_image_data(file_path)
        if not image_data:
            return {"success": False, "error": "Не удалось прочитать изображение"}

        default_query = query or "Пожалуйста, проанализируй это изображение. Опиши, что ты видишь, назначение документа и главные элементы."

        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": self._get_image_media_type(file_path),
                                "data": image_data,
                            },
                        },
                        {
                            "type": "text",
                            "text": default_query
                        }
                    ],
                }
            ],
        )

        self.conversation_history.append({"role": "user", "content": default_query})
        response_text = message.content[0].text
        self.conversation_history.append({"role": "assistant", "content": response_text})

        return {
            "success": True,
            "analysis": response_text,
            "file_name": file_path.name,
            "file_type": "Изображение"
        }

    def _analyze_pdf(self, file_path: Path, query: str) -> Dict:
        """Analyze PDF file"""
        # Extract text from PDF
        pdf_text = self._extract_pdf_text(file_path)

        if not pdf_text:
            return {"success": False, "error": "Не удалось извлечь текст из PDF"}

        default_query = query or "Пожалуйста, проанализируй этот документ. Кратко опиши назначение документа, основные разделы и ключевую информацию."

        # Prepare message with PDF text
        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            messages=[
                {
                    "role": "user",
                    "content": f"Документ:\n\n{pdf_text}\n\n{default_query}"
                }
            ],
        )

        self.conversation_history.append({"role": "user", "content": default_query})
        response_text = message.content[0].text
        self.conversation_history.append({"role": "assistant", "content": response_text})

        return {
            "success": True,
            "analysis": response_text,
            "file_name": file_path.name,
            "file_type": "PDF документ"
        }

    def ask_followup(self, query: str) -> Dict:
        """Ask a follow-up question based on previous analysis"""
        if not self.conversation_history:
            return {"success": False, "error": "Сначала проанализируйте документ"}

        # Add the new message to the conversation
        messages = self.conversation_history + [{"role": "user", "content": query}]

        message = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            messages=messages,
        )

        response_text = message.content[0].text
        self.conversation_history.append({"role": "user", "content": query})
        self.conversation_history.append({"role": "assistant", "content": response_text})

        return {
            "success": True,
            "response": response_text
        }

    def clear_history(self):
        """Clear conversation history"""
        self.conversation_history = []
