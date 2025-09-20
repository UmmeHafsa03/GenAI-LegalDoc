import os
import difflib
from typing import List, Dict, Tuple
from google import genai
from google.genai import types

class DocumentComparator:
    """Compare legal documents and analyze differences using Google Gemini."""
    
    def __init__(self):
        # Lazy initialization - client will be created when first needed
        self.client = None
        self.model = "gemini-2.5-pro"
        self._initialized = False
    
    def _ensure_client(self):
        """Ensure Gemini client is initialized."""
        if not self._initialized:
            api_key = os.getenv("GEMINI_API_KEY", "")
            if not api_key:
                raise ValueError("GEMINI_API_KEY environment variable not set. Please add your Gemini API key to continue.")
            
            self.client = genai.Client(api_key=api_key)
            self._initialized = True
    
    def compare_documents(self, doc1_text: str, doc2_text: str, 
                         doc1_name: str = "Document 1", doc2_name: str = "Document 2") -> Dict:
        """
        Compare two documents and provide detailed analysis.
        
        Args:
            doc1_text: Text content of first document
            doc2_text: Text content of second document
            doc1_name: Name/title of first document
            doc2_name: Name/title of second document
            
        Returns:
            Dict: Comprehensive comparison results
        """
        try:
            # Generate basic text diff
            text_diff = self._generate_text_diff(doc1_text, doc2_text)
            
            # Get AI-powered analysis
            ai_analysis = self._generate_ai_comparison(doc1_text, doc2_text, doc1_name, doc2_name)
            
            # Calculate similarity metrics
            similarity_metrics = self._calculate_similarity(doc1_text, doc2_text)
            
            # Identify key differences
            key_differences = self._identify_key_differences(doc1_text, doc2_text)
            
            return {
                "document1_name": doc1_name,
                "document2_name": doc2_name,
                "text_diff": text_diff,
                "ai_analysis": ai_analysis,
                "similarity_metrics": similarity_metrics,
                "key_differences": key_differences,
                "comparison_summary": self._generate_summary(ai_analysis, similarity_metrics)
            }
            
        except Exception as e:
            raise Exception(f"Error comparing documents: {str(e)}")
    
    def _generate_text_diff(self, text1: str, text2: str) -> List[Dict]:
        """Generate word-by-word diff between two texts."""
        try:
            # Split texts into sentences for better comparison
            sentences1 = [s.strip() for s in text1.split('.') if s.strip()]
            sentences2 = [s.strip() for s in text2.split('.') if s.strip()]
            
            # Generate diff
            differ = difflib.unified_diff(
                sentences1, sentences2,
                fromfile='Document 1', tofile='Document 2',
                lineterm='', n=3
            )
            
            diff_results = []
            for line in differ:
                # Skip unified diff header lines
                if line.startswith('---') or line.startswith('+++') or line.startswith('@@'):
                    continue
                elif line.startswith('-'):
                    diff_results.append({
                        'type': 'removed',
                        'content': line[1:].strip(),
                        'line_type': 'deletion'
                    })
                elif line.startswith('+'):
                    diff_results.append({
                        'type': 'added',
                        'content': line[1:].strip(),
                        'line_type': 'addition'
                    })
                elif line.startswith(' '):
                    diff_results.append({
                        'type': 'unchanged',
                        'content': line[1:].strip(),
                        'line_type': 'context'
                    })
            
            return diff_results
            
        except Exception as e:
            print(f"Error generating text diff: {e}")
            return []
    
    def _generate_ai_comparison(self, doc1_text: str, doc2_text: str, 
                               doc1_name: str, doc2_name: str) -> str:
        """Generate AI-powered comparison analysis."""
        try:
            self._ensure_client()
            prompt = f"""You are a legal expert. Compare these two legal documents and provide a comprehensive analysis.

Document 1 ({doc1_name}):
{doc1_text[:3000]}{'...' if len(doc1_text) > 3000 else ''}

Document 2 ({doc2_name}):
{doc2_text[:3000]}{'...' if len(doc2_text) > 3000 else ''}

Please provide a detailed comparison covering:

1. **Document Types and Purposes**: What types of documents are these and their main purposes?

2. **Key Similarities**: What are the main similarities between the documents?

3. **Critical Differences**: What are the most important differences that could impact legal obligations?

4. **Clause-by-Clause Analysis**: Compare key clauses (payment terms, liability, termination, etc.)

5. **Risk Assessment**: Which document is more favorable to each party and why?

6. **Recommendations**: What should parties be aware of when choosing between these documents?

Analysis:"""

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=2000
                )
            )
            
            if response.text:
                return response.text.strip()
            else:
                return "Unable to generate AI comparison. Please try again."
                
        except Exception as e:
            return f"Error generating AI comparison: {str(e)}"
    
    def _calculate_similarity(self, text1: str, text2: str) -> Dict:
        """Calculate similarity metrics between documents."""
        try:
            # Text similarity using difflib
            similarity_ratio = difflib.SequenceMatcher(None, text1, text2).ratio()
            
            # Word count comparison
            words1 = set(text1.lower().split())
            words2 = set(text2.lower().split())
            
            common_words = words1.intersection(words2)
            unique_words1 = words1 - words2
            unique_words2 = words2 - words1
            
            word_similarity = len(common_words) / max(len(words1), len(words2), 1)
            
            # Length comparison
            length_ratio = min(len(text1), len(text2)) / max(len(text1), len(text2), 1)
            
            return {
                "overall_similarity": round(similarity_ratio * 100, 2),
                "word_similarity": round(word_similarity * 100, 2),
                "length_similarity": round(length_ratio * 100, 2),
                "common_words_count": len(common_words),
                "unique_words_doc1": len(unique_words1),
                "unique_words_doc2": len(unique_words2),
                "word_count_doc1": len(text1.split()),
                "word_count_doc2": len(text2.split())
            }
            
        except Exception as e:
            print(f"Error calculating similarity: {e}")
            return {
                "overall_similarity": 0,
                "word_similarity": 0,
                "length_similarity": 0,
                "error": str(e)
            }
    
    def _identify_key_differences(self, doc1_text: str, doc2_text: str) -> List[Dict]:
        """Identify key legal differences between documents."""
        try:
            self._ensure_client()
            prompt = f"""Analyze these two legal documents and identify the key differences that could have legal implications.

Document 1:
{doc1_text[:2000]}{'...' if len(doc1_text) > 2000 else ''}

Document 2:
{doc2_text[:2000]}{'...' if len(doc2_text) > 2000 else ''}

Identify key differences in the following format:

DIFFERENCE: [Brief title]
CATEGORY: [Payment/Liability/Termination/Other]
DOCUMENT 1: [What document 1 says about this]
DOCUMENT 2: [What document 2 says about this]
IMPACT: [High/Medium/Low]
EXPLANATION: [Why this difference matters]

---

Focus on differences that could impact:
- Financial obligations
- Legal liabilities
- Termination conditions
- Rights and responsibilities
- Risk allocation

Key Differences:"""

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=1500
                )
            )
            
            if response.text:
                return self._parse_differences(response.text)
            else:
                return []
                
        except Exception as e:
            print(f"Error identifying key differences: {e}")
            return []
    
    def _parse_differences(self, response_text: str) -> List[Dict]:
        """Parse AI response into structured difference data."""
        differences = []
        
        try:
            sections = response_text.split("DIFFERENCE:")
            
            for section in sections[1:]:  # Skip first empty section
                lines = section.strip().split('\n')
                if not lines:
                    continue
                
                difference = {
                    'title': lines[0].strip(),
                    'category': '',
                    'document1': '',
                    'document2': '',
                    'impact': '',
                    'explanation': ''
                }
                
                current_field = None
                current_content = []
                
                for line in lines[1:]:
                    line = line.strip()
                    if not line or line == "---":
                        continue
                    
                    if line.startswith("CATEGORY:"):
                        if current_field and current_content:
                            difference[current_field] = ' '.join(current_content).strip()
                        difference['category'] = line[9:].strip()
                        current_field = None
                        current_content = []
                    elif line.startswith("DOCUMENT 1:"):
                        if current_field and current_content:
                            difference[current_field] = ' '.join(current_content).strip()
                        current_field = 'document1'
                        current_content = [line.split(':', 1)[1].strip()]
                    elif line.startswith("DOCUMENT 2:"):
                        if current_field and current_content:
                            difference[current_field] = ' '.join(current_content).strip()
                        current_field = 'document2'
                        current_content = [line.split(':', 1)[1].strip()]
                    elif line.startswith("IMPACT:"):
                        if current_field and current_content:
                            difference[current_field] = ' '.join(current_content).strip()
                        difference['impact'] = line[7:].strip()
                        current_field = None
                        current_content = []
                    elif line.startswith("EXPLANATION:"):
                        if current_field and current_content:
                            difference[current_field] = ' '.join(current_content).strip()
                        current_field = 'explanation'
                        current_content = [line[12:].strip()]
                    elif current_field:
                        current_content.append(line)
                
                # Add any remaining content
                if current_field and current_content:
                    difference[current_field] = ' '.join(current_content).strip()
                
                # Only add if we have meaningful content
                if difference['title'] and any(difference[field] for field in ['document1', 'document2', 'explanation']):
                    differences.append(difference)
            
            return differences
            
        except Exception as e:
            print(f"Error parsing differences: {e}")
            return []
    
    def _generate_summary(self, ai_analysis: str, similarity_metrics: Dict) -> str:
        """Generate a concise comparison summary."""
        try:
            overall_sim = similarity_metrics.get('overall_similarity', 0)
            
            if overall_sim >= 80:
                similarity_desc = "very similar"
            elif overall_sim >= 60:
                similarity_desc = "moderately similar"
            elif overall_sim >= 40:
                similarity_desc = "somewhat similar"
            else:
                similarity_desc = "significantly different"
            
            summary = f"""**Comparison Summary**

The documents are {similarity_desc} with {overall_sim}% overall similarity.

**Key Metrics:**
- Text Similarity: {similarity_metrics.get('overall_similarity', 0)}%
- Word Overlap: {similarity_metrics.get('word_similarity', 0)}%
- Length Similarity: {similarity_metrics.get('length_similarity', 0)}%

**Recommendation:** {"Review carefully for critical differences" if overall_sim < 70 else "Documents are quite similar but verify key clauses"}
"""
            
            return summary
            
        except Exception as e:
            return f"Error generating summary: {str(e)}"
    
    def generate_comparison_report(self, comparison_results: Dict) -> str:
        """Generate a comprehensive comparison report."""
        try:
            report = f"""# Document Comparison Report

## Documents Compared
- **Document 1:** {comparison_results['document1_name']}
- **Document 2:** {comparison_results['document2_name']}

## Executive Summary
{comparison_results['comparison_summary']}

## Detailed Analysis
{comparison_results['ai_analysis']}

## Key Differences
"""
            
            if comparison_results['key_differences']:
                for i, diff in enumerate(comparison_results['key_differences'], 1):
                    report += f"""
### {i}. {diff.get('title', 'Difference')}
- **Category:** {diff.get('category', 'N/A')}
- **Impact Level:** {diff.get('impact', 'N/A')}
- **Document 1:** {diff.get('document1', 'N/A')}
- **Document 2:** {diff.get('document2', 'N/A')}
- **Explanation:** {diff.get('explanation', 'N/A')}
"""
            else:
                report += "\nNo significant differences identified."
            
            report += f"""

## Similarity Metrics
- Overall Similarity: {comparison_results['similarity_metrics'].get('overall_similarity', 0)}%
- Word Overlap: {comparison_results['similarity_metrics'].get('word_similarity', 0)}%
- Length Similarity: {comparison_results['similarity_metrics'].get('length_similarity', 0)}%

---
*Report generated by LegalDoc AI*
"""
            
            return report
            
        except Exception as e:
            return f"Error generating report: {str(e)}"