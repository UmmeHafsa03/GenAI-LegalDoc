import os
from typing import List, Dict
from google import genai
from google.genai import types

class QnAEngine:
    """Question-answering engine for legal documents using Google Gemini."""
    
    def __init__(self):
        # Initialize Gemini client
        api_key = os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable not set")
        
        self.client = genai.Client(api_key=api_key)
        self.model = "gemini-2.5-pro"
        
        # Initialize conversation context
        self.conversation_history = []
    
    def answer_question(self, document_text: str, question: str) -> str:
        """
        Answer a question about the legal document.
        
        Args:
            document_text: The full text of the legal document
            question: User's question about the document
            
        Returns:
            str: AI-generated answer
        """
        try:
            # Create context-aware prompt
            prompt = self._create_qa_prompt(document_text, question)
            
            # Generate answer using Gemini
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.4,
                    max_output_tokens=1200
                )
            )
            
            if response.text:
                answer = response.text.strip()
                
                # Store in conversation history
                self.conversation_history.append({
                    'question': question,
                    'answer': answer
                })
                
                return answer
            else:
                return "I'm sorry, I couldn't generate an answer to your question. Please try rephrasing it."
                
        except Exception as e:
            raise Exception(f"Error generating answer: {str(e)}")
    
    def _create_qa_prompt(self, document_text: str, question: str) -> str:
        """Create context-aware prompt for question answering."""
        
        # Include recent conversation history for context
        context = ""
        if self.conversation_history:
            context = "\nPrevious conversation:\n"
            for qa in self.conversation_history[-3:]:  # Last 3 exchanges
                context += f"Q: {qa['question']}\nA: {qa['answer']}\n\n"
        
        prompt = f"""You are a legal expert AI assistant. Answer the following question about the legal document provided. 

Guidelines for your answer:
- Be accurate and based only on the document content
- Use clear, non-technical language when possible
- If the information isn't in the document, say so clearly
- Provide specific references to relevant sections when applicable
- Be helpful and comprehensive but concise
- If the question involves legal interpretation, mention that consulting a lawyer is recommended

{context}

Legal Document:
{document_text}

Question: {question}

Answer:"""
        
        return prompt
    
    def get_suggested_questions(self, document_text: str) -> List[str]:
        """
        Generate suggested questions based on the document content.
        
        Args:
            document_text: The full text of the legal document
            
        Returns:
            List[str]: List of suggested questions
        """
        try:
            prompt = f"""Based on the following legal document, suggest 5-7 relevant questions that someone might want to ask about it. 

The questions should:
- Cover key aspects of the document
- Be practical and useful
- Use clear, simple language
- Address common concerns people have about legal documents

Legal Document:
{document_text}

Suggested Questions (one per line, starting with "- "):"""

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.5,
                    max_output_tokens=600
                )
            )
            
            if response.text:
                # Parse questions from response
                lines = response.text.strip().split('\n')
                questions = []
                for line in lines:
                    line = line.strip()
                    if line.startswith('- '):
                        questions.append(line[2:].strip())
                    elif line and not line.startswith('Suggested') and '?' in line:
                        questions.append(line.strip())
                
                return questions[:7]  # Return max 7 questions
            else:
                return self._get_default_questions()
                
        except Exception as e:
            print(f"Error generating suggested questions: {e}")
            return self._get_default_questions()
    
    def _get_default_questions(self) -> List[str]:
        """Return default questions for legal documents."""
        return [
            "What are the main obligations of each party?",
            "What are the termination conditions?",
            "What are the payment terms and deadlines?",
            "Are there any liability limitations?",
            "How are disputes resolved?",
            "What happens if someone breaches the contract?",
            "Are there any confidentiality requirements?"
        ]
    
    def clear_conversation_history(self):
        """Clear the conversation history."""
        self.conversation_history = []
    
    def get_conversation_summary(self) -> str:
        """Get a summary of the current conversation."""
        if not self.conversation_history:
            return "No questions asked yet."
        
        try:
            # Create summary of conversation
            conversation_text = ""
            for qa in self.conversation_history:
                conversation_text += f"Q: {qa['question']}\nA: {qa['answer']}\n\n"
            
            prompt = f"""Summarize the following conversation about a legal document. Focus on the key topics discussed and main points covered.

Conversation:
{conversation_text}

Summary:"""

            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=500
                )
            )
            
            if response.text:
                return response.text.strip()
            else:
                return f"Discussed {len(self.conversation_history)} topics about the legal document."
                
        except Exception as e:
            return f"Conversation included {len(self.conversation_history)} questions and answers."
