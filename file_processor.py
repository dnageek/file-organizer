"""
File processor module for extracting text from PDFs and images.
"""
import os
from PyPDF2 import PdfReader
from PIL import Image
import pytesseract
import logging

try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
except ImportError:
    PDFPLUMBER_AVAILABLE = False

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FileProcessor:
    """Handles text extraction from PDF and image files."""

    SUPPORTED_IMAGE_FORMATS = {'.jpg', '.jpeg', '.png', '.tiff', '.bmp', '.gif'}
    SUPPORTED_PDF_FORMATS = {'.pdf'}

    @classmethod
    def is_supported_file(cls, filename):
        """Check if file is supported (PDF or image)."""
        ext = os.path.splitext(filename)[1].lower()
        return ext in cls.SUPPORTED_IMAGE_FORMATS or ext in cls.SUPPORTED_PDF_FORMATS

    @classmethod
    def extract_text_from_pdf(cls, pdf_path):
        """
        Extract text from a PDF file.
        Tries multiple methods:
        1. pdfplumber (best for most PDFs)
        2. PyPDF2 (fallback)
        3. OCR on PDF pages (for scanned PDFs)
        """
        text = None

        # Method 1: Try pdfplumber first (most reliable)
        if PDFPLUMBER_AVAILABLE:
            try:
                logger.info(f"Trying pdfplumber extraction for: {pdf_path}")
                with pdfplumber.open(pdf_path) as pdf:
                    text = ""
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"

                if text and text.strip():
                    logger.info(f"Successfully extracted {len(text)} characters using pdfplumber")
                    return text.strip()
            except Exception as e:
                logger.warning(f"pdfplumber extraction failed: {str(e)}")

        # Method 2: Try PyPDF2 as fallback
        try:
            logger.info(f"Trying PyPDF2 extraction for: {pdf_path}")
            reader = PdfReader(pdf_path)
            text = ""
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"

            if text and text.strip():
                logger.info(f"Successfully extracted {len(text)} characters using PyPDF2")
                return text.strip()
        except Exception as e:
            logger.warning(f"PyPDF2 extraction failed: {str(e)}")

        # Method 3: Try OCR on scanned PDF
        logger.info(f"No text found, trying OCR for scanned PDF: {pdf_path}")
        text = cls.extract_text_from_scanned_pdf(pdf_path)

        if text and text.strip():
            logger.info(f"Successfully extracted {len(text)} characters using OCR")
            return text.strip()

        logger.warning(f"No text could be extracted from PDF: {pdf_path}")
        return None

    @classmethod
    def extract_text_from_scanned_pdf(cls, pdf_path):
        """Extract text from a scanned PDF using OCR."""
        if not PDF2IMAGE_AVAILABLE:
            logger.warning("pdf2image not available, cannot OCR scanned PDFs")
            logger.info("Install with: pip install pdf2image")
            logger.info("Also install poppler: apt-get install poppler-utils (Linux) or brew install poppler (Mac)")
            return None

        try:
            # Convert PDF pages to images
            images = convert_from_path(pdf_path, dpi=300)
            logger.info(f"Converted PDF to {len(images)} images for OCR")

            text = ""
            for i, image in enumerate(images):
                logger.info(f"Running OCR on page {i+1}/{len(images)}")
                page_text = pytesseract.image_to_string(image)
                if page_text:
                    text += page_text + "\n"

            return text.strip() if text else None

        except Exception as e:
            logger.error(f"Error running OCR on scanned PDF {pdf_path}: {str(e)}")
            return None

    @classmethod
    def extract_text_from_image(cls, image_path):
        """Extract text from an image using OCR."""
        try:
            image = Image.open(image_path)
            text = pytesseract.image_to_string(image)

            if not text.strip():
                logger.warning(f"No text extracted from image: {image_path}")
                return None

            logger.info(f"Successfully extracted {len(text)} characters from image")
            return text.strip()
        except Exception as e:
            logger.error(f"Error extracting text from image {image_path}: {str(e)}")
            return None

    @classmethod
    def extract_text(cls, file_path):
        """Extract text from file (auto-detects PDF or image)."""
        ext = os.path.splitext(file_path)[1].lower()

        if ext in cls.SUPPORTED_PDF_FORMATS:
            return cls.extract_text_from_pdf(file_path)
        elif ext in cls.SUPPORTED_IMAGE_FORMATS:
            return cls.extract_text_from_image(file_path)
        else:
            logger.warning(f"Unsupported file format: {ext}")
            return None
