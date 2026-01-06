import logging
from app.services.file_processing.document_ai_ocr import document_ai_ocr
from app.services.file_processing.docx_parser import docx_parser
from app.services.file_processing.pptx_parser import pptx_parser

logger = logging.getLogger(__name__)


class FileParser:
    SUPPORTED_TYPES = ['pdf', 'docx', 'pptx']

    @staticmethod
    def detect_file_type(filename: str) -> str:
        ext = filename.lower().rsplit('.', 1)[-1]
        if ext not in FileParser.SUPPORTED_TYPES:
            raise ValueError(f"Unsupported file type: {ext}")
        return ext

    @staticmethod
    async def parse_file(file_content: bytes, filename: str, file_type: str = None) -> str:
        if file_type is None:
            file_type = FileParser.detect_file_type(filename)

        logger.info(f"Parsing {file_type.upper()} file: {filename}")

        if file_type == 'pdf':
            text = await document_ai_ocr.extract_text_from_pdf(file_content, filename)
        elif file_type == 'docx':
            text = await docx_parser.extract_text(file_content, filename)
        elif file_type == 'pptx':
            text = await pptx_parser.extract_text(file_content, filename)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

        return FileParser._normalize_text(text)

    @staticmethod
    def _normalize_text(text: str) -> str:
        lines = [line.rstrip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines).strip()

    @staticmethod
    async def parse_batch(files: list[dict]) -> list[dict]:
        results = []

        for file_data in files:
            try:
                text = await FileParser.parse_file(
                    file_content=file_data['content'],
                    filename=file_data['filename'],
                    file_type=file_data.get('file_type')
                )

                file_data['extracted_text'] = text
                file_data['parse_status'] = 'success'

            except Exception as e:
                logger.error(f"Failed to parse {file_data['filename']}: {str(e)}")
                file_data['extracted_text'] = ""
                file_data['parse_status'] = 'error'
                file_data['parse_error'] = str(e)

            results.append(file_data)

        return results


file_parser = FileParser()
