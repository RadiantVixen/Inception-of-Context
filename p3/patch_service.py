
import re
from pathlib import Path

from p3.patch_generator import PatchGenerator
from p3.validator import PatchValidator
from p3.patch_applier import PatchApplier
from events import event_manager


class PatchLoopService:
    IGNORED_DIRS = {
        ".git", ".venv", "venv", "__pycache__",
        "node_modules", "dist", "build", ".pytest_cache"
    }

    CODE_EXTENSIONS = {
        ".py", ".js", ".jsx", ".ts", ".tsx",
        ".java", ".c", ".h", ".cpp", ".hpp",
        ".go", ".rs", ".html", ".css", ".json", ".yml", ".yaml"
    }

    def __init__(self):
        self.generator = PatchGenerator()
        self.validator = PatchValidator()
        self.applier = PatchApplier()

    def run(self, task, workspace, max_attempts=3):
        workspace = Path(workspace).resolve()
        event_manager.record(
            "p3",
            "patch.started",
            {
                "workspace": workspace.name,
                "max_attempts": max_attempts
            }
        )
        try:
            context = self._collect_context(task, workspace)
        except Exception as error:
            event_manager.record(
                "p3",
                "patch.failed",
                {"error_type": type(error).__name__}
            )
            raise

        feedback = None
        attempts = []

        for attempt in range(1, max_attempts + 1):
            event_manager.record(
                "p3",
                "patch.attempt_started",
                {"attempt": attempt}
            )
            try:
                patch = self.generator.generate(
                    task=task,
                    context=context,
                    feedback=feedback
                )
                patch_files = patch.get("files", []) if isinstance(
                    patch, dict
                ) else []
                event_manager.record(
                    "p3",
                    "patch.generated",
                    {
                        "attempt": attempt,
                        "files": [
                            {
                                "path": item.get("path"),
                                "op": item.get("op")
                            }
                            for item in patch_files
                            if isinstance(item, dict)
                        ]
                    }
                )

                self.validator.validate_patch(patch, workspace)
                event_manager.record(
                    "p3",
                    "patch.sanity_check_passed",
                    {"attempt": attempt}
                )

                snapshots = self.applier.apply(patch, workspace)
                event_manager.record(
                    "p3",
                    "patch.applied",
                    {
                        "attempt": attempt,
                        "files": list(snapshots)
                    }
                )

                validation = self.validator.run_validation(workspace)

                if validation["success"]:
                    attempts.append({
                        "attempt": attempt,
                        "success": True,
                        "output": validation["output"]
                    })

                    event_manager.record(
                        "p3",
                        "patch.validation_passed",
                        {"attempt": attempt}
                    )
                    event_manager.record(
                        "p3",
                        "patch.completed",
                        {
                            "attempts": attempt,
                            "files": list(snapshots)
                        }
                    )
                    return {
                        "success": True,
                        "summary": patch["summary"],
                        "patch": patch,
                        "attempts": attempts,
                        "message": "Patch applied and validated successfully."
                    }

                # Tests failed: restore the original files.
                self.applier.rollback(snapshots, workspace)
                event_manager.record(
                    "p3",
                    "patch.validation_failed",
                    {
                        "attempt": attempt,
                        "return_code": validation.get("return_code"),
                        "rolled_back": True
                    }
                )

                feedback = (
                    "The previous patch was applied but validation failed.\n"
                    f"Validation output:\n{validation['output']}\n"
                    "Generate a corrected patch."
                )

                attempts.append({
                    "attempt": attempt,
                    "success": False,
                    "output": validation["output"],
                    "rolled_back": True
                })

            except Exception as error:
                event_manager.record(
                    "p3",
                    "patch.attempt_failed",
                    {
                        "attempt": attempt,
                        "error_type": type(error).__name__
                    }
                )
                feedback = (
                    f"The previous attempt failed: {error}\n"
                    "Generate a corrected patch."
                )

                attempts.append({
                    "attempt": attempt,
                    "success": False,
                    "output": str(error),
                    "rolled_back": False
                })

        event_manager.record(
            "p3",
            "patch.failed",
            {"attempts": len(attempts)}
        )
        return {
            "success": False,
            "summary": None,
            "patch": None,
            "attempts": attempts,
            "message": "Could not generate a valid patch after all attempts."
        }

    def _collect_context(self, task, workspace):
        keywords = set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", task.lower()))
        candidates = []

        for path in workspace.rglob("*"):
            if not path.is_file():
                continue

            relative = path.relative_to(workspace)

            if any(part in self.IGNORED_DIRS for part in relative.parts):
                continue

            if path.suffix not in self.CODE_EXTENSIONS:
                continue

            try:
                content = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue

            if len(content) > 12000:
                content = content[:12000]

            searchable = (str(relative) + "\n" + content).lower()
            score = sum(1 for word in keywords if word in searchable)

            candidates.append((score, str(relative), content))

        candidates.sort(key=lambda item: item[0], reverse=True)

        selected = candidates[:8]

        if not selected:
            return "No existing source files were found."

        sections = []

        for _, path, content in selected:
            sections.append(
                f"FILE: {path}\n"
                f"```text\n{content}\n```"
            )

        return "\n\n".join(sections)
