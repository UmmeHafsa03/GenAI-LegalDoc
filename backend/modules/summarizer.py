import os
from google import genai
from google.genai import types

class DocumentSummarizer:
    """AI-powered document summarization using Google Gemini."""
    
    def __init__(self):
        # Initialize Gemini client with API key from environment
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-flash"
    
    def summarize_document(self, document_text: str, summary_type: str = "concise") -> str:
        """
        Generate AI-powered summary of legal document.
        
        Args:
            document_text: The full text of the legal document
            summary_type: Type of summary ('concise', 'detailed', 'key_points')
            
        Returns:
            str: Generated summary
        """
        try:
            # Prepare prompt based on summary type
            prompt = self._create_summary_prompt(document_text, summary_type)
            
            # Generate summary using Gemini
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=1000
                )
            )
            
            if response.text:
                return response.text.strip()
            else:
                return "Unable to generate summary. Please try again."
                
        except Exception as e:
            raise Exception(f"Error generating summary: {str(e)}")
    
    def _create_summary_prompt(self, document_text: str, summary_type: str) -> str:
        """Create appropriate prompt based on summary type."""
        
        base_instruction = """You are a legal expert AI assistant. Analyze the following legal document and provide a summary."""
        
        if summary_type == "concise":
            specific_instruction = """
            Provide a concise summary (2-3 paragraphs) that captures:
            - The main purpose and nature of the document
            - Key parties involved
            - Primary obligations and rights
            - Important terms and conditions
            """
        elif summary_type == "detailed":
            specific_instruction = """
            Provide a detailed summary (4-6 paragraphs) that includes:
            - Document type and purpose
            - Parties involved and their roles
            - Key obligations, rights, and responsibilities
            - Important terms, conditions, and clauses
            - Notable provisions or restrictions
            - Effective dates and duration
            """
        elif summary_type == "key_points" or summary_type == "key points":
            specific_instruction = """
            Provide a bullet-point summary highlighting:
            • Document type and main purpose
            • Key parties and their roles
            • Primary obligations for each party
            • Important deadlines and dates
            • Financial terms and payment conditions
            • Termination conditions
            • Liability and risk provisions
            • Dispute resolution mechanisms
            """
        else:
            specific_instruction = specific_instruction = """
            Provide a clear and comprehensive summary that covers the main aspects of this legal document.
            """
        
        prompt = f"""{base_instruction}

{specific_instruction}

Legal Document:
{document_text}

Summary:"""
        
        return prompt
    
    def get_document_insights(self, document_text: str) -> dict:
        """
        Get additional insights about the document.
        
        Args:
            document_text: The full text of the legal document
            
        Returns:
            dict: Document insights including complexity, type, etc.
        """
        try:
            prompt = f"""Analyze this legal document and provide insights in the following format:

Document Type: [type of legal document]
Complexity Level: [Low/Medium/High]
Estimated Reading Time: [X minutes]
Key Focus Areas: [list main focus areas]
Potential Risk Level: [Low/Medium/High]

Legal Document:
{document_text}

Analysis:"""

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=500
                )
            )
            
            # Parse response into structured format
            if response.text:
                lines = response.text.strip().split('\n')
                insights = {}
                for line in lines:
                    if ':' in line:
                        key, value = line.split(':', 1)
                        insights[key.strip().lower().replace(' ', '_')] = value.strip()
                return insights
            else:
                return {"error": "Unable to generate insights"}
                
        except Exception as e:
            return {"error": f"Error generating insights: {str(e)}"}
