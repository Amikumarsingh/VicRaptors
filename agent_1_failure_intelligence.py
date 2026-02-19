import os
import json
from collections import defaultdict


class FailureIntelligenceAgent:
    def __init__(self):
        # Docker paths
        self.repo_root = "/workspace/repo"
        self.state_path = "/workspace/run_state"

        self.failures_path = os.path.join(self.state_path, "failures.json")
        self.structure_path = os.path.join(self.state_path, "file_structure.json")
        self.dependency_path = os.path.join(self.state_path, "dependency_map.json")
        self.tasks_output_path = os.path.join(self.state_path, "repair_tasks.json")

        self.failures = []
        self.file_structure = {}
        self.dependency_map = {}

    # =========================
    # Public Entry
    # =========================
    def run(self):
        self._load_inputs()

        if not self.failures:
            print("[Agent 1] No failures found.")
            return

        grouped = self._group_failures()
        tasks = self._build_tasks(grouped)
        tasks = self._prioritize(tasks)
        self._save_tasks(tasks)

        print(f"[Agent 1] Generated {len(tasks)} repair tasks")

    # =========================
    # Load Files
    # =========================
    def _load_inputs(self):
        if os.path.exists(self.failures_path):
            with open(self.failures_path) as f:
                self.failures = json.load(f)

        if os.path.exists(self.structure_path):
            with open(self.structure_path) as f:
                self.file_structure = json.load(f)

        if os.path.exists(self.dependency_path):
            with open(self.dependency_path) as f:
                self.dependency_map = json.load(f)

    # =========================
    # Normalize Bug Type
    # =========================
    def _normalize_bug_type(self, error_type, error_message):
        if error_type == "SYNTAX":
            return "SYNTAX"
        elif error_type == "IMPORT":
            return "IMPORT"
        elif "TypeError" in error_message or "AttributeError" in error_message:
            return "TYPE_ERROR"
        elif "IndentationError" in error_message:
            return "INDENTATION"
        elif error_type == "ASSERTION":
            return "LOGIC"
        else:
            return "LOGIC"

    # =========================
    # Group Failures
    # =========================
    def _group_failures(self):
        grouped = defaultdict(list)

        for failure in self.failures:
            primary_file = failure.get("source_file")
            line = failure.get("line")
            error_message = failure.get("error_message", "")
            error_type = self._normalize_bug_type(failure.get("error_type"), error_message)

            if not primary_file:
                continue

            key = (primary_file, line, error_type)
            grouped[key].append(failure)

        return grouped

    # =========================
    # Build Tasks
    # =========================
    def _build_tasks(self, grouped_failures):
        tasks = []
        task_id_counter = 1

        for (primary_file, line, error_type), failures in grouped_failures.items():
            code_chunk = self._extract_code_chunk(primary_file, line)

            affected_tests = list(
                {f.get("test_file") for f in failures if f.get("test_file")}
            )

            dependency_degree = len(self._get_importers(primary_file))
            fan_out = len(failures)

            task = {
                "task_id": f"T{task_id_counter}",
                "bug_type": error_type,
                "primary_file": primary_file,
                "line": line,
                "error_message": failures[0].get("error_message"),
                "code_chunk": code_chunk,
                "related_files": self._get_related_files(primary_file),
                "affected_tests": affected_tests,
                "fan_out": fan_out,
                "dependency_degree": dependency_degree,
                "priority_score": fan_out + dependency_degree,
                "status": "PENDING"
            }

            tasks.append(task)
            task_id_counter += 1

        return tasks

    # =========================
    # Extract Code Context
    # =========================
    def _extract_code_chunk(self, file_path, line, context=20):
        full_path = os.path.join(self.repo_root, file_path)

        if not os.path.exists(full_path):
            return ""

        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        if not line:
            return "".join(lines[: context * 2])

        start = max(0, line - context - 1)
        end = min(len(lines), line + context)

        return "".join(lines[start:end])

    # =========================
    # Dependency Helpers
    # =========================
    def _get_importers(self, file_path):
        importers = []
        for test_file, data in self.dependency_map.items():
            for imp in data.get("imports", []):
                if imp.get("source_file") == file_path:
                    importers.append(test_file)
                    break
        return importers

    def _get_related_files(self, file_path):
        related = []
        imports = self.dependency_map.get(file_path, {}).get("imports", [])

        for imp in imports:
            source_file = imp.get("source_file")
            if source_file:
                full_path = os.path.join(self.repo_root, source_file)
                if os.path.exists(full_path):
                    chunk = self._extract_code_chunk(source_file, line=1, context=10)
                    related.append({
                        "file": source_file,
                        "chunk": chunk
                    })

        return related

    # =========================
    # Prioritize
    # =========================
    def _prioritize(self, tasks):
        return sorted(tasks, key=lambda x: x["priority_score"], reverse=True)

    # =========================
    # Save Output
    # =========================
    def _save_tasks(self, tasks):
        os.makedirs(self.state_path, exist_ok=True)
        with open(self.tasks_output_path, "w") as f:
            json.dump(tasks, f, indent=2)


# =========================
# Run Standalone
# =========================
if __name__ == "__main__":
    agent = FailureIntelligenceAgent()
    agent.run()
