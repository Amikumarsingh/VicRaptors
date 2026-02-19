import subprocess
import uuid
import os
import sys


class DockerExecutor:
    def __init__(self, repo_url: str):
        self.repo_url = repo_url
        self.container_name = f"autoci_{uuid.uuid4().hex[:8]}"
        self.run_id = uuid.uuid4().hex[:6]

    def execute(self):
        os.makedirs("run_state", exist_ok=True)

        docker_command = [
            "docker", "run", "--rm",
            "--name", self.container_name,
            "-v", f"{os.getcwd()}/run_state:/workspace/run_state",
            "autonomous-ci:latest",
            "python", "-c",
            self._container_script()
        ]

        result = subprocess.run(
            docker_command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )

        if result.returncode != 0:
            print("Docker execution failed:", file=sys.stderr)
            print(result.stderr, file=sys.stderr)
            sys.exit(1)

        print(result.stdout)

    def _container_script(self):
        return f"""
import subprocess
import sys

# Stage 0: Data Collection
result = subprocess.run(
    ["python", "/workspace/stage_0_data_collection.py", "{self.repo_url}", "{self.run_id}"],
    capture_output=False
)

if result.returncode != 0:
    print("Stage 0 failed", file=sys.stderr)
    sys.exit(1)

# Agent 1: Failure Intelligence
print("\\n" + "="*50)
result = subprocess.run(
    ["python", "/workspace/agent_1_failure_intelligence.py"],
    capture_output=False
)

if result.returncode != 0:
    print("Agent 1 failed", file=sys.stderr)
    sys.exit(1)

# Agent 2: Repair Generation
print("\\n" + "="*50)
result = subprocess.run(
    ["python", "/workspace/agent_2_repair_generation.py"],
    capture_output=False
)

if result.returncode != 0:
    print("Agent 2 failed", file=sys.stderr)
    sys.exit(1)
"""