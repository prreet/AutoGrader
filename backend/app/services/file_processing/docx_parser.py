from docx import Document
import io
import logging

logger = logging.getLogger(__name__)


class DOCXParser:
    """Parser for DOCX files"""

    @staticmethod
    async def extract_text(docx_content: bytes, filename: str = "document.docx") -> str:
        try:
            doc = Document(io.BytesIO(docx_content))
            blocks = []

            for para in doc.paragraphs:
                if para.text.strip():
                    blocks.append(para.text.strip())

            for table in doc.tables:
                blocks.append("[TABLE START]")
                for row in table.rows:
                    blocks.append(" | ".join(cell.text.strip() for cell in row.cells))
                blocks.append("[TABLE END]")

            text = "\n".join(blocks)

            logger.info(
                f"DOCX parsed: {filename} | "
                f"{len(doc.paragraphs)} paragraphs | "
                f"{len(doc.tables)} tables | {len(text)} chars"
            )

            return text

        except Exception as e:
            logger.error(f"DOCX parsing failed for {filename}: {str(e)}")
            raise

    @staticmethod
    async def extract_text_with_structure(docx_content: bytes, filename: str = "document.docx") -> dict:
        try:
            doc = Document(io.BytesIO(docx_content))

            paragraphs = []
            headings = []
            tables = []

            for para in doc.paragraphs:
                if not para.text.strip():
                    continue

                style = para.style.name if para.style else "Normal"
                paragraphs.append({"text": para.text.strip(), "style": style})

                if style.startswith("Heading"):
                    try:
                        level = int(style.split()[-1])
                    except Exception:
                        level = None

                    headings.append({
                        "text": para.text.strip(),
                        "level": level
                    })

            for table in doc.tables:
                tables.append([
                    [cell.text.strip() for cell in row.cells]
                    for row in table.rows
                ])

            return {
                "paragraphs": paragraphs,
                "headings": headings,
                "tables": tables,
                "paragraph_count": len(paragraphs),
                "table_count": len(tables)
            }

        except Exception as e:
            logger.error(f"Structured DOCX parsing failed for {filename}: {str(e)}")
            raise


docx_parser = DOCXParser()
