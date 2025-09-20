import os
import json
from typing import List, Dict
from google import genai
from google.genai import types

class ClauseExtractor:
    """Extract and analyze key legal clauses using Google Gemini."""
    
    def __init__(self):
        # Initialize Gemini client
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-pro"
        
        # Define standard legal clause types
        self.clause_types = {
            "liability": ["liability", "limitation of liability", "damages", "indemnification"],
            "termination": ["termination", "end", "expiry", "cancellation", "breach"],
            "payment": ["payment", "fees", "costs", "invoice", "billing", "compensation"],
            "confidentiality": ["confidential", "non-disclosure", "proprietary", "trade secret"],
            "dispute_resolution": ["dispute", "arbitration", "mediation", "court", "jurisdiction"],
            "force_majeure": ["force majeure", "act of god", "unforeseeable", "beyond control"]
        }
    
    def extract_clauses(self, document_text: str, target_clause_types: List[str]) -> List[Dict]:
        """
        Extract specific types of clauses from the legal document.
        
        Args:
            document_text: The full text of the legal document
            target_clause_types: List of clause types to extract
            
        Returns:
            List[Dict]: List of extracted clauses with analysis
        """
        try:
            # Convert clause types to lowercase for matching
            target_types = [ct.lower().replace(" ", "_") for ct in target_clause_types]
            
            # Create prompt for clause extraction
            prompt = self._create_extraction_prompt(document_text, target_types)
            
            # Generate response using Gemini
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=2000
                )
            )
            
            if response.text:
                # Parse the response and structure the clauses
                return self._parse_clause_response(response.text)
            else:
                return []
                
        except Exception as e:
            raise Exception(f"Error extracting clauses: {str(e)}")
    
    def _create_extraction_prompt(self, document_text: str, target_clause_types: List[str]) -> str:
        """Create prompt for clause extraction."""
        
        clause_descriptions = {
            "liability": "Clauses about legal responsibility, damages, and limitations of liability",
            "termination": "Clauses about ending the agreement, cancellation conditions, and breach scenarios",
            "payment": "Clauses about fees, payment terms, billing, and financial obligations",
            "confidentiality": "Clauses about confidential information, non-disclosure, and proprietary data",
            "dispute_resolution": "Clauses about handling disputes, arbitration, mediation, and jurisdiction",
            "force_majeure": "Clauses about unforeseeable circumstances and events beyond control"
        }
        
        target_descriptions = [f"- {ct.title()}: {clause_descriptions.get(ct, 'Related clauses')}" 
                             for ct in target_clause_types]
        
        prompt = f"""You are a legal expert AI. Analyze the following legal document and extract specific types of clauses.

TARGET CLAUSE TYPES TO FIND:
{chr(10).join(target_descriptions)}

For each clause found, provide the following information in this exact format:

CLAUSE TYPE: [type]
CONTENT: [exact text from document]
ANALYSIS: [brief analysis of what this clause means]
IMPORTANCE: [High/Medium/Low]
RISK LEVEL: [High/Medium/Low - based on potential legal risk]

---

If a clause type is not found, state "CLAUSE TYPE: [type] - NOT FOUND"

Legal Document:
{document_text}

EXTRACTED CLAUSES:"""
        
        return prompt
    
    def _parse_clause_response(self, response_text: str) -> List[Dict]:
        """Parse the Gemini response into structured clause data."""
        clauses = []
        
        try:
            # Split response into sections
            sections = response_text.split("CLAUSE TYPE:")
            
            for section in sections[1:]:  # Skip first empty section
                lines = section.strip().split('\n')
                if not lines:
                    continue
                
                clause_data = {}
                current_field = None
                current_content = []
                
                # Parse the clause type from first line
                first_line = lines[0].strip()
                if " - NOT FOUND" in first_line:
                    continue  # Skip clauses that weren't found
                
                clause_data['type'] = first_line.strip()
                
                # Parse remaining fields
                for line in lines[1:]:
                    line = line.strip()
                    if not line:
                        continue
                    
                    if line.startswith("CONTENT:"):
                        if current_field and current_content:
                            clause_data[current_field] = ' '.join(current_content).strip()
                        current_field = 'content'
                        current_content = [line[8:].strip()]  # Remove "CONTENT:" prefix
                    elif line.startswith("ANALYSIS:"):
                        if current_field and current_content:
                            clause_data[current_field] = ' '.join(current_content).strip()
                        current_field = 'analysis'
                        current_content = [line[9:].strip()]  # Remove "ANALYSIS:" prefix
                    elif line.startswith("IMPORTANCE:"):
                        if current_field and current_content:
                            clause_data[current_field] = ' '.join(current_content).strip()
                        clause_data['importance'] = line[11:].strip()  # Remove "IMPORTANCE:" prefix
                        current_field = None
                        current_content = []
                    elif line.startswith("RISK LEVEL:"):
                        clause_data['risk_level'] = line[11:].strip()  # Remove "RISK LEVEL:" prefix
                    elif current_field:
                        current_content.append(line)
                
                # Add any remaining content
                if current_field and current_content:
                    clause_data[current_field] = ' '.join(current_content).strip()
                
                # Validate clause data
                if all(key in clause_data for key in ['type', 'content', 'analysis']):
                    # Set defaults for missing fields
                    clause_data.setdefault('importance', 'Medium')
                    clause_data.setdefault('risk_level', 'Medium')
                    clauses.append(clause_data)
            
            return clauses
            
        except Exception as e:
            print(f"Error parsing clause response: {e}")
            return []
    
    def analyze_clause_risk(self, clause_content: str) -> Dict:
        """
        Analyze the risk level and implications of a specific clause.
        
        Args:
            clause_content: The text content of the clause
            
        Returns:
            Dict: Risk analysis results
        """
        try:
            prompt = f"""As a legal expert, analyze the following clause and provide a risk assessment:

Clause Content:
{clause_content}

Please provide:
1. Risk Level: (High/Medium/Low)
2. Key Concerns: (list main concerns)
3. Recommendations: (suggestions for improvement or protection)
4. Legal Implications: (potential consequences)

Analysis:"""

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=800
                )
            )
            
            if response.text:
                return {"analysis": response.text.strip()}
            else:
                return {"error": "Unable to analyze clause risk"}
                
        except Exception as e:
            return {"error": f"Error analyzing clause: {str(e)}"}
