from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import tempfile
from pathlib import Path

from modules.summarizer import DocumentSummarizer
from modules.clause_extractor import ClauseExtractor
from modules.qna_engine import QnAEngine
from utils.file_handler import FileHandler

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable Cross-Origin Resource Sharing

# Initialize backend modules
file_handler = FileHandler()
summarizer = DocumentSummarizer()
clause_extractor = ClauseExtractor()
qna_engine = QnAEngine()

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "LegalDoc AI Backend"})

@app.route('/upload', methods=['POST'])
def upload_document():
    """Handle document upload and text extraction."""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400
        
        file = request.files['file']
        if not file.filename or file.filename == '':
            return jsonify({"error": "No file selected"}), 400
        
        # Check file format
        if not file_handler.is_supported_format(file.filename):
            return jsonify({"error": "Unsupported file format"}), 400
        
        # Save file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=f".{file.filename.split('.')[-1]}") as tmp_file:
            file.save(tmp_file.name)
            tmp_path = tmp_file.name
        
        # Extract text
        extracted_text = file_handler.extract_text(tmp_path)
        file_info = file_handler.get_file_info(tmp_path)
        
        # Cleanup
        os.unlink(tmp_path)
        
        return jsonify({
            "success": True,
            "filename": file.filename,
            "text": extracted_text,
            "file_info": file_info
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/summarize', methods=['POST'])
def summarize_document():
    """Generate document summary."""
    try:
        data = request.get_json()
        
        if 'text' not in data:
            return jsonify({"error": "Document text required"}), 400
        
        document_text = data['text']
        summary_type = data.get('summary_type', 'concise')
        
        summary = summarizer.summarize_document(document_text, summary_type)
        insights = summarizer.get_document_insights(document_text)
        
        return jsonify({
            "success": True,
            "summary": summary,
            "insights": insights
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/extract-clauses', methods=['POST'])
def extract_clauses():
    """Extract key legal clauses."""
    try:
        data = request.get_json()
        
        if 'text' not in data:
            return jsonify({"error": "Document text required"}), 400
        
        document_text = data['text']
        clause_types = data.get('clause_types', ['liability', 'termination', 'payment'])
        
        clauses = clause_extractor.extract_clauses(document_text, clause_types)
        
        return jsonify({
            "success": True,
            "clauses": clauses
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/answer-question', methods=['POST'])
def answer_question():
    """Answer questions about the document."""
    try:
        data = request.get_json()
        
        if 'text' not in data or 'question' not in data:
            return jsonify({"error": "Document text and question required"}), 400
        
        document_text = data['text']
        question = data['question']
        
        answer = qna_engine.answer_question(document_text, question)
        
        return jsonify({
            "success": True,
            "answer": answer
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/suggested-questions', methods=['POST'])
def get_suggested_questions():
    """Get suggested questions for the document."""
    try:
        data = request.get_json()
        
        if 'text' not in data:
            return jsonify({"error": "Document text required"}), 400
        
        document_text = data['text']
        suggestions = qna_engine.get_suggested_questions(document_text)
        
        return jsonify({
            "success": True,
            "suggestions": suggestions
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/conversation-summary', methods=['GET'])
def get_conversation_summary():
    """Get summary of current Q&A conversation."""
    try:
        summary = qna_engine.get_conversation_summary()
        
        return jsonify({
            "success": True,
            "summary": summary
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/clear-conversation', methods=['POST'])
def clear_conversation():
    """Clear Q&A conversation history."""
    try:
        qna_engine.clear_conversation_history()
        
        return jsonify({
            "success": True,
            "message": "Conversation history cleared"
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Run the Flask API server
    app.run(host='0.0.0.0', port=8000, debug=True)
