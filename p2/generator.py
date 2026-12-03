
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


def _build_prompt(self, question, context, history=None):
    history = history or []

    conversation = []

    for message in history:
        conversation.append(
            f"{message['role'].upper()}: {message['content']}"
        )

    conversation_history = "\n".join(conversation)

    sections = []

    for index, chunk in enumerate(context, start=1):
        metadata = chunk.get("metadata", chunk)

        sections.append(f"""
            SOURCE {index}
            File: {metadata.get('file_path', 'Unknown')}
            Symbol: {metadata.get('name', 'Unknown')}
            Lines: {metadata.get('start_line', '?')}-{metadata.get('end_line', '?')}

            {chunk.get('content', '')}
            """)

        code_context = "\n".join(sections)

        return f"""
            PREVIOUS CONVERSATION:
            {conversation_history or "No previous conversation."}

            CURRENT QUESTION:
            {question}

            RETRIEVED CODE CONTEXT:
            {code_context}

            Instructions:
            - Answer using the retrieved code context.
            - Use previous conversation to understand references
            such as "it", "that function", or "the previous example".
            - Never invent files, functions, or implementation details.
            - If the context is insufficient, say so.
            - Mention relevant file names and line numbers.
            """


    def generate(self, question, context, history=None):
        prompt = self._build_prompt(question, context, history)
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



    def generate_stream(self, question, context, history=None):
        prompt = self._build_prompt(question, context, history)
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Inception of Context, a codebase "
                        "assistant. Answer using only the supplied "
                        "code context. Never invent implementation "
                        "details. If context is insufficient, say so."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": True,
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
            with urllib.request.urlopen(request, timeout=180) as response:
                for line in response:
                    if not line.strip():
                        continue

                    data = json.loads(line)

                    token = data.get("message", {}).get("content", "")

                    if token:
                        yield token

                    if data.get("done"):
                        break

        except urllib.error.URLError as error:
            raise RuntimeError(f"Ollama connection failed: {error}")
