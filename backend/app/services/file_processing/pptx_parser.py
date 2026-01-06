from pptx import Presentation
import io
import logging

logger = logging.getLogger(__name__)


class PPTXParser:
    """Parser for PPTX files"""

    @staticmethod
    async def extract_text(pptx_content: bytes, filename: str = "presentation.pptx") -> str:
        try:
            prs = Presentation(io.BytesIO(pptx_content))
            all_text = []

            for slide_num, slide in enumerate(prs.slides, 1):
                slide_blocks = []

                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_blocks.append(shape.text.strip())

                    if hasattr(shape, "has_table") and shape.has_table:
                        for row in shape.table.rows:
                            slide_blocks.append(
                                " | ".join(cell.text.strip() for cell in row.cells)
                            )

                if slide.has_notes_slide:
                    notes = slide.notes_slide.notes_text_frame.text.strip()
                    if notes:
                        slide_blocks.append(f"[Notes: {notes}]")

                if slide_blocks:
                    all_text.append(f"--- Slide {slide_num} ---")
                    all_text.extend(slide_blocks)

            text = "\n".join(all_text)

            logger.info(
                f"PPTX parsed: {filename} | "
                f"{len(prs.slides)} slides | {len(text)} chars"
            )

            return text

        except Exception as e:
            logger.error(f"PPTX parsing failed for {filename}: {str(e)}")
            raise

    @staticmethod
    async def extract_text_by_slide(pptx_content: bytes, filename: str = "presentation.pptx") -> list:
        try:
            prs = Presentation(io.BytesIO(pptx_content))
            slides_data = []

            for slide_num, slide in enumerate(prs.slides, 1):
                content = []

                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        content.append(shape.text.strip())

                    if hasattr(shape, "has_table") and shape.has_table:
                        for row in shape.table.rows:
                            content.append(
                                " | ".join(cell.text.strip() for cell in row.cells)
                            )

                notes = ""
                if slide.has_notes_slide:
                    notes = slide.notes_slide.notes_text_frame.text.strip()

                slides_data.append({
                    "slide_number": slide_num,
                    "content": "\n".join(content),
                    "notes": notes,
                    "has_notes": bool(notes)
                })

            return slides_data

        except Exception as e:
            logger.error(f"Structured PPTX parsing failed for {filename}: {str(e)}")
            raise


pptx_parser = PPTXParser()
