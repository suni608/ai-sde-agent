import json
import os
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from db import engine, get_db, Base
from models import Repository, PullRequest, ReviewResult
from webhook import router as webhook_router

# Initialize SQLite database structures
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI SDE Agent Backend Service",
    description="FastAPI application serving webhooks and API interfaces for the dashboard",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Robust absolute path resolution for serving UI assets
backend_dir = os.path.dirname(os.path.abspath(__file__))
frontend_dir = os.path.abspath(os.path.join(backend_dir, "..", "frontend"))

app.mount("/frontend", StaticFiles(directory=frontend_dir), name="frontend")

app.include_router(webhook_router, prefix="/api")

@app.get("/")
def read_root():
    return {
        "status": "online",
        "service": "AI SDE Agent",
        "supported_hooks": ["pull_request", "ping"],
        "dashboard_url": "/dashboard"
    }

@app.get("/dashboard")
def get_dashboard():
    index_path = os.path.join(frontend_dir, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="Dashboard UI files not found")
    return FileResponse(index_path)


@app.get("/api/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db)):
    repo_count = db.query(Repository).count()
    pr_count = db.query(PullRequest).count()
    pending_pr_count = db.query(PullRequest).filter(PullRequest.status == "pending").count()
    completed_pr_count = db.query(PullRequest).filter(PullRequest.status == "completed").count()
    
    return {
        "repositories_linked": repo_count,
        "total_pr_analyzed": pr_count,
        "pending_pr": pending_pr_count,
        "completed_pr": completed_pr_count
    }

@app.get("/api/dashboard/repos")
def get_repositories(db: Session = Depends(get_db)):
    return db.query(Repository).all()

@app.get("/api/dashboard/prs")
def get_pull_requests(db: Session = Depends(get_db)):
    prs = db.query(PullRequest).order_by(PullRequest.created_at.desc()).all()
    results = []
    for pr in prs:
        # Fetch matching review results
        review_res = db.query(ReviewResult).filter(ReviewResult.pull_request_id == pr.id).first()
        review_count = 0
        security_count = 0
        if review_res:
            try:
                review_count = len(json.loads(review_res.llm_feedback or "[]"))
                security_count = len(json.loads(review_res.security_alerts or "[]"))
            except Exception:
                pass
        results.append({
            "id": pr.id,
            "pr_number": pr.pr_number,
            "title": pr.title,
            "source_branch": pr.source_branch,
            "target_branch": pr.target_branch,
            "status": pr.status,
            "created_at": pr.created_at.isoformat(),
            "repo_name": pr.repository.name if pr.repository else "Unknown",
            "repo_owner": pr.repository.owner if pr.repository else "Unknown",
            "review_issues": review_count,
            "security_alerts": security_count
        })
    return results

@app.get("/api/dashboard/pr/{pr_id}")
def get_pr_details(pr_id: int, db: Session = Depends(get_db)):
    pr = db.query(PullRequest).filter(PullRequest.id == pr_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="Pull Request record not found")
        
    result = db.query(ReviewResult).filter(ReviewResult.pull_request_id == pr.id).first()
    
    reviews = []
    security_alerts = []
    generated_tests = ""
    
    if result:
        try:
            reviews = json.loads(result.llm_feedback or "[]")
            security_alerts = json.loads(result.security_alerts or "[]")
            generated_tests = result.generated_tests or ""
        except Exception as e:
            print(f"Error parsing database analysis payloads: {e}")
            
    return {
        "pr": {
            "id": pr.id,
            "pr_number": pr.pr_number,
            "title": pr.title,
            "source_branch": pr.source_branch,
            "target_branch": pr.target_branch,
            "status": pr.status,
            "created_at": pr.created_at.isoformat(),
            "repo_name": pr.repository.name if pr.repository else "Unknown"
        },
        "reviews": reviews,
        "security_alerts": security_alerts,
        "generated_tests": generated_tests
    }
