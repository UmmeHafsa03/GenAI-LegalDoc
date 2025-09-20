import os
import tempfile
from pathlib import Path
import PyPDF2
import docx
from typing import Optional

class FileHandler:
    """Handles file upload and text extraction from legal documents."""
    
    def __init__(self):
        self.supported_formats = ['.pdf', '.docx']
    
    def extract_text(self, file_path: str) -> str:
        """
        Extract text from uploaded documents.
        
        Args:
            file_path: Path to the uploaded file
            
        Returns:
            str: Extracted text content
        """
        file_extension = Path(file_path).suffix.lower()
        
        if file_extension == '.pdf':
            return self._extract_pdf_text(file_path)
        elif file_extension == '.docx':
            return self._extract_docx_text(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
    
    def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF files using PyPDF2."""
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        if page_text.strip():
                            text += f"\n--- Page {page_num + 1} ---\n"
                            text += page_text + "\n"
                    except Exception as e:
                        print(f"Error extracting text from page {page_num + 1}: {e}")
                        continue
            
            if not text.strip():
                raise ValueError("No readable text found in PDF")
                
            return text.strip()
            
        except Exception as e:
            raise Exception(f"Error reading PDF file: {str(e)}")
    
    def _extract_docx_text(self, file_path: str) -> str:
        """Extract text from DOCX files using python-docx."""
        try:
            doc = docx.Document(file_path)
            text = ""
            
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text += paragraph.text + "\n"
            
            # Extract text from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text += cell.text + " "
                    text += "\n"
            
            if not text.strip():
                raise ValueError("No readable text found in DOCX")
                
            return text.strip()
            
        except Exception as e:
            raise Exception(f"Error reading DOCX file: {str(e)}")
    
    def is_supported_format(self, filename: str) -> bool:
        """Check if file format is supported."""
        file_extension = Path(filename).suffix.lower()
        return file_extension in self.supported_formats
    
    def get_file_info(self, file_path: str) -> dict:
        """Get basic file information."""
        try:
            path = Path(file_path)
            stat = path.stat()
            
            return {
                'filename': path.name,
                'size_bytes': stat.st_size,
                'size_mb': round(stat.st_size / (1024 * 1024), 2),
                'extension': path.suffix.lower(),
                'is_supported': self.is_supported_format(path.name)
            }
        except Exception as e:
            return {'error': str(e)}
