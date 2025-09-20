import os
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from typing import Optional, List, Dict, Any

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable not set")

# SQLAlchemy setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    """User table for session management."""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(255), unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="user", cascade="all, delete-orphan")

class Document(Base):
    """Document storage table."""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_text = Column(Text, nullable=False)
    file_type = Column(String(10), nullable=False)  # pdf, docx, txt, rtf
    file_size_bytes = Column(Integer)
    upload_time = Column(DateTime, default=datetime.utcnow)
    
    # Analysis results
    summary = Column(Text)
    summary_type = Column(String(50))  # concise, detailed, key_points
    clauses = Column(JSON)  # Store extracted clauses as JSON
    document_insights = Column(JSON)  # Store AI insights as JSON
    
    # Relationships
    user = relationship("User", back_populates="documents")
    chat_sessions = relationship("ChatSession", back_populates="document", cascade="all, delete-orphan")
    comparisons = relationship("DocumentComparison", 
                             foreign_keys="DocumentComparison.document1_id",
                             back_populates="document1")

class ChatSession(Base):
    """Chat/Q&A session storage."""
    __tablename__ = "chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="chat_sessions")
    document = relationship("Document", back_populates="chat_sessions")
    messages = relationship("ChatMessage", back_populates="session", cascade="all, delete-orphan")

class ChatMessage(Base):
    """Individual chat messages."""
    __tablename__ = "chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("chat_sessions.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    session = relationship("ChatSession", back_populates="messages")

class DocumentComparison(Base):
    """Document comparison results."""
    __tablename__ = "document_comparisons"
    
    id = Column(Integer, primary_key=True, index=True)
    document1_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    document2_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    comparison_results = Column(JSON)  # Store comparison analysis as JSON
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    document1 = relationship("Document", foreign_keys=[document1_id], back_populates="comparisons")
    document2 = relationship("Document", foreign_keys=[document2_id])

class Report(Base):
    """Generated reports storage."""
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    report_type = Column(String(50), nullable=False)  # summary, clauses, qa_session, comparison
    format_type = Column(String(10), nullable=False)  # pdf, docx, json
    file_path = Column(String(500))  # Path to generated report file
    created_at = Column(DateTime, default=datetime.utcnow)

# Database operations class
class DatabaseManager:
    """Database operations manager."""
    
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
    
    def create_tables(self):
        """Create all database tables."""
        Base.metadata.create_all(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get database session."""
        return self.SessionLocal()
    
    def get_or_create_user(self, session_id: str) -> User:
        """Get existing user or create new one."""
        session = self.get_session()
        try:
            user = session.query(User).filter(User.session_id == session_id).first()
            if not user:
                user = User(session_id=session_id)
                session.add(user)
                session.commit()
                session.refresh(user)
            else:
                # Update last active time
                user.last_active = datetime.utcnow()
                session.commit()
            return user
        finally:
            session.close()
    
    def save_document(self, user_id: int, filename: str, text: str, file_type: str, 
                     file_size: int = None) -> Document:
        """Save uploaded document."""
        session = self.get_session()
        try:
            document = Document(
                user_id=user_id,
                filename=filename,
                original_text=text,
                file_type=file_type,
                file_size_bytes=file_size
            )
            session.add(document)
            session.commit()
            session.refresh(document)
            return document
        finally:
            session.close()
    
    def update_document_analysis(self, document_id: int, summary: str = None, 
                               summary_type: str = None, clauses: List[Dict] = None,
                               insights: Dict = None):
        """Update document with analysis results."""
        session = self.get_session()
        try:
            document = session.query(Document).filter(Document.id == document_id).first()
            if document:
                if summary:
                    document.summary = summary
                    document.summary_type = summary_type
                if clauses:
                    document.clauses = clauses
                if insights:
                    document.document_insights = insights
                session.commit()
        finally:
            session.close()
    
    def save_chat_message(self, user_id: int, document_id: int, question: str, answer: str):
        """Save chat message to database."""
        session = self.get_session()
        try:
            # Get or create chat session
            chat_session = session.query(ChatSession).filter(
                ChatSession.user_id == user_id,
                ChatSession.document_id == document_id
            ).first()
            
            if not chat_session:
                chat_session = ChatSession(user_id=user_id, document_id=document_id)
                session.add(chat_session)
                session.commit()
                session.refresh(chat_session)
            
            # Add message
            message = ChatMessage(
                session_id=chat_session.id,
                question=question,
                answer=answer
            )
            session.add(message)
            session.commit()
        finally:
            session.close()
    
    def get_user_documents(self, user_id: int, limit: int = None) -> List[Document]:
        """Get all documents for a user, ordered by upload time descending."""
        session = self.get_session()
        try:
            query = session.query(Document).filter(Document.user_id == user_id).order_by(Document.upload_time.desc())
            if limit:
                query = query.limit(limit)
            return query.all()
        finally:
            session.close()
    
    def get_chat_history(self, user_id: int, document_id: int) -> List[Dict]:
        """Get chat history for a document."""
        session = self.get_session()
        try:
            chat_session = session.query(ChatSession).filter(
                ChatSession.user_id == user_id,
                ChatSession.document_id == document_id
            ).first()
            
            if not chat_session:
                return []
            
            messages = session.query(ChatMessage).filter(
                ChatMessage.session_id == chat_session.id
            ).order_by(ChatMessage.timestamp).all()
            
            return [
                {
                    'question': msg.question,
                    'answer': msg.answer,
                    'timestamp': msg.timestamp.isoformat()
                }
                for msg in messages
            ]
        finally:
            session.close()
    
    def save_document_comparison(self, doc1_id: int, doc2_id: int, comparison_results: Dict):
        """Save document comparison results."""
        session = self.get_session()
        try:
            comparison = DocumentComparison(
                document1_id=doc1_id,
                document2_id=doc2_id,
                comparison_results=comparison_results
            )
            session.add(comparison)
            session.commit()
            return comparison.id
        finally:
            session.close()
    
    def get_document_comparisons(self, user_id: int) -> List[Dict]:
        """Get all document comparisons for a user (where both documents belong to the user)."""
        session = self.get_session()
        try:
            # Get all comparisons and filter to ensure both documents belong to the user
            all_comparisons = session.query(DocumentComparison).all()
            
            results = []
            for comp in all_comparisons:
                doc1 = session.query(Document).filter(Document.id == comp.document1_id).first()
                doc2 = session.query(Document).filter(Document.id == comp.document2_id).first()
                
                # Only include if both documents belong to the user
                if doc1 and doc2 and doc1.user_id == user_id and doc2.user_id == user_id:
                    results.append({
                        'id': comp.id,
                        'document1_name': doc1.filename,
                        'document2_name': doc2.filename,
                        'created_at': comp.created_at,
                        'comparison_results': comp.comparison_results
                    })
            
            return results
        finally:
            session.close()

# Global database manager instance
db_manager = DatabaseManager()