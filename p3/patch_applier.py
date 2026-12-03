
import os
import tempfile
from pathlib import Path


class PatchApplier:

    def apply(self, patch, workspace):
        workspace = Path(workspace).resolve()
        snapshots = {}

        try:
            for item in patch["files"]:
                target = workspace / item["path"]

                snapshots[item["path"]] = (
                    target.read_bytes() if target.exists() else None
                )

                operation = item["op"]

                if operation == "delete":
                    target.unlink()

                elif operation in {"create", "modify"}:
                    target.parent.mkdir(parents=True, exist_ok=True)

                    content = item["content"]

                    with tempfile.NamedTemporaryFile(
                        mode="w",
                        encoding="utf-8",
                        dir=target.parent,
                        delete=False
                    ) as temporary:
                        temporary.write(content)
                        temporary_path = Path(temporary.name)

                    os.replace(temporary_path, target)

            return snapshots

        except Exception:
            self.rollback(snapshots, workspace)
            raise

    def rollback(self, snapshots, workspace):
        workspace = Path(workspace).resolve()

        for relative_path, original_content in snapshots.items():
            target = workspace / relative_path

            if original_content is None:
                if target.exists():
                    target.unlink()
                continue

            target.parent.mkdir(parents=True, exist_ok=True)

            with tempfile.NamedTemporaryFile(
                mode="wb",
                dir=target.parent,
                delete=False
            ) as temporary:
                temporary.write(original_content)
                temporary_path = Path(temporary.name)

            os.replace(temporary_path, target)
