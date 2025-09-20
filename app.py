import streamlit as st
import os
import tempfile
from pathlib import Path
import pandas as pd
from backend.utils.file_handler import FileHandler
from backend.modules.summarizer import DocumentSummarizer
from backend.modules.clause_extractor import ClauseExtractor
from backend.modules.qna_engine import QnAEngine

# Page configuration
st.set_page_config(
    page_title="LegalDoc AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'document_text' not in st.session_state:
    st.session_state.document_text = ""
if 'document_name' not in st.session_state:
    st.session_state.document_name = ""
if 'summary' not in st.session_state:
    st.session_state.summary = ""
if 'clauses' not in st.session_state:
    st.session_state.clauses = []
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

# Initialize backend modules
@st.cache_resource
def init_modules():
    file_handler = FileHandler()
    summarizer = DocumentSummarizer()
    clause_extractor = ClauseExtractor()
    qna_engine = QnAEngine()
    return file_handler, summarizer, clause_extractor, qna_engine

file_handler, summarizer, clause_extractor, qna_engine = init_modules()

# Header
st.title("⚖️ LegalDoc AI")
st.markdown("**Demystify legal documents with AI-powered analysis**")
st.divider()

# Sidebar navigation
with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Select Feature:",
        ["📄 Upload Documents", "📝 Summarization", "🔍 Key Clauses", "💬 Q&A"],
        index=0
    )
    
    st.divider()
    
    # Document status
    if st.session_state.document_name:
        st.success(f"✅ Document loaded: {st.session_state.document_name}")
        if st.button("🗑️ Clear Document"):
            st.session_state.document_text = ""
            st.session_state.document_name = ""
            st.session_state.summary = ""
            st.session_state.clauses = []
            st.session_state.chat_history = []
            st.rerun()
    else:
        st.warning("📤 No document uploaded")

# Main content area
if page == "📄 Upload Documents":
    st.header("📄 Upload Legal Documents")
    st.markdown("Upload PDF or DOCX files to begin analysis")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_file = st.file_uploader(
            "Choose a legal document",
            type=['pdf', 'docx'],
            help="Supported formats: PDF, DOCX"
        )
        
        if uploaded_file is not None:
            with st.spinner("Processing document..."):
                try:
                    # Save uploaded file temporarily
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{uploaded_file.name.split('.')[-1]}") as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_path = tmp_file.name
                    
                    # Extract text
                    extracted_text = file_handler.extract_text(tmp_path)
                    
                    if extracted_text.strip():
                        st.session_state.document_text = extracted_text
                        st.session_state.document_name = uploaded_file.name
                        st.session_state.summary = ""  # Reset analysis
                        st.session_state.clauses = []
                        st.session_state.chat_history = []
                        
                        st.success(f"✅ Successfully processed: {uploaded_file.name}")
                        st.info(f"📊 Document contains {len(extracted_text.split())} words")
                    else:
                        st.error("❌ Could not extract text from the document")
                    
                    # Cleanup temp file
                    os.unlink(tmp_path)
                    
                except Exception as e:
                    st.error(f"❌ Error processing document: {str(e)}")
    
    with col2:
        st.info("**Supported Document Types:**\n- Legal contracts\n- Terms of service\n- Privacy policies\n- Legal agreements\n- Court documents")
    
    # Display extracted text preview
    if st.session_state.document_text:
        st.subheader("📖 Document Preview")
        with st.expander("View extracted text", expanded=False):
            st.text_area(
                "Document content:",
                value=st.session_state.document_text[:2000] + ("..." if len(st.session_state.document_text) > 2000 else ""),
                height=200,
                disabled=True
            )

elif page == "📝 Summarization":
    st.header("📝 Document Summarization")
    
    if not st.session_state.document_text:
        st.warning("⚠️ Please upload a document first")
    else:
        st.markdown(f"**Document:** {st.session_state.document_name}")
        
        col1, col2 = st.columns([3, 1])
        
        with col2:
            summary_type = st.selectbox(
                "Summary Type:",
                ["Concise", "Detailed", "Key Points"]
            )
            
            if st.button("🔄 Generate Summary", type="primary"):
                with st.spinner("Generating AI summary..."):
                    try:
                        summary = summarizer.summarize_document(
                            st.session_state.document_text,
                            summary_type.lower()
                        )
                        st.session_state.summary = summary
                    except Exception as e:
                        st.error(f"❌ Error generating summary: {str(e)}")
        
        with col1:
            if st.session_state.summary:
                st.subheader("📋 AI-Generated Summary")
                st.markdown(st.session_state.summary)
                
                # Download summary
                if st.download_button(
                    label="📥 Download Summary",
                    data=st.session_state.summary,
                    file_name=f"summary_{st.session_state.document_name}.txt",
                    mime="text/plain"
                ):
                    st.success("✅ Summary downloaded!")
            else:
                st.info("👆 Click 'Generate Summary' to analyze the document")

elif page == "🔍 Key Clauses":
    st.header("🔍 Key Legal Clauses")
    
    if not st.session_state.document_text:
        st.warning("⚠️ Please upload a document first")
    else:
        st.markdown(f"**Document:** {st.session_state.document_name}")
        
        col1, col2 = st.columns([3, 1])
        
        with col2:
            clause_types = st.multiselect(
                "Clause Types to Extract:",
                ["Liability", "Termination", "Payment", "Confidentiality", "Dispute Resolution", "Force Majeure"],
                default=["Liability", "Termination", "Payment"]
            )
            
            if st.button("🔍 Extract Clauses", type="primary"):
                with st.spinner("Extracting key clauses..."):
                    try:
                        clauses = clause_extractor.extract_clauses(
                            st.session_state.document_text,
                            clause_types
                        )
                        st.session_state.clauses = clauses
                    except Exception as e:
                        st.error(f"❌ Error extracting clauses: {str(e)}")
        
        with col1:
            if st.session_state.clauses:
                st.subheader("📑 Extracted Clauses")
                
                for i, clause in enumerate(st.session_state.clauses):
                    with st.expander(f"**{clause['type']}** - {clause['importance']}", expanded=True):
                        st.markdown(f"**Content:** {clause['content']}")
                        st.markdown(f"**Analysis:** {clause['analysis']}")
                        
                        # Risk level indicator
                        risk_color = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}.get(clause['risk_level'], "⚪")
                        st.markdown(f"**Risk Level:** {risk_color} {clause['risk_level']}")
                
                # Download clauses
                clauses_text = "\n\n".join([
                    f"**{clause['type']} - {clause['importance']}**\n"
                    f"Content: {clause['content']}\n"
                    f"Analysis: {clause['analysis']}\n"
                    f"Risk Level: {clause['risk_level']}"
                    for clause in st.session_state.clauses
                ])
                
                if st.download_button(
                    label="📥 Download Clauses",
                    data=clauses_text,
                    file_name=f"clauses_{st.session_state.document_name}.txt",
                    mime="text/plain"
                ):
                    st.success("✅ Clauses downloaded!")
            else:
                st.info("👆 Click 'Extract Clauses' to analyze the document")

elif page == "💬 Q&A":
    st.header("💬 Document Q&A")
    
    if not st.session_state.document_text:
        st.warning("⚠️ Please upload a document first")
    else:
        st.markdown(f"**Document:** {st.session_state.document_name}")
        
        # Chat interface
        st.subheader("🤖 Ask questions about your document")
        
        # Display chat history
        for chat in st.session_state.chat_history:
            with st.chat_message("user"):
                st.write(chat['question'])
            with st.chat_message("assistant"):
                st.write(chat['answer'])
        
        # Chat input
        if question := st.chat_input("Ask a question about the document..."):
            # Display user question
            with st.chat_message("user"):
                st.write(question)
            
            # Generate and display answer
            with st.chat_message("assistant"):
                with st.spinner("Analyzing document..."):
                    try:
                        answer = qna_engine.answer_question(
                            st.session_state.document_text,
                            question
                        )
                        st.write(answer)
                        
                        # Add to chat history
                        st.session_state.chat_history.append({
                            'question': question,
                            'answer': answer
                        })
                    except Exception as e:
                        st.error(f"❌ Error generating answer: {str(e)}")
        
        # Clear chat history
        if st.session_state.chat_history and st.button("🗑️ Clear Chat History"):
            st.session_state.chat_history = []
            st.rerun()
        
        # Suggested questions
        if not st.session_state.chat_history:
            st.subheader("💡 Suggested Questions")
            suggestions = [
                "What are the main obligations in this document?",
                "What are the termination conditions?",
                "What are the payment terms?",
                "Are there any liability limitations?",
                "What happens in case of a dispute?"
            ]
            
            for suggestion in suggestions:
                if st.button(f"❓ {suggestion}", key=f"suggestion_{suggestion[:20]}"):
                    st.session_state.suggested_question = suggestion
                    st.rerun()

# Footer
st.divider()
st.markdown(
    """
    <div style='text-align: center; color: gray;'>
        ⚖️ LegalDoc AI - Powered by Google Gemini | Hackathon Demo
    </div>
    """,
    unsafe_allow_html=True
)
