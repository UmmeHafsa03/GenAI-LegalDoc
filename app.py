import streamlit as st
import os
import tempfile
import uuid
from pathlib import Path
import pandas as pd
from backend.utils.file_handler import FileHandler
from backend.modules.summarizer import DocumentSummarizer
from backend.modules.clause_extractor import ClauseExtractor
from backend.modules.qna_engine import QnAEngine
from backend.modules.document_comparator import DocumentComparator
from backend.database import db_manager

# Page configuration
st.set_page_config(
    page_title="LegalDoc AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state with database persistence
if 'user_session_id' not in st.session_state:
    st.session_state.user_session_id = str(uuid.uuid4())

# Initialize database and get user
@st.cache_resource
def init_database_and_user():
    # Ensure tables exist
    try:
        db_manager.create_tables()
    except Exception as e:
        st.error(f"Database initialization error: {e}")
        st.stop()
    
    # Get or create user
    return db_manager.get_or_create_user(st.session_state.user_session_id)

user = init_database_and_user()

# Initialize document-related session state
if 'current_document_id' not in st.session_state:
    st.session_state.current_document_id = None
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
    document_comparator = DocumentComparator()
    return file_handler, summarizer, clause_extractor, qna_engine, document_comparator

file_handler, summarizer, clause_extractor, qna_engine, document_comparator = init_modules()

# Header
st.title("⚖️ LegalDoc AI")
st.markdown("**Demystify legal documents with AI-powered analysis**")
st.divider()

# Sidebar navigation
with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Select Feature:",
        ["📄 Upload Documents", "📝 Summarization", "🔍 Key Clauses", "💬 Q&A", "🔀 Compare Documents", "📊 Session History"],
        index=0
    )
    
    st.divider()
    
    # Document status
    if st.session_state.document_name:
        st.success(f"✅ Document loaded: {st.session_state.document_name}")
        if st.button("🗑️ Clear Document"):
            st.session_state.document_text = ""
            st.session_state.document_name = ""
            st.session_state.current_document_id = None
            st.session_state.summary = ""
            st.session_state.clauses = []
            st.session_state.chat_history = []
            st.rerun()
    else:
        st.warning("📤 No document uploaded")
    
    st.divider()
    
    # Quick access to session history
    st.subheader("📊 Quick History")
    user_docs = db_manager.get_user_documents(user.id, limit=3)  # Show last 3 documents
    if user_docs:
        st.write(f"📁 {len(db_manager.get_user_documents(user.id))} documents analyzed")
        # Show last 3 documents
        for doc in user_docs:
            if st.button(f"📄 {doc.filename[:20]}...", key=f"load_{doc.id}"):
                st.session_state.current_document_id = doc.id
                st.session_state.document_text = doc.original_text
                st.session_state.document_name = doc.filename
                st.session_state.summary = doc.summary or ""
                st.session_state.clauses = doc.clauses or []
                # Load chat history
                st.session_state.chat_history = db_manager.get_chat_history(user.id, doc.id)
                st.rerun()
    else:
        st.write("📭 No documents yet")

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
                        # Save document to database
                        file_type = uploaded_file.name.split('.')[-1].lower()
                        file_size = len(uploaded_file.getvalue())
                        
                        document = db_manager.save_document(
                            user_id=user.id,
                            filename=uploaded_file.name,
                            text=extracted_text,
                            file_type=file_type,
                            file_size=file_size
                        )
                        
                        # Update session state
                        st.session_state.current_document_id = document.id
                        st.session_state.document_text = extracted_text
                        st.session_state.document_name = uploaded_file.name
                        st.session_state.summary = ""  # Reset analysis
                        st.session_state.clauses = []
                        st.session_state.chat_history = []
                        
                        st.success(f"✅ Successfully processed: {uploaded_file.name}")
                        st.info(f"📊 Document contains {len(extracted_text.split())} words")
                        st.info(f"💾 Document saved to session history")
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
                        
                        # Save summary to database
                        if st.session_state.current_document_id:
                            db_manager.update_document_analysis(
                                document_id=st.session_state.current_document_id,
                                summary=summary,
                                summary_type=summary_type.lower()
                            )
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
                        
                        # Save clauses to database
                        if st.session_state.current_document_id:
                            db_manager.update_document_analysis(
                                document_id=st.session_state.current_document_id,
                                clauses=clauses
                            )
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
        
        # Auto-load chat history if we have a current document but no chat history in session
        if (st.session_state.current_document_id and 
            not st.session_state.chat_history):
            chat_history_from_db = db_manager.get_chat_history(user.id, st.session_state.current_document_id)
            if chat_history_from_db:
                st.session_state.chat_history = chat_history_from_db
        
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
                        chat_entry = {
                            'question': question,
                            'answer': answer
                        }
                        st.session_state.chat_history.append(chat_entry)
                        
                        # Save to database
                        if st.session_state.current_document_id:
                            db_manager.save_chat_message(
                                user_id=user.id,
                                document_id=st.session_state.current_document_id,
                                question=question,
                                answer=answer
                            )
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

elif page == "🔀 Compare Documents":
    st.header("🔀 Document Comparison")
    st.markdown("**Compare two legal documents side-by-side and analyze differences**")
    
    # Initialize session state for comparison
    if 'comparison_results' not in st.session_state:
        st.session_state.comparison_results = None
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📄 Document 1")
        
        # Option to use current document or upload new one
        doc1_source = st.radio(
            "Document 1 Source:",
            ["Current Document", "Upload New", "Select from History"],
            key="doc1_source"
        )
        
        doc1_text = ""
        doc1_name = ""
        
        if doc1_source == "Current Document":
            if st.session_state.document_text:
                doc1_text = st.session_state.document_text
                doc1_name = st.session_state.document_name
                st.success(f"✅ Using: {doc1_name}")
            else:
                st.warning("⚠️ No current document. Please upload one first.")
        
        elif doc1_source == "Upload New":
            doc1_file = st.file_uploader(
                "Upload Document 1",
                type=['pdf', 'docx'],
                key="doc1_uploader"
            )
            
            if doc1_file:
                try:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{doc1_file.name.split('.')[-1]}") as tmp_file:
                        tmp_file.write(doc1_file.getvalue())
                        tmp_path = tmp_file.name
                    
                    doc1_text = file_handler.extract_text(tmp_path)
                    doc1_name = doc1_file.name
                    os.unlink(tmp_path)
                    
                    st.success(f"✅ Loaded: {doc1_name}")
                    st.info(f"📊 {len(doc1_text.split())} words")
                    
                except Exception as e:
                    st.error(f"❌ Error processing document: {str(e)}")
        
        elif doc1_source == "Select from History":
            user_docs = db_manager.get_user_documents(user.id)
            if user_docs:
                doc1_selection = st.selectbox(
                    "Select Document 1:",
                    range(len(user_docs)),
                    format_func=lambda x: f"{user_docs[x].filename} ({user_docs[x].upload_time.strftime('%Y-%m-%d')})",
                    key="doc1_history"
                )
                
                if st.button("Load Document 1", key="load_doc1"):
                    selected_doc = user_docs[doc1_selection]
                    doc1_text = selected_doc.original_text
                    doc1_name = selected_doc.filename
                    st.success(f"✅ Loaded: {doc1_name}")
            else:
                st.warning("📭 No documents in history")
    
    with col2:
        st.subheader("📄 Document 2")
        
        doc2_source = st.radio(
            "Document 2 Source:",
            ["Upload New", "Select from History"],
            key="doc2_source"
        )
        
        doc2_text = ""
        doc2_name = ""
        
        if doc2_source == "Upload New":
            doc2_file = st.file_uploader(
                "Upload Document 2",
                type=['pdf', 'docx'],
                key="doc2_uploader"
            )
            
            if doc2_file:
                try:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{doc2_file.name.split('.')[-1]}") as tmp_file:
                        tmp_file.write(doc2_file.getvalue())
                        tmp_path = tmp_file.name
                    
                    doc2_text = file_handler.extract_text(tmp_path)
                    doc2_name = doc2_file.name
                    os.unlink(tmp_path)
                    
                    st.success(f"✅ Loaded: {doc2_name}")
                    st.info(f"📊 {len(doc2_text.split())} words")
                    
                except Exception as e:
                    st.error(f"❌ Error processing document: {str(e)}")
        
        elif doc2_source == "Select from History":
            user_docs = db_manager.get_user_documents(user.id)
            if user_docs:
                doc2_selection = st.selectbox(
                    "Select Document 2:",
                    range(len(user_docs)),
                    format_func=lambda x: f"{user_docs[x].filename} ({user_docs[x].upload_time.strftime('%Y-%m-%d')})",
                    key="doc2_history"
                )
                
                if st.button("Load Document 2", key="load_doc2"):
                    selected_doc = user_docs[doc2_selection]
                    doc2_text = selected_doc.original_text
                    doc2_name = selected_doc.filename
                    st.success(f"✅ Loaded: {doc2_name}")
            else:
                st.warning("📭 No documents in history")
    
    st.divider()
    
    # Comparison button and results
    if doc1_text and doc2_text and doc1_name and doc2_name:
        col_compare1, col_compare2, col_compare3 = st.columns([1, 2, 1])
        
        with col_compare2:
            if st.button("🔀 Compare Documents", type="primary", use_container_width=True):
                with st.spinner("Analyzing documents and generating comparison..."):
                    try:
                        comparison_results = document_comparator.compare_documents(
                            doc1_text, doc2_text, doc1_name, doc2_name
                        )
                        st.session_state.comparison_results = comparison_results
                        
                        # Save comparison to database if we have document IDs
                        if (hasattr(st.session_state, 'current_document_id') and 
                            st.session_state.current_document_id):
                            # Find document 2 ID if it's from history
                            doc2_id = None
                            if doc2_source == "Select from History":
                                doc2_id = user_docs[doc2_selection].id
                            
                            if doc2_id:
                                db_manager.save_document_comparison(
                                    st.session_state.current_document_id,
                                    doc2_id,
                                    comparison_results
                                )
                        
                    except Exception as e:
                        st.error(f"❌ Error comparing documents: {str(e)}")
    
    # Display comparison results
    if st.session_state.comparison_results:
        results = st.session_state.comparison_results
        
        st.header("📊 Comparison Results")
        
        # Summary metrics
        col_metric1, col_metric2, col_metric3 = st.columns(3)
        
        with col_metric1:
            similarity = results['similarity_metrics'].get('overall_similarity', 0)
            st.metric(
                "Overall Similarity",
                f"{similarity}%",
                help="How similar the documents are overall"
            )
        
        with col_metric2:
            word_sim = results['similarity_metrics'].get('word_similarity', 0)
            st.metric(
                "Word Overlap",
                f"{word_sim}%",
                help="Percentage of words that appear in both documents"
            )
        
        with col_metric3:
            length_sim = results['similarity_metrics'].get('length_similarity', 0)
            st.metric(
                "Length Similarity",
                f"{length_sim}%",
                help="How similar the document lengths are"
            )
        
        st.divider()
        
        # Tabs for different views
        tab1, tab2, tab3, tab4 = st.tabs(["📋 Summary", "🔍 Key Differences", "🤖 AI Analysis", "📄 Download Report"])
        
        with tab1:
            st.subheader("📋 Comparison Summary")
            st.markdown(results['comparison_summary'])
            
            # Quick stats
            st.subheader("📈 Document Statistics")
            col_stat1, col_stat2 = st.columns(2)
            
            with col_stat1:
                st.markdown(f"**{results['document1_name']}**")
                st.write(f"• Word Count: {results['similarity_metrics'].get('word_count_doc1', 'N/A'):,}")
                st.write(f"• Unique Words: {results['similarity_metrics'].get('unique_words_doc1', 'N/A'):,}")
            
            with col_stat2:
                st.markdown(f"**{results['document2_name']}**")
                st.write(f"• Word Count: {results['similarity_metrics'].get('word_count_doc2', 'N/A'):,}")
                st.write(f"• Unique Words: {results['similarity_metrics'].get('unique_words_doc2', 'N/A'):,}")
        
        with tab2:
            st.subheader("🔍 Key Differences")
            
            if results['key_differences']:
                for i, diff in enumerate(results['key_differences'], 1):
                    with st.expander(f"**{i}. {diff.get('title', 'Difference')}** - {diff.get('impact', 'Medium')} Impact"):
                        col_diff1, col_diff2 = st.columns(2)
                        
                        with col_diff1:
                            st.markdown(f"**📄 {results['document1_name']}**")
                            st.write(diff.get('document1', 'N/A'))
                        
                        with col_diff2:
                            st.markdown(f"**📄 {results['document2_name']}**")
                            st.write(diff.get('document2', 'N/A'))
                        
                        st.markdown(f"**Category:** {diff.get('category', 'N/A')}")
                        st.markdown(f"**Impact Level:** {diff.get('impact', 'N/A')}")
                        st.markdown(f"**Explanation:** {diff.get('explanation', 'N/A')}")
            else:
                st.info("🎯 No significant differences identified between the documents.")
        
        with tab3:
            st.subheader("🤖 AI Analysis")
            st.markdown(results['ai_analysis'])
        
        with tab4:
            st.subheader("📄 Download Comparison Report")
            
            # Generate comprehensive report
            if st.button("📄 Generate Report", type="secondary"):
                with st.spinner("Generating comprehensive report..."):
                    try:
                        report = document_comparator.generate_comparison_report(results)
                        
                        st.download_button(
                            label="📥 Download Report",
                            data=report,
                            file_name=f"comparison_{results['document1_name']}_vs_{results['document2_name']}.md",
                            mime="text/markdown"
                        )
                        
                        st.success("✅ Report generated! Click download to save.")
                        
                    except Exception as e:
                        st.error(f"❌ Error generating report: {str(e)}")
    
    elif not (doc1_text and doc2_text):
        st.info("👆 Load two documents to start comparison")

elif page == "📊 Session History":
    st.header("📊 Session History")
    st.markdown("**Manage your document analysis history and previous sessions**")
    
    # Get user documents from database
    user_docs = db_manager.get_user_documents(user.id)
    
    if not user_docs:
        st.info("📭 No documents in your history yet. Upload a document to get started!")
    else:
        st.success(f"📁 Found {len(user_docs)} documents in your history")
        
        # Display documents in a table
        docs_data = []
        for doc in user_docs:
            docs_data.append({
                "📄 Document": doc.filename,
                "📅 Upload Date": doc.upload_time.strftime("%Y-%m-%d %H:%M"),
                "📊 Type": doc.file_type.upper(),
                "💭 Summary": "✅" if doc.summary else "❌",
                "🔍 Clauses": "✅" if doc.clauses else "❌",
                "💬 Chat": len(db_manager.get_chat_history(user.id, doc.id)) > 0
            })
        
        df = pd.DataFrame(docs_data)
        st.dataframe(df, use_container_width=True)
        
        st.divider()
        
        # Document management section
        st.subheader("🗂️ Document Management")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**📖 View Document Details**")
            if user_docs:
                selected_doc_index = st.selectbox(
                    "Select a document to view:",
                    range(len(user_docs)),
                    format_func=lambda x: f"{user_docs[x].filename} ({user_docs[x].upload_time.strftime('%Y-%m-%d')})"
                )
                
                if st.button("👁️ View Details", type="primary"):
                    selected_doc = user_docs[selected_doc_index]
                    
                    st.subheader(f"📄 {selected_doc.filename}")
                    
                    # Document info
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.metric("📊 File Type", selected_doc.file_type.upper())
                        st.metric("📏 File Size", f"{selected_doc.file_size_bytes or 0:,} bytes")
                    with col_b:
                        st.metric("📅 Upload Date", selected_doc.upload_time.strftime("%Y-%m-%d %H:%M"))
                        st.metric("🔤 Word Count", f"{len(selected_doc.original_text.split()):,}")
                    
                    # Summary
                    if selected_doc.summary:
                        st.subheader("📝 Summary")
                        st.markdown(selected_doc.summary)
                    
                    # Clauses
                    if selected_doc.clauses:
                        st.subheader("🔍 Key Clauses")
                        for clause in selected_doc.clauses:
                            with st.expander(f"{clause.get('type', 'Unknown')} - {clause.get('importance', 'Medium')}"):
                                st.markdown(f"**Content:** {clause.get('content', 'N/A')}")
                                st.markdown(f"**Analysis:** {clause.get('analysis', 'N/A')}")
                    
                    # Chat history
                    chat_history = db_manager.get_chat_history(user.id, selected_doc.id)
                    if chat_history:
                        st.subheader("💬 Chat History")
                        for chat in chat_history:
                            st.markdown(f"**Q:** {chat['question']}")
                            st.markdown(f"**A:** {chat['answer']}")
                            st.markdown("---")
        
        with col2:
            st.markdown("**📥 Load Document**")
            st.markdown("Load a previous document to continue analysis")
            
            if user_docs:
                load_doc_index = st.selectbox(
                    "Select document to load:",
                    range(len(user_docs)),
                    format_func=lambda x: f"{user_docs[x].filename}",
                    key="load_selector"
                )
                
                if st.button("🔄 Load Document", type="secondary"):
                    load_doc = user_docs[load_doc_index]
                    
                    # Update session state
                    st.session_state.current_document_id = load_doc.id
                    st.session_state.document_text = load_doc.original_text
                    st.session_state.document_name = load_doc.filename
                    st.session_state.summary = load_doc.summary or ""
                    st.session_state.clauses = load_doc.clauses or []
                    st.session_state.chat_history = db_manager.get_chat_history(user.id, load_doc.id)
                    
                    st.success(f"✅ Loaded: {load_doc.filename}")
                    st.info("🔄 Document loaded! Switch to other tabs to continue analysis.")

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
