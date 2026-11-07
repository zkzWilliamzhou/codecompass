"""Command-line interface for codecompass.

Commands:
  index    --repo-path PATH   (re)index a repository
  ask      "question"         natural-language code search
  docs     --repo-path PATH   generate living docs (onboarding guide + call graph)
  impact   --file PATH        impact analysis of changing a file
  deadcode --repo-path PATH   list dead (never-called) symbols
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from codecompass.config import Settings
from codecompass.indexer.indexer import Indexer
from codecompass.query.embedder import Embedder
from codecompass.query.engine import QueryEngine
from codecompass.impact.analyzer import ImpactAnalyzer
from codecompass.docsgen.diagrams import generate_call_graph
from codecompass.docsgen.guide import generate_onboarding


class Result:
    """Outcome of running one CLI command."""

    def __init__(self, exit_code: int, output: str):
        self.exit_code = exit_code
        self.output = output

    def __repr__(self):
        return f"Result(exit_code={self.exit_code}, output={self.output!r})"


class App:
    def __call__(self, argv=None) -> Result:
        return self.run(argv)

    def run(self, argv=None) -> Result:
        parser = argparse.ArgumentParser(prog="codecompass", description="codecompass — local-first AI codebase architect")
        sub = parser.add_subparsers(dest="command")

        p_index = sub.add_parser("index", help="(re)index a repository")
        p_index.add_argument("--repo-path", required=True)
        p_index.add_argument("--index-dir", default=None)

        p_ask = sub.add_parser("ask", help="natural-language code search")
        p_ask.add_argument("question", nargs="?")
        p_ask.add_argument("--repo-path", default=None)

        p_docs = sub.add_parser("docs", help="generate living docs")
        p_docs.add_argument("--repo-path", default=None)

        p_impact = sub.add_parser("impact", help="impact analysis of changing a file")
        p_impact.add_argument("--file", required=True)
        p_impact.add_argument("--repo-path", default=None)

        p_dead = sub.add_parser("deadcode", help="list dead symbols")
        p_dead.add_argument("--repo-path", default=None)

        args = parser.parse_args(argv)
        if args.command is None:
            parser.print_help(sys.stdout)
            return Result(0, parser.format_help())

        try:
            if args.command == "index":
                return self._cmd_index(args)
            if args.command == "ask":
                return self._cmd_ask(args)
            if args.command == "docs":
                return self._cmd_docs(args)
            if args.command == "impact":
                return self._cmd_impact(args)
            if args.command == "deadcode":
                return self._cmd_deadcode(args)
        except Exception as exc:  # pragma: no cover - keep CLI from crashing hard
            return Result(1, f"error: {exc}")
        return Result(1, f"unknown command: {args.command}")

    # ---------------- commands ----------------

    def _settings(self, repo_path: str | None, index_dir: str | None) -> Settings:
        kwargs = {}
        if repo_path:
            kwargs["repo_path"] = repo_path
        else:
            kwargs["repo_path"] = "."
        if index_dir:
            kwargs["index_dir"] = index_dir
        return Settings(**kwargs)

    def _cmd_index(self, args) -> Result:
        settings = self._settings(args.repo_path, args.index_dir)
        repo = Path(settings.repo_path)
        if not repo.is_dir():
            return Result(1, f"error: repository path is not a directory: {repo}")
        idx = Indexer(settings)
        res = idx.index_repo()
        return Result(0, json.dumps(res))

    def _cmd_ask(self, args) -> Result:
        settings = self._settings(args.repo_path, None)
        idx = Indexer(settings)
        engine = QueryEngine(idx, Embedder(), settings)
        question = args.question or ""
        return Result(0, engine.ask(question))

    def _cmd_docs(self, args) -> Result:
        settings = self._settings(args.repo_path, None)
        idx = Indexer(settings)
        idx.index_repo()
        repo = settings.repo_path
        guide = generate_onboarding(repo, Path(repo) / "ONBOARDING.md")
        graph = generate_call_graph(repo, Path(repo) / "architecture.mmd")
        return Result(0, f"docs: {guide}\n{graph}")

    def _cmd_impact(self, args) -> Result:
        settings = self._settings(args.repo_path, None)
        idx = Indexer(settings)
        ana = ImpactAnalyzer(idx)
        return Result(0, json.dumps(ana.impact_of_change(args.file), default=str, indent=2))

    def _cmd_deadcode(self, args) -> Result:
        settings = self._settings(args.repo_path, None)
        idx = Indexer(settings)
        ana = ImpactAnalyzer(idx)
        dead = ana.find_dead_code()
        return Result(0, json.dumps(dead))


app = App()

def main(argv=None) -> int:
    result = app(argv)
    print(result.output)
    return result.exit_code


if __name__ == "__main__":
    sys.exit(main())
