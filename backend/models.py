from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
import datetime
from db import Base

class Repository(Base):
    __tablename__ = "repositories"
    
    id = Column(Integer, primary_key=True, index=True)
    github_id = Column(Integer, unique=True, index=True)
    name = Column(String, index=True)
    owner = Column(String)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    pull_requests = relationship("PullRequest", back_populates="repository")

class PullRequest(Base):
    __tablename__ = "pull_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    repository_id = Column(Integer, ForeignKey("repositories.id"))
    pr_number = Column(Integer, index=True)
    title = Column(String)
    source_branch = Column(String)
    target_branch = Column(String)
    status = Column(String, default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    repository = relationship("Repository", back_populates="pull_requests")
    review_results = relationship("ReviewResult", back_populates="pull_request")

class ReviewResult(Base):
    __tablename__ = "review_results"
    
    id = Column(Integer, primary_key=True, index=True)
    pull_request_id = Column(Integer, ForeignKey("pull_requests.id"))
    llm_feedback = Column(Text)  # JSON-formatted string of reviews
    security_alerts = Column(Text)  # JSON-formatted string of security alerts
    generated_tests = Column(Text)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    pull_request = relationship("PullRequest", back_populates="review_results")
