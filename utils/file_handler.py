import PyPDF2
from docx import Document
from datetime import datetime
import os

def extract_text_from_pdf(file_path):
    """Extract text from a PDF file."""
    text = ""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                text += page.extract_text()
    except Exception as e:
        print(f"Error extracting text from PDF: {e}")
    return text

def extract_text_from_docx(file_path):
    """Extract text from a DOCX file."""
    text = ""
    try:
        doc = Document(file_path)
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
    except Exception as e:
        print(f"Error extracting text from DOCX: {e}")
    return text

def save_to_docx(content, output_filename="enhanced_resume.docx"):
    """Save text content to a DOCX file."""
    try:
        doc = Document()
        doc.add_paragraph(content)
        output_path = os.path.join(os.getcwd(), output_filename)
        doc.save(output_path)
        return output_path
    except Exception as e:
        print(f"Error saving to DOCX: {e}")
        return None
