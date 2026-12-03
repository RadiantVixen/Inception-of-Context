import json
import os
import urllib.request


class PatchGenerator:
    def __init__(self):
        self.base_url = os.getenv(
            "OLLAMA_BASE_URL", "http://localhost:11434"
        )
        self.model = os.getenv(
            "OLLAMA_MODEL", "qwen2.5-coder:3b"
        )

    def generate(self, task, context, feedback=None):
        system_prompt = """
            You are a code modification agent.

            Generate a patch for the user's requested task.

            Return ONLY valid JSON with this structure:

            {
                "summary": "Short explanation",
                "files": [
                    {
                        "path": "relative/path/to/file.py",
                        "op": "create",
                        "content": "complete file content"
                    }
                ]
            }

            Rules:
            - op must be create, modify, or delete.
            - For create and modify, content must contain the COMPLETE new file.
            - For delete, content must be null.
            - Paths must be relative to the workspace root.
            - Never use absolute paths.
            - Do not modify unrelated files.
            - Do not invent APIs or functions that are not in the context.
            - Return an empty files array if the task cannot be completed safely.
            """

        user_prompt = f"""
                USER TASK:
                {task}

                CODEBASE CONTEXT:
                {context}

                PREVIOUS ATTEMPT FEEDBACK:
                {feedback or "None. This is the first attempt."}

                Generate the patch now.
                """

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "format": "json",
            "stream": False
        }

        data = json.dumps(payload).encode("utf-8")

        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                result = json.loads(response.read().decode("utf-8"))

            content = result["message"]["content"]
            return json.loads(content)

        except Exception as error:
            raise RuntimeError(
                f"Patch generation failed: {error}"
            ) from error
