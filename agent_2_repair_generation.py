import os
import json
from typing import Dict, Any
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv("/workspace/.env")


class RepairGenerationAgent:
    """
    Agent 2 — The Surgeon

    Takes ONE prioritized repair task and:
    - Generates minimal patch
    - Applies change
    - Returns result
    """

    def __init__(self):
        self.repo_root = "/workspace/repo"
        self.state_path = "/workspace/run_state"

        self.tasks_path = os.path.join(self.state_path, "repair_tasks.json")
        self.patch_result_path = os.path.join(self.state_path, "last_patch_result.json")
        
        # Initialize OpenAI client
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment")
        self.client = OpenAI(api_key=api_key)

    # =========================
    # Public Entry
    # =========================
    def run(self):
        task = self._get_next_task()

        if not task:
            print("[Agent 2] No pending tasks found.")
            return

        print(f"[Agent 2] Attempting fix for {task['task_id']}")

        result = self._process_task(task)
        self._save_result(result)

        print(f"[Agent 2] Status: {result['status']}")

    # =========================
    # Get Highest Priority Pending Task
    # =========================
    def _get_next_task(self) -> Dict[str, Any] | None:
        if not os.path.exists(self.tasks_path):
            return None

        with open(self.tasks_path, "r") as f:
            tasks = json.load(f)

        pending = [t for t in tasks if t.get("status") == "PENDING"]

        if not pending:
            return None

        # Already sorted by Agent 1
        return pending[0]

    # =========================
    # Main Task Processor
    # =========================
    def _process_task(self, task: Dict[str, Any]) -> Dict[str, Any]:
        primary_file = task["primary_file"]
        full_path = os.path.join(self.repo_root, primary_file)

        if not os.path.exists(full_path):
            return {
                "task_id": task["task_id"],
                "status": "FAILED_FILE_NOT_FOUND",
                "modified_files": [],
                "error": f"File not found: {primary_file}"
            }

        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
            original_content = f.read()

        fixed_content = self._generate_fix(task, original_content)

        if fixed_content == original_content:
            return {
                "task_id": task["task_id"],
                "status": "NO_CHANGE_APPLIED",
                "modified_files": [],
                "note": "LLM returned identical content"
            }

        # Save original for comparison
        backup_path = os.path.join(self.state_path, f"backup_{task['task_id']}.txt")
        with open(backup_path, "w", encoding="utf-8") as f:
            f.write(original_content)

        with open(full_path, "w", encoding="utf-8") as f:
            f.write(fixed_content)

        return {
            "task_id": task["task_id"],
            "status": "FIX_ATTEMPTED",
            "modified_files": [primary_file],
            "backup_file": backup_path,
            "bug_type": task.get("bug_type"),
            "original_error": task.get("error_message", "")[:200]
        }

    # =========================
    # Fix Generation Logic
    # =========================
    def _generate_fix(self, task: Dict[str, Any], file_content: str) -> str:
        """
        LLM-powered fix generator using OpenAI.
        """
        bug_type = task.get("bug_type")
        line_number = task.get("line")
        error_message = task.get("error_message", "")
        code_chunk = task.get("code_chunk", "")
        
        prompt = self._build_prompt(task, file_content)
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are an expert code repair agent. Generate ONLY the fixed code without explanations. Return the complete corrected file content."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                max_tokens=4000
            )
            
            fixed_content = response.choices[0].message.content.strip()
            
            # Remove markdown code blocks if present
            if fixed_content.startswith("```"):
                lines = fixed_content.split("\n")
                fixed_content = "\n".join(lines[1:-1]) if len(lines) > 2 else fixed_content
            
            return fixed_content
            
        except Exception as e:
            print(f"[Agent 2] OpenAI API error: {e}")
            return file_content
    
    def _build_prompt(self, task: Dict[str, Any], file_content: str) -> str:
        """
        Build a focused prompt for the LLM.
        """
        bug_type = task.get("bug_type")
        error_message = task.get("error_message", "")
        line_number = task.get("line")
        
        prompt = f"""Fix this {bug_type} error in the Python code.

Error: {error_message}
Error at line: {line_number}

Current file content:
```python
{file_content}
```

Instructions:
1. Apply MINIMAL changes to fix the error
2. Preserve all existing code structure and formatting
3. Do NOT add comments or explanations
4. Return ONLY the complete fixed file content
5. Ensure the fix resolves the specific error mentioned
"""
        return prompt

    # =========================
    # Save Patch Result
    # =========================
    def _save_result(self, result: Dict[str, Any]):
        with open(self.patch_result_path, "w") as f:
            json.dump(result, f, indent=2)


# =========================
# Standalone Execution
# =========================
if __name__ == "__main__":
    agent = RepairGenerationAgent()
    agent.run()
