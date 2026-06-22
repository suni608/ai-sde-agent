import hmac
import hashlib
import os
from fastapi import APIRouter, Header, Request, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from db import get_db
from models import Repository, PullRequest
from analyzer import PRAnalyzer

router = APIRouter()

GITHUB_WEBHOOK_SECRET = os.getenv("GITHUB_WEBHOOK_SECRET", "my_secret")

def verify_signature(payload: bytes, signature: str) -> bool:
    if not signature:
        return False
    try:
        sha_name, signature_hash = signature.split('=')
        if sha_name != 'sha256':
            return False
        mac = hmac.new(GITHUB_WEBHOOK_SECRET.encode(), msg=payload, digestmod=hashlib.sha256)
        return hmac.compare_digest(mac.hexdigest(), signature_hash)
    except:
        return False

@router.post("/webhook")
async def github_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str = Header(None),
    db: Session = Depends(get_db)
):
    payload = await request.body()
    
    # Signature checking verification
    if GITHUB_WEBHOOK_SECRET != "my_secret" and not verify_signature(payload, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    try:
        event_data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid payload")

    github_event = request.headers.get("X-GitHub-Event")

    if github_event == "ping":
        return {"message": "pong"}

    if github_event == "pull_request":
        action = event_data.get("action")
        # Run code evaluation when a pull request is created, updated, or reopened
        if action in ["opened", "synchronize", "reopened"]:
            pr_data = event_data.get("pull_request")
            repo_data = event_data.get("repository")
            
            if not pr_data or not repo_data:
                raise HTTPException(status_code=400, detail="Missing pull request metadata")

            # Check repo
            repo = db.query(Repository).filter(Repository.github_id == repo_data["id"]).first()
            if not repo:
                repo = Repository(
                    github_id=repo_data["id"],
                    name=repo_data["name"],
                    owner=repo_data["owner"]["login"]
                )
                db.add(repo)
                db.commit()
                db.refresh(repo)

            # Check PR
            pr = db.query(PullRequest).filter(
                PullRequest.repository_id == repo.id,
                PullRequest.pr_number == pr_data["number"]
            ).first()
            
            if not pr:
                pr = PullRequest(
                    repository_id=repo.id,
                    pr_number=pr_data["number"],
                    title=pr_data["title"],
                    source_branch=pr_data["head"]["ref"],
                    target_branch=pr_data["base"]["ref"],
                    status="pending"
                )
                db.add(pr)
                db.commit()
                db.refresh(pr)
            else:
                pr.status = "pending"
                db.commit()

            # Delegate analysis asynchronously
            analyzer = PRAnalyzer(db)
            github_token = os.getenv("GITHUB_TOKEN")
            background_tasks.add_task(analyzer.analyze, pr.id, github_token)

            return {
                "message": "GitHub Pull Request webhook parsed, analysis scheduled",
                "pr_number": pr.pr_number,
                "status": "pending"
            }

    return {"message": f"Event '{github_event}' ignored"}
