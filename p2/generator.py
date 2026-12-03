
import json
import os
import urllib.request
import urllib.error


class LLMGenerator:
    def __init__(self):
        self.base_url = os.getenv(
            "OLLAMA_BASE_URL",
            "http://ollama:11434"
        )
        self.model = os.getenv(
            "OLLAMA_MODEL",
            "qwen2.5-coder:3b"
        )

    def generate(self, question, context):
        prompt = self._build_prompt(question, context)

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Inception of Context, "
                        "a codebase assistant. Answer questions "
                        "using only the supplied code context. "
                        "Never invent files, functions, classes, "
                        "or implementation details. If the "
                        "context is insufficient, say so. "
                        "Reference source files and line numbers "
                        "when available."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.1
            }
        }

        request = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                request,
                timeout=180
            ) as response:
                result = json.loads(response.read())

            return result["message"]["content"].strip()

        except urllib.error.URLError as error:
            raise RuntimeError(
                f"Could not connect to Ollama: {error}"
            )

        except (KeyError, json.JSONDecodeError) as error:
            raise RuntimeError(
                f"Invalid Ollama response: {error}"
            )

    def _build_prompt(self, question, context):
        sections = []

        for index, chunk in enumerate(context, start=1):
            metadata = chunk.get("metadata", chunk)

            file_path = metadata.get("file_path", "Unknown")
            name = metadata.get("name", "Unknown")
            start = metadata.get("start_line", "?")
            end = metadata.get("end_line", "?")
            content = chunk.get("content", "")

            sections.append(
                f"""
                SOURCE {index}
                File: {file_path}
                Symbol: {name}
                Lines: {start}-{end}

                {content}
                """
            )

        code_context = "\n".join(sections)

        return f"""
            Answer the following question about the codebase.

            QUESTION:
            {question}

            RETRIEVED CODE CONTEXT:
            {code_context}

            Instructions:
            - Explain the answer clearly.
            - Base every technical claim on the retrieved code.
            - Mention relevant file names and line numbers.
            - Do not assume code exists if it is not shown.
            - If the retrieved context does not answer the question,
            explicitly explain what information is missing.
            """
