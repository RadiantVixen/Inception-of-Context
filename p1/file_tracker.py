import hashlib
from pathlib import Path


def calculate_file_hash(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(4096), b""):
            sha256.update(block)

    return sha256.hexdigest()


def get_changed_files(files, previous_hashes):
    changed = []

    for file_path in files:
        current_hash = calculate_file_hash(file_path)
        previous_hash = previous_hashes.get(str(file_path))

        if current_hash != previous_hash:
            changed.append(file_path)

    return changed


