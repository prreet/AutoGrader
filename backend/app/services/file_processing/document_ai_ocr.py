import os
import logging
import asyncio
from typing import Optional
from google.cloud import documentai_v1 as documentai
from google.api_core.client_options import ClientOptions
from app.config import settings

logger = logging.getLogger(__name__)


class DocumentAIOCR:
    """Google Document AI OCR client for PDF processing"""

    def __init__(self):
        if settings.google_application_credentials:
            os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.google_application_credentials
            logger.info(f"Using Google Credentials from: {settings.google_application_credentials}")

        self.project_id = settings.google_cloud_project
        self.location = settings.document_ai_location
        self.processor_id = settings.document_ai_processor_id

        if not all([self.project_id, self.location, self.processor_id]):
            logger.warning("Document AI settings are missing. OCR disabled.")
            self.client = None
            self.processor_name = None
            return

        try:
            opts = ClientOptions(api_endpoint=f"{self.location}-documentai.googleapis.com")
            self.client = documentai.DocumentProcessorServiceClient(client_options=opts)

            self.processor_name = self.client.processor_path(
                self.project_id,
                self.location,
                self.processor_id
            )

            logger.info(f"Document AI OCR initialized: {self.processor_name}")

        except Exception as e:
            logger.error(f"Failed to initialize Document AI: {str(e)}")
            self.client = None
            self.processor_name = None

    async def extract_text_from_pdf(self, pdf_content: bytes, filename: str = "document.pdf") -> str:
        if not self.client or not self.processor_name:
            raise RuntimeError("Document AI client not initialized.")

        try:
            raw_document = documentai.RawDocument(
                content=pdf_content,
                mime_type="application/pdf"
            )

            request = documentai.ProcessRequest(
                name=self.processor_name,
                raw_document=raw_document
            )

            logger.info(f"OCR processing started: {filename}")

            result = await asyncio.to_thread(
                self.client.process_document,
                request=request
            )

            document = result.document
            text = self._clean_ocr_text(document.text)

            logger.info(
                f"OCR completed: {filename} | "
                f"{len(document.pages)} pages | {len(text)} chars"
            )

            return text

        except Exception as e:
            logger.error(f"OCR failed for {filename}: {str(e)}")
            raise

    def _clean_ocr_text(self, text: str) -> str:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    async def extract_text_with_confidence(
        self,
        pdf_content: bytes,
        filename: str = "document.pdf"
    ) -> dict:
        if not self.client or not self.processor_name:
            raise RuntimeError("Document AI client not initialized.")

        try:
            raw_document = documentai.RawDocument(
                content=pdf_content,
                mime_type="application/pdf"
            )

            request = documentai.ProcessRequest(
                name=self.processor_name,
                raw_document=raw_document
            )

            result = await asyncio.to_thread(
                self.client.process_document,
                request=request
            )

            document = result.document

            confidences = [
                token.layout.confidence
                for page in document.pages
                for token in page.tokens
                if hasattr(token.layout, "confidence")
            ]

            avg_conf = sum(confidences) / len(confidences) if confidences else 0.0

            return {
                "text": self._clean_ocr_text(document.text),
                "average_confidence": avg_conf,
                "page_count": len(document.pages),
                "char_count": len(document.text),
            }

        except Exception as e:
            logger.error(f"OCR confidence failed for {filename}: {str(e)}")
            raise


document_ai_ocr = DocumentAIOCR()
