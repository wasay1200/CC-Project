"""Compiler diagnostics with line and column information."""

from __future__ import annotations


class CompilerError(Exception):
    """Base class for every error raised by the GeoTurtle compiler."""

    kind = "Error"

    def __init__(
        self,
        message: str,
        line: int | None = None,
        col: int | None = None,
        source_line: str | None = None,
    ) -> None:
        self.message = message
        self.line = line
        self.col = col
        self.source_line = source_line
        super().__init__(self._short())

    def _short(self) -> str:
        loc = ""
        if self.line is not None:
            loc = f" [line {self.line}, col {self.col}]"
        return f"{self.kind}{loc}: {self.message}"

    def detailed(self) -> str:
        out = self._short()
        if self.source_line is not None and self.col is not None:
            pointer = " " * (max(self.col - 1, 0)) + "^"
            line_prefix = f"  {self.line:>4} | "
            out += f"\n{line_prefix}{self.source_line}\n"
            out += " " * len(line_prefix) + pointer
        return out


class LexicalError(CompilerError):
    kind = "LexicalError"


class ParseError(CompilerError):
    kind = "SyntaxError"


class SemanticError(CompilerError):
    kind = "SemanticError"


class GeoRuntimeError(CompilerError):
    kind = "RuntimeError"
