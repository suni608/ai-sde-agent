// API Base URL Configuration
const API_URL = '';

document.addEventListener('DOMContentLoaded', () => {
    // Initial Data Fetch
    fetchSummary();
    fetchPRs();

    // Event Listeners
    document.getElementById('btn-close-overlay').addEventListener('click', closeOverlay);
    document.getElementById('btn-trigger-mock').addEventListener('click', simulateWebhook);
    document.getElementById('btn-copy-code').addEventListener('click', copyCodeToClipboard);

    // Tab switcher logic
    const tabs = document.querySelectorAll('.tab-btn');
    tabs.forEach(tab => {
        tab.addEventListener('click', (e) => {
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.remove('active'));
            
            tab.classList.add('active');
            const paneId = `tab-${tab.dataset.tab}`;
            document.getElementById(paneId).classList.add('active');
        });
    });
});

// Fetch Dashboard Summary Data
async function fetchSummary() {
    try {
        const res = await fetch(`${API_URL}/api/dashboard/summary`);
        if (res.ok) {
            const data = await res.json();
            document.getElementById('stat-repos').textContent = data.repositories_linked;
            document.getElementById('stat-prs').textContent = data.total_pr_analyzed;
            document.getElementById('stat-pending').textContent = data.pending_pr;
        }
    } catch (err) {
        console.error('Error fetching summary stats:', err);
    }
}

// Fetch PR Logs and populate Table
async function fetchPRs() {
    try {
        const res = await fetch(`${API_URL}/api/dashboard/prs`);
        if (res.ok) {
            const prs = await res.json();
            const tableBody = document.getElementById('pr-table-body');
            
            if (prs.length === 0) {
                tableBody.innerHTML = `
                    <tr>
                        <td colspan="7" class="loading-cell">No pull request analysis logged yet. Use the simulator to trigger one!</td>
                    </tr>
                `;
                return;
            }

            tableBody.innerHTML = '';
            prs.forEach(pr => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td>
                        <div class="pr-info-cell">
                            <h4>#${pr.pr_number} - ${pr.title}</h4>
                            <span>${new Date(pr.created_at).toLocaleString()}</span>
                        </div>
                    </td>
                    <td>${pr.repo_owner}/${pr.repo_name}</td>
                    <td>
                        <span class="branch-badge">${pr.source_branch}</span> &rarr; 
                        <span class="branch-badge">${pr.target_branch}</span>
                    </td>
                    <td><strong>${pr.review_issues}</strong> issues</td>
                    <td>
                        <span style="color: ${pr.security_alerts > 0 ? '#ef4444' : 'inherit'}">
                            <strong>${pr.security_alerts}</strong> alerts
                        </span>
                    </td>
                    <td>
                        <span class="badge ${pr.status}">${pr.status}</span>
                    </td>
                    <td>
                        <button class="btn btn-secondary btn-sm" onclick="viewPRDetails(${pr.id})">View Analysis</button>
                    </td>
                `;
                tableBody.appendChild(tr);
            });
        }
    } catch (err) {
        console.error('Error fetching PRs:', err);
    }
}

// Fetch specific PR details and open Sliding Panel
async function viewPRDetails(prId) {
    try {
        const res = await fetch(`${API_URL}/api/dashboard/pr/${prId}`);
        if (res.ok) {
            const data = await res.json();
            
            // Populate basic info
            document.getElementById('panel-pr-title').textContent = `#${data.pr.pr_number} - ${data.pr.title}`;
            document.getElementById('panel-pr-repo').textContent = data.pr.repo_name;
            
            const statusBadge = document.getElementById('panel-pr-status');
            statusBadge.className = `badge ${data.pr.status}`;
            statusBadge.textContent = data.pr.status;

            // Populate Code Reviews tab
            const reviewsContainer = document.getElementById('review-list-container');
            if (data.reviews.length === 0) {
                reviewsContainer.innerHTML = `<p style="color: var(--text-secondary);">No quality review suggestions returned.</p>`;
            } else {
                reviewsContainer.innerHTML = data.reviews.map(item => `
                    <div class="review-item">
                        <div class="review-item-header">
                            <span class="line-label">Line ${item.line_number}</span>
                            <span class="severity-tag ${item.severity}">${item.severity}</span>
                        </div>
                        <p class="review-issue">${item.issue}</p>
                        ${item.suggestion ? `<pre class="suggestion-box"><code>${item.suggestion}</code></pre>` : ''}
                    </div>
                `).join('');
            }

            // Populate Security alerts tab
            const securityContainer = document.getElementById('security-list-container');
            if (data.security_alerts.length === 0) {
                securityContainer.innerHTML = `
                    <div style="text-align: center; padding: 2rem; color: var(--status-success);">
                        <span style="font-size: 2rem;">✓</span>
                        <p style="margin-top: 0.5rem; font-weight: 500;">No security vulnerabilities detected by Claude.</p>
                    </div>
                `;
            } else {
                securityContainer.innerHTML = data.security_alerts.map(alert => `
                    <div class="review-item" style="border-left: 3px solid var(--status-danger);">
                        <div class="review-item-header">
                            <span class="severity-tag critical">${alert.severity}</span>
                        </div>
                        <p class="review-issue" style="font-weight: 600;">${alert.issue}</p>
                        ${alert.mitigation ? `<p style="font-size: 0.85rem; color: var(--text-secondary); margin-bottom: 0.5rem;">Mitigation:</p>
                        <pre class="suggestion-box" style="border-left-color: var(--status-danger);"><code>${alert.mitigation}</code></pre>` : ''}
                    </div>
                `).join('');
            }

            // Populate Unit Tests tab
            document.getElementById('code-test-container').textContent = data.generated_tests || "# No tests generated for this PR";

            // Open overlay
            document.getElementById('detail-overlay').classList.add('active');
        }
    } catch (err) {
        console.error('Error fetching PR details:', err);
    }
}

// Close Sliding Panel
function closeOverlay() {
    document.getElementById('detail-overlay').classList.remove('active');
}

// Simulate a GitHub webhook payload trigger for testing
async function simulateWebhook() {
    // Generate randomized numbers for testing diversity
    const prNumber = Math.floor(Math.random() * 1000) + 1;
    const mockPayload = {
        "action": "opened",
        "pull_request": {
            "number": prNumber,
            "title": `Refactor login query & patch auth middleware`,
            "head": { "ref": "feature/sec-fix" },
            "base": { "ref": "main" }
        },
        "repository": {
            "id": 998877,
            "name": "ecommerce-backend",
            "owner": { "login": "octocat" }
        }
    };

    try {
        const res = await fetch(`${API_URL}/api/webhook`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-GitHub-Event': 'pull_request'
            },
            body: JSON.stringify(mockPayload)
        });

        if (res.ok) {
            alert('Webhook simulated! Claude is analyzing the fallback diff.');
            // Refresh counts and table
            fetchSummary();
            setTimeout(() => {
                fetchPRs();
                fetchSummary();
            }, 2500); // Allow brief time for Claude processing simulation
        } else {
            alert('Error running simulation webhook.');
        }
    } catch (err) {
        console.error('Error simulating webhook:', err);
    }
}

// Copy Code Block Utility
function copyCodeToClipboard() {
    const code = document.getElementById('code-test-container').textContent;
    navigator.clipboard.writeText(code).then(() => {
        const btn = document.getElementById('btn-copy-code');
        const prevText = btn.textContent;
        btn.textContent = 'Copied!';
        setTimeout(() => {
            btn.textContent = prevText;
        }, 1500);
    }).catch(err => {
        console.error('Failed to copy code: ', err);
    });
}
