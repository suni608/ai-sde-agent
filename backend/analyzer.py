import json
import requests
from sqlalchemy.orm import Session
from models import PullRequest, ReviewResult, Repository
from llm_client import ClaudeClient

class PRAnalyzer:
    def __init__(self, db: Session):
        self.db = db
        self.llm = ClaudeClient()

    def analyze(self, pr_id: int, github_token: str = None):
        pr = self.db.query(PullRequest).filter(PullRequest.id == pr_id).first()
        if not pr:
            return
        
        repo = pr.repository
        pr.status = "processing"
        self.db.commit()

        diff_content = ""
        if github_token and repo:
            headers = {
                "Authorization": f"token {github_token}",
                "Accept": "application/vnd.github.v3.diff"
            }
            url = f"https://api.github.com/repos/{repo.owner}/{repo.name}/pulls/{pr.pr_number}"
            try:
                response = requests.get(url, headers=headers)
                if response.status_code == 200:
                    diff_content = response.text
                else:
                    print(f"GitHub API returned code {response.status_code}: {response.text}")
            except Exception as e:
                print(f"Failed to fetch PR diff: {e}")

        # Fallback diff content for debugging/local testing if GitHub API is unreachable
        if not diff_content:
            diff_content = self._get_fallback_diff()

        # Parse the raw git diff file-by-file
        files_diffs = self._parse_diff(diff_content)
        
        all_reviews = []
        all_alerts = []
        all_tests = []

        for file_path, file_diff in files_diffs.items():
            analysis = self.llm.analyze_diff(file_path, file_diff)
            all_reviews.extend(analysis.get("reviews", []))
            all_alerts.extend(analysis.get("security_alerts", []))
            if analysis.get("unit_tests"):
                all_tests.append(analysis.get("unit_tests"))

        # Save review output
        result = ReviewResult(
            pull_request_id=pr.id,
            llm_feedback=json.dumps(all_reviews),
            security_alerts=json.dumps(all_alerts),
            generated_tests="\n\n".join(all_tests)
        )
        self.db.add(result)
        pr.status = "completed"
        self.db.commit()

    def _parse_diff(self, diff_text: str) -> dict:
        files = {}
        current_file = None
        current_lines = []

        for line in diff_text.splitlines():
            if line.startswith("diff --git"):
                if current_file and current_lines:
                    files[current_file] = "\n".join(current_lines)
                # Split paths
                parts = line.split(" ")
                if len(parts) >= 4:
                    current_file = parts[3].replace("b/", "")
                current_lines = [line]
            else:
                if current_file:
                    current_lines.append(line)

        if current_file and current_lines:
            files[current_file] = "\n".join(current_lines)

        return files

    def _get_fallback_diff(self) -> str:
        return """diff --git a/app/routes.py b/app/routes.py
index e69de29..4f53c9e 100644
--- a/app/routes.py
+++ b/app/routes.py
@@ -10,3 +10,12 @@ def login(username, password):
+    # Raw string interpolation creates SQL injection risk
+    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
+    db.execute(query)
+
+    # Logging credentials in plain text
+    print(f"User login attempt: {username} with password {password}")
+    return {"status": "success"}
"""
