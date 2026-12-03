import shlex
import subprocess
from pathlib import Path


class PatchValidator:
    ALLOWED_OPERATIONS = {"create", "modify", "delete"}

    def validate_patch(self, patch, workspace):
        if not isinstance(patch, dict):
            raise ValueError("Patch must be a JSON object.")

        if not isinstance(patch.get("summary"), str):
            raise ValueError("Patch summary is missing.")

        files = patch.get("files")

        if not isinstance(files, list) or not files:
            raise ValueError("Patch contains no files.")

        workspace = Path(workspace).resolve()
        seen_paths = set()

        for item in files:
            if not isinstance(item, dict):
                raise ValueError("Invalid file entry.")

            path = item.get("path")
            operation = item.get("op")
            content = item.get("content")

            if not isinstance(path, str) or not path.strip():
                raise ValueError("Invalid file path.")

            relative_path = Path(path)

            if relative_path.is_absolute() or ".." in relative_path.parts:
                raise ValueError(f"Unsafe path: {path}")

            if operation not in self.ALLOWED_OPERATIONS:
                raise ValueError(f"Invalid operation: {operation}")

            normalized = relative_path.as_posix()

            if normalized in seen_paths:
                raise ValueError(f"Duplicate path: {path}")

            seen_paths.add(normalized)

            target = (workspace / relative_path).resolve()

            if not target.is_relative_to(workspace):
                raise ValueError(f"Path escapes workspace: {path}")

            # Do not follow symlinks outside the workspace.
            current = workspace
            for part in relative_path.parts:
                current = current / part
                if current.is_symlink():
                    raise ValueError(f"Symlinks are not allowed: {path}")

            if operation == "create":
                if target.exists():
                    raise ValueError(f"File already exists: {path}")
                if not isinstance(content, str):
                    raise ValueError(f"Missing content for: {path}")

            elif operation == "modify":
                if not target.is_file():
                    raise ValueError(f"File does not exist: {path}")
                if not isinstance(content, str):
                    raise ValueError(f"Missing content for: {path}")

            elif operation == "delete":
                if not target.is_file():
                    raise ValueError(f"File does not exist: {path}")
                if content is not None:
                    raise ValueError("Delete operations must have null content.")

        return True

    def run_validation(self, workspace):
        workspace = Path(workspace)

        command = self._get_validation_command(workspace)

        try:
            result = subprocess.run(
                shlex.split(command),
                cwd=workspace,
                capture_output=True,
                text=True,
                timeout=120,
                check=False
            )
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "Validation timed out after 120 seconds."
            }

        output = (result.stdout + "\n" + result.stderr).strip()

        return {
            "success": result.returncode == 0,
            "output": output[-12000:],
            "return_code": result.returncode
        }

    @staticmethod
    def _get_validation_command(workspace):
        config_path = workspace / "ioc.config.yml"

        if config_path.exists():
            try:
                import yaml

                with config_path.open() as file:
                    config = yaml.safe_load(file) or {}

                command = config.get("validation", {}).get("command")

                if command:
                    return command

            except Exception as error:
                raise ValueError(
                    f"Invalid ioc.config.yml: {error}"
                ) from error

        return "python -m compileall -q ."
