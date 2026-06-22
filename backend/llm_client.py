import os
import json
from anthropic import Anthropic

class ClaudeClient:
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "mock_key")
        # Initialize Anthropic SDK if a real API key is present
        if self.api_key != "mock_key":
            self.client = Anthropic(api_key=self.api_key)
        else:
            self.client = None

    def analyze_diff(self, file_path: str, diff_content: str) -> dict:
        """
        Sends code diffs to Claude 3.5 Sonnet for reviewing code, detecting security threats, and test generation.
        """
        prompt = f"""
You are an expert SDE and Security Engineer. Review the following Git diff for '{file_path}':

{diff_content}

Conduct a review and output the findings EXACTLY in JSON format with these keys (do not wrap in markdown tags):
{{
  "reviews": [
    {{
      "line_number": <approximate line number of code>,
      "issue": "<concise description of code smell, bug, or design pattern deviation>",
      "severity": "<info | warning | critical>",
      "suggestion": "<recommended code revision>"
    }}
  ],
  "security_alerts": [
    {{
      "issue": "<description of security bug, e.g. SQL injection, OWASP risk, leaked credentials>",
      "severity": "<warning | critical>",
      "mitigation": "<mitigation steps or secure code snippet>"
    }}
  ],
  "unit_tests": "<a complete python/js/etc test suite module script that verifies modifications>"
}}
"""
        if not self.client:
            # Mock review response for testing/offline environments
            return self._get_mock_response(file_path)
            
        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=3000,
                temperature=0.1,
                messages=[{"role": "user", "content": prompt}]
            )
            raw_text = response.content[0].text.strip()
            
            # Sanitization of LLM responses wrapping JSON in markdown blocks
            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]
            raw_text = raw_text.strip()
            
            return json.loads(raw_text)
        except Exception as e:
            print(f"Error calling Claude API: {e}")
            return {
                "reviews": [{"line_number": 0, "issue": f"Claude API processing failed: {str(e)}", "severity": "warning", "suggestion": ""}],
                "security_alerts": [],
                "unit_tests": ""
            }

    def _get_mock_response(self, file_path: str) -> dict:
        # Mock responses to allow application usage and testing without API keys out of the box
        return {
            "reviews": [
                {
                    "line_number": 12,
                    "issue": f"[Mock Review] '{file_path}' should include explicit type annotations on new methods.",
                    "severity": "info",
                    "suggestion": "Add types (e.g. `param: str`) to functions."
                }
            ],
            "security_alerts": [
                {
                    "issue": f"[Mock Security] Potential hardcoded credential check needed in '{file_path}'.",
                    "severity": "warning",
                    "mitigation": "Ensure sensitive data is read from environment variables."
                }
            ],
            "unit_tests": f"# Mock tests for {file_path}\nimport unittest\n\nclass Test{file_path.replace('.', '_').replace('/', '_')}(unittest.TestCase):\n    def test_mock(self):\n        self.assertTrue(True)\n"
        }
