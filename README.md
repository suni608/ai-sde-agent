# Git-Review.AI: AI-Powered Software Engineering Agent

An autonomous code review and testing agent that integrates directly with GitHub Webhooks. Built with **FastAPI** (Backend), **Claude 3.5 Sonnet** (LLM), and a custom responsive **HTML/Vanilla CSS Dashboard** (Frontend).

## 🚀 Key Features
* **Automated Pull Request Code Review:** Reads incoming pull request diffs, checks code smells/bugs, and suggests line-by-line improvements.
* **Security Auditor:** Scan diffs for credentials leakage, SQL injections, OWASP vulnerabilities, and bad security practices.
* **AI Unit Test Generation:** Automatically writes unit tests covering code changes.
* **Responsive Admin Dashboard:** Provides a clear summary of repositories, pull requests, active alerts, and code comparison.
* **Webhook Simulator:** Run mock evaluations directly from the UI without needing external network setup.

---

## 🛠️ Tech Stack
* **Backend:** FastAPI, SQLAlchemy, Pydantic, Anthropic Claude SDK
* **Database:** SQLite (Default, SQLite file is generated automatically) / PostgreSQL supported
* **Frontend:** Single Page Application (HTML, Vanilla CSS, JavaScript) served statically via FastAPI

---

## 💻 Local Setup & Running

### 1. Prerequisites
Ensure you have **Python 3.8+** installed on your system.

### 2. Install Dependencies
Navigate to the `backend` folder and install requirements:
```bash
cd backend
pip install -r requirements.txt
```

### 3. Environment Variables Setup
Copy the environment template file:
```bash
copy .env.example .env
```
Open `.env` and fill in your details:
* `ANTHROPIC_API_KEY`: Your Anthropic API Key (to enable live Claude 3.5 Sonnet processing. If omitted, the agent defaults to high-quality mock responses).
* `GITHUB_WEBHOOK_SECRET`: Secure webhook verification key.

### 4. Start the Application Server
Run the FastAPI application from the `backend/` directory using Uvicorn:
```bash
uvicorn main:app --reload
```
Once started, the backend server will run at: **`http://127.0.0.1:8000`**.

### 5. Access the Dashboard
Open your web browser and navigate to:
👉 **`http://127.0.0.1:8000/dashboard`**

You will be greeted with the Git-Review.AI Dashboard!

---

## 🧪 Testing and Simulation

To test the end-to-end integration without setting up GitHub:
1. Click the **"Simulate New PR webhook"** button on the top right of the dashboard.
2. The UI will send a mock payload representing a new PR (`Refactor login query & patch auth middleware`) to the FastAPI webhook endpoint.
3. The background worker will trigger. If an `ANTHROPIC_API_KEY` is present, it will consult Claude 3.5 Sonnet to evaluate the PR diff; otherwise, it will log a detailed mock audit.
4. After 2-3 seconds, the table will auto-refresh, allowing you to click **"View Analysis"** and inspect Code Reviews, Security Alerts, and generated Unit Tests!
