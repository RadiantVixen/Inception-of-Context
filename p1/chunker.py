
import ast
from pathlib import Path


def extract_chunks(file_path):
    """Extract logical code chunks from a Python file."""

    file_path = Path(file_path).resolve()

    source = file_path.read_text(encoding="utf-8")
    lines = source.splitlines()

    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    chunks = []

    for node in ast.walk(tree):

        if not isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            continue

        start_line = node.lineno

        # Include decorators in the extracted source.
        if node.decorator_list:
            start_line = min(
                decorator.lineno
                for decorator in node.decorator_list
            )

        end_line = node.end_lineno

        content = "\n".join(
            lines[start_line - 1:end_line]
        )

        chunks.append({
            "name": node.name,
            "type": type(node).__name__,
            "file_path": str(file_path),
            "start_line": start_line,
            "end_line": end_line,
            "content": content
        })

    return chunks
