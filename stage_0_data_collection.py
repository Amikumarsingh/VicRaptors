import os
import json
import subprocess
import hashlib
import time
import ast
import re
from datetime import datetime
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv("/workspace/.env")


class DataCollectionStage:
    def __init__(self, repo_url, run_id):
        self.repo_url = repo_url
        self.run_id = run_id
        self.base_path = "/workspace"
        self.repo_path = os.path.join(self.base_path, "repo")
        self.state_path = os.path.join(self.base_path, "run_state")
        
        self.exclude_dirs = {".git", "__pycache__", ".pytest_cache", ".mypy_cache"}
        self.exclude_ext = {".pyc", ".pyo"}

    def run(self):
        os.makedirs(self.state_path, exist_ok=True)
        
        print("[Stage 0] Starting data collection...")
        
        self._clone_repo()
        self._install_dependencies()
        self._build_file_structure()
        self._detect_tests()
        self._build_symbol_index()
        self._build_dependency_map()
        self._compute_file_hashes()
        self._run_tests()
        self._parse_failures()
        
        print("[Stage 0] Data collection complete")

    def _clone_repo(self):
        print("  → Cloning repository...")
        subprocess.run(["git", "clone", "--depth", "1", self.repo_url, self.repo_path], check=True)

    def _install_dependencies(self):
        print("  → Installing dependencies...")
        req = os.path.join(self.repo_path, "requirements.txt")
        if os.path.exists(req):
            subprocess.run(["pip", "install", "-r", req], check=False, capture_output=True)

    def _build_file_structure(self):
        print("  → Building file structure...")
        file_structure = {}
        for root, dirs, files in os.walk(self.repo_path):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            clean_files = [f for f in files if not any(f.endswith(ext) for ext in self.exclude_ext)]
            rel = os.path.relpath(root, self.repo_path)
            file_structure[rel] = {"dirs": sorted(dirs), "files": sorted(clean_files)}

        with open(os.path.join(self.state_path, "file_structure.json"), "w") as f:
            json.dump(file_structure, f, indent=2)

    def _detect_tests(self):
        print("  → Detecting test files...")
        detected_tests = []
        for root, dirs, files in os.walk(self.repo_path):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            for file in files:
                if file.endswith(".py") and (file.startswith("test_") or "_test.py" in file):
                    rel = os.path.relpath(os.path.join(root, file), self.repo_path)
                    detected_tests.append(rel)

        detected_tests = sorted(detected_tests)
        with open(os.path.join(self.state_path, "detected_tests.json"), "w") as f:
            json.dump(detected_tests, f, indent=2)
        
        self.detected_tests = detected_tests

    def _build_symbol_index(self):
        print("  → Building symbol index...")
        symbol_index = {}

        def extract_definitions(filepath):
            functions = []
            classes = []
            try:
                with open(filepath, "r") as f:
                    tree = ast.parse(f.read())
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        functions.append(node.name)
                    elif isinstance(node, ast.ClassDef):
                        classes.append(node.name)
            except:
                pass
            return functions, classes

        for root, _, files in os.walk(self.repo_path):
            for file in files:
                if file.endswith(".py"):
                    full = os.path.join(root, file)
                    rel = os.path.relpath(full, self.repo_path)
                    funcs, classes = extract_definitions(full)
                    symbol_index[rel] = {
                        "functions": funcs,
                        "classes": classes
                    }

        with open(os.path.join(self.state_path, "symbol_index.json"), "w") as f:
            json.dump(symbol_index, f, indent=2)

    def _build_dependency_map(self):
        print("  → Building dependency map...")
        dependency_map = {}

        def resolve_module(module_name):
            if not module_name:
                return None
            possible_path = module_name.replace(".", "/") + ".py"
            full_path = os.path.join(self.repo_path, possible_path)
            if os.path.exists(full_path):
                return possible_path
            return None

        for test_file in self.detected_tests:
            dependency_map[test_file] = {"imports": []}
            full_path = os.path.join(self.repo_path, test_file)

            try:
                with open(full_path, "r") as f:
                    tree = ast.parse(f.read())

                for node in ast.walk(tree):
                    if isinstance(node, ast.ImportFrom):
                        module = node.module
                        source_file = resolve_module(module)

                        for alias in node.names:
                            dependency_map[test_file]["imports"].append({
                                "type": "from",
                                "module": module,
                                "name": alias.name,
                                "source_file": source_file
                            })

                    elif isinstance(node, ast.Import):
                        for alias in node.names:
                            module = alias.name
                            source_file = resolve_module(module)

                            dependency_map[test_file]["imports"].append({
                                "type": "import",
                                "module": module,
                                "name": None,
                                "source_file": source_file
                            })
            except:
                pass

        with open(os.path.join(self.state_path, "dependency_map.json"), "w") as f:
            json.dump(dependency_map, f, indent=2)

    def _compute_file_hashes(self):
        print("  → Computing file hashes...")
        file_hashes = {}
        for root, _, files in os.walk(self.repo_path):
            for file in files:
                if file.endswith(".py"):
                    full = os.path.join(root, file)
                    rel = os.path.relpath(full, self.repo_path)
                    with open(full, "rb") as f:
                        file_hashes[rel] = hashlib.sha256(f.read()).hexdigest()

        with open(os.path.join(self.state_path, "file_hashes.json"), "w") as f:
            json.dump(file_hashes, f, indent=2)

    def _run_tests(self):
        print("  → Running tests...")
        os.environ["PYTHONPATH"] = self.repo_path

        start = time.time()
        result = subprocess.run(
            ["pytest", "--json-report", "--json-report-file=report.json"],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        self.duration = round(time.time() - start, 2)

        with open(os.path.join(self.state_path, "raw_logs.txt"), "w") as f:
            f.write(result.stdout + "\n" + result.stderr)

    def _parse_failures(self):
        print("  → Parsing test failures...")
        failures = []
        total = 0
        passed = 0

        def classify_error(error_message):
            if "SyntaxError" in error_message:
                return "SYNTAX"
            elif "ModuleNotFoundError" in error_message or "ImportError" in error_message:
                return "IMPORT"
            elif "AssertionError" in error_message:
                return "ASSERTION"
            else:
                return "RUNTIME"

        def extract_trace_info(longrepr):
            source_file = None
            line_number = None
            error_message = ""

            try:
                if isinstance(longrepr, dict):
                    crash = longrepr.get("reprcrash", {})
                    source_file = crash.get("path")
                    line_number = crash.get("lineno")
                    error_message = crash.get("message", "")
                else:
                    error_message = str(longrepr)
                    
                    # For import errors, find the actual file causing the issue
                    # Look for pattern: "file.py:line: in <module>"
                    lines = error_message.split("\n")
                    for i, line in enumerate(lines):
                        # Find lines in the repo (not system libraries)
                        if "in <module>" in line and "/workspace/repo/" not in line and not line.strip().startswith("/usr"):
                            # This is likely a relative path in the repo
                            match = re.search(r'([\w/\.-]+\.py):(\d+):', line)
                            if match:
                                source_file = match.group(1)
                                line_number = int(match.group(2))
                                break
                    
                    # Fallback to any .py file match
                    if not source_file:
                        match = re.search(r'([\w/\.-]+\.py):(\d+):', error_message)
                        if match:
                            source_file = match.group(1)
                            line_number = int(match.group(2))
                        else:
                            match = re.search(r'File "(.+?\.py)", line (\d+)', error_message)
                            if match:
                                source_file = match.group(1)
                                line_number = int(match.group(2))
            except Exception:
                error_message = str(longrepr)

            return source_file, line_number, error_message

        report_path = os.path.join(self.repo_path, "report.json")

        if os.path.exists(report_path):
            try:
                with open(report_path) as f:
                    report = json.load(f)

                summary = report.get("summary", {})
                total = summary.get("total", 0)
                passed = summary.get("passed", 0)

                for test in report.get("tests", []):
                    if test.get("outcome") == "failed":
                        longrepr = test.get("call", {}).get("longrepr")
                        source_file, line_number, error_message = extract_trace_info(longrepr)
                        error_type = classify_error(error_message)

                        failures.append({
                            "test_name": test.get("nodeid", "").split("::")[-1],
                            "test_file": test.get("nodeid", "").split("::")[0],
                            "error_type": error_type,
                            "error_message": error_message,
                            "source_file": source_file,
                            "line": line_number
                        })

                for collector in report.get("collectors", []):
                    if collector.get("outcome") == "failed":
                        longrepr = collector.get("longrepr")
                        source_file, line_number, error_message = extract_trace_info(longrepr)
                        error_type = classify_error(error_message)

                        failures.append({
                            "test_name": None,
                            "test_file": collector.get("nodeid"),
                            "error_type": error_type,
                            "error_message": error_message,
                            "source_file": source_file,
                            "line": line_number
                        })

            except Exception as e:
                print(f"Error parsing pytest report: {str(e)}")

        with open(os.path.join(self.state_path, "failures.json"), "w") as f:
            json.dump(failures, f, indent=2)

        metadata = {
            "run_id": self.run_id,
            "timestamp": datetime.utcnow().isoformat(),
            "total_tests": total,
            "passed": passed,
            "failed": len(failures),
            "duration_sec": self.duration,
            "status": "PASSED" if len(failures) == 0 else "FAILED"
        }

        with open(os.path.join(self.state_path, "metadata.json"), "w") as f:
            json.dump(metadata, f, indent=2)

        print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python stage_0_data_collection.py <repo_url> <run_id>")
        sys.exit(1)
    
    repo_url = sys.argv[1]
    run_id = sys.argv[2]
    
    stage = DataCollectionStage(repo_url, run_id)
    stage.run()
