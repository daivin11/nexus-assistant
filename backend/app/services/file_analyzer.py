import hashlib
import os
import time
from collections import Counter, defaultdict
from pathlib import Path

from app.utils.paths import authorized_path, is_link, pinned_path, safe_reader


class FileAnalyzer:
    def __init__(self, roots, max_files=10000, max_seconds=20, hash_budget=256 * 1024 * 1024):
        self.roots = roots
        self.max_files = max_files
        self.max_seconds = max_seconds
        self.hash_budget = hash_budget

    def location(self, key, relative):
        return authorized_path(self.roots, key, relative)[1]

    def analyze(self, key):
        root = self.location(key, "")
        if not root.is_dir():
            raise ValueError("A raiz precisa ser uma pasta.")
        start = time.monotonic()
        pending = [""]
        files, skipped, partial = [], 0, False
        visited = 0
        while pending:
            if (
                time.monotonic() - start >= self.max_seconds
                or len(files) >= self.max_files
                or visited >= 20000
            ):
                partial = True
                break
            relative = pending.pop()
            try:
                with pinned_path(self.roots, key, relative) as (directory, _):
                    with os.scandir(directory) as entries:
                        for entry in entries:
                            visited += 1
                            if (
                                len(files) >= self.max_files
                                or visited >= 20000
                                or time.monotonic() - start >= self.max_seconds
                            ):
                                partial = True
                                break
                            try:
                                path = Path(entry.path)
                                if is_link(path):
                                    skipped += 1
                                    continue
                                rel = str(path.relative_to(root))
                                if entry.is_dir(follow_symlinks=False):
                                    pending.append(rel)
                                elif entry.is_file(follow_symlinks=False):
                                    info = entry.stat(follow_symlinks=False)
                                    files.append(
                                        {"path": rel, "size": info.st_size, "mtime": info.st_mtime_ns}
                                    )
                            except (OSError, ValueError):
                                skipped += 1
            except (OSError, ValueError):
                skipped += 1
        by_size = defaultdict(list)
        for item in files:
            by_size[item["size"]].append(item)
        duplicates, hashed_bytes, unhashed = [], 0, 0
        for size, group in by_size.items():
            if len(group) < 2:
                continue
            hashes = defaultdict(list)
            for item in group:
                if hashed_bytes + size > self.hash_budget or time.monotonic() - start >= self.max_seconds:
                    unhashed += 1
                    continue
                try:
                    with safe_reader(self.roots, key, item["path"]) as (_, stream):
                        before = os.fstat(stream.fileno())
                        if (
                            before.st_size != size
                            or before.st_mtime_ns != item["mtime"]
                            or before.st_nlink > 1
                        ):
                            skipped += 1
                            continue
                        digest = hashlib.sha256()
                        while block := stream.read(1024 * 1024):
                            hashed_bytes += len(block)
                            if (
                                hashed_bytes > self.hash_budget
                                or time.monotonic() - start >= self.max_seconds
                            ):
                                raise TimeoutError
                            digest.update(block)
                        after = os.fstat(stream.fileno())
                        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                            skipped += 1
                            continue
                        hashes[digest.hexdigest()].append(item["path"])
                except TimeoutError:
                    unhashed += 1
                except (OSError, ValueError):
                    skipped += 1
            duplicates.extend({"size": size, "files": names} for names in hashes.values() if len(names) > 1)
        return {
            "root": key,
            "file_count": len(files),
            "total_bytes": sum(f["size"] for f in files),
            "extensions": dict(
                Counter(Path(f["path"]).suffix.lower() or "(sem extensão)" for f in files).most_common()
            ),
            "largest": [
                {"path": f["path"], "size": f["size"]}
                for f in sorted(files, key=lambda x: x["size"], reverse=True)[:20]
            ],
            "duplicates": duplicates[:100],
            "duplicate_groups": len(duplicates),
            "skipped": skipped,
            "unhashed": unhashed,
            "partial": partial or unhashed > 0 or skipped > 0,
            "hashed_bytes": hashed_bytes,
            "duration_seconds": round(time.monotonic() - start, 2),
            "limitations": "Até 10.000 arquivos, 20 segundos e 256 MB de leitura para hashes. Links, junctions, arquivos inacessíveis, em uso ou alterados são ignorados. Hard links não são comparados. Duplicados indicam mesmo SHA-256 no momento da leitura; revise manualmente. Nenhum arquivo é alterado.",
        }
