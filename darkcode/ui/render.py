from __future__ import annotations

import json

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table

console = Console()


class UI:
    def __init__(self, quiet: bool = False) -> None:
        self.quiet = quiet
        self._open = False

    def info(self, text: str) -> None:
        if not self.quiet:
            console.print(f"[dim]{text}[/]")

    def warn(self, text: str) -> None:
        console.print(f"[yellow]! {text}[/]")

    def error(self, text: str) -> None:
        console.print(f"[red]{text}[/]")

    def begin_assistant(self) -> None:
        if not self.quiet:
            console.print()
        self._open = True

    def stream(self, text: str) -> None:
        console.print(text, end="", soft_wrap=True, markup=False, highlight=False)

    def end_assistant(self) -> None:
        if self._open:
            console.print()
        self._open = False

    def tool_call(self, name: str, args: dict) -> None:
        if self.quiet:
            return
        body = ", ".join(f"{k}={json.dumps(v)[:80]}" for k, v in args.items())
        console.print(f"[cyan]>> {name}[/]({body})")

    def tool_result(self, result: str) -> None:
        if self.quiet:
            return
        first = result.splitlines()[:12]
        color = "red" if result.startswith("ERROR") else "dim"
        console.print(Panel("\n".join(first) or "(kosong)", border_style=color,
                            padding=(0, 1), expand=False))

    def markdown(self, text: str) -> None:
        console.print(Markdown(text))

    def code(self, text: str, lang: str = "python") -> None:
        console.print(Syntax(text, lang, theme="ansi_dark"))

    def tools_table(self, cats: dict[str, list[str]]) -> None:
        table = Table(title="Tool terdaftar")
        table.add_column("kategori")
        table.add_column("tool")
        for cat, names in sorted(cats.items()):
            table.add_row(cat, ", ".join(sorted(names)))
        console.print(table)