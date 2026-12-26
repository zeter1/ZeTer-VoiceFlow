"""Check developer navigation without importing any application code."""

import ast
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


class NavigationTests(unittest.TestCase):
    def test_local_links(self):
        for page in [ROOT / "AGENTS.md", ROOT / "README.md", *DOCS.rglob("*.md")]:
            for href in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
                url = urlsplit(href)
                if url.scheme or url.netloc or not url.path:
                    continue
                with self.subTest(page=page.name, link=href):
                    target = (page.parent / unquote(url.path)).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), href)

    def test_task_routes(self):
        page = (DOCS / "AI_CONTEXT.md").read_text(encoding="utf-8")
        rows = [line for line in page.splitlines() if line.startswith("| ")][1:]
        self.assertTrue(rows)
        for row in rows:
            _, task, owners, checks, _ = row.split("|")
            for column in (owners, checks):
                entries = re.findall(r"`([^`]+)`", column)
                self.assertTrue(entries, task)
                for entry in entries:
                    with self.subTest(task=task, entry=entry):
                        file, _, symbol = entry.partition(":")
                        is_test = file.startswith("test_")
                        folder = ROOT / ("tests" if is_test else "voiceflow_app")
                        path = (folder / file).resolve()
                        self.assertTrue(path.is_relative_to(folder) and path.is_file(), file)
                        if path.suffix != ".py":
                            self.assertFalse(symbol)
                            continue
                        node = ast.parse(path.read_text(encoding="utf-8"))
                        if is_test:
                            self.assertTrue(any(isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
                                                for n in ast.walk(node)), file)
                        for part in symbol.split(".") if symbol else ():
                            definitions = {n.name: n for n in node.body
                                           if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))}
                            self.assertIn(part, definitions.keys(), entry)
                            node = definitions[part]
