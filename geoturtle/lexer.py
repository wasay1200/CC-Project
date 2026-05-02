"""Lexical analyzer for GeoTurtle.

Produces a stream of :class:`Token` objects with precise line and column
information, supports `// ...` and `/* ... */` comments, double-quoted
string literals (with `\\n`, `\\t`, `\\\\`, `\\"` escapes), integer and
floating point numbers, identifiers, keywords, and the punctuation /
operator set used by the parser.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List

from .errors import LexicalError


# Reserved words. Command names live here too so that an identifier such
# as ``forward`` cannot accidentally become a variable name.
KEYWORDS = {
    # control flow
    "repeat", "if", "else", "to", "return",
    "true", "false", "and", "or", "not",
    # turtle commands
    "forward", "backward", "left", "right",
    "penup", "pendown", "color", "width",
    "goto", "home", "clear", "bgcolor",
    "hide", "show", "speed",
}

COMMAND_NAMES = {
    "forward", "backward", "left", "right",
    "penup", "pendown", "color", "width",
    "goto", "home", "clear", "bgcolor",
    "hide", "show", "speed",
}


@dataclass
class Token:
    type: str
    value: Any
    line: int
    col: int

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"Token({self.type}, {self.value!r}, {self.line}:{self.col})"


class Lexer:
    """Convert a source string into a list of tokens."""

    def __init__(self, source: str) -> None:
        self.source = source
        self.lines = source.splitlines()
        self.pos = 0
        self.line = 1
        self.col = 1
        self.tokens: List[Token] = []

    # ----- helpers --------------------------------------------------
    def _peek(self, offset: int = 0) -> str:
        idx = self.pos + offset
        if idx >= len(self.source):
            return ""
        return self.source[idx]

    def _advance(self) -> str:
        ch = self.source[self.pos]
        self.pos += 1
        if ch == "\n":
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _error(self, message: str, line: int, col: int) -> None:
        src = self.lines[line - 1] if 0 <= line - 1 < len(self.lines) else ""
        raise LexicalError(message, line, col, src)

    # ----- main loop ------------------------------------------------
    def tokenize(self) -> List[Token]:
        while self.pos < len(self.source):
            self._skip_trivia()
            if self.pos >= len(self.source):
                break
            line, col = self.line, self.col
            ch = self._peek()

            if ch.isdigit() or (ch == "." and self._peek(1).isdigit()):
                self._read_number(line, col)
            elif ch.isalpha() or ch == "_":
                self._read_identifier(line, col)
            elif ch == '"':
                self._read_string(line, col)
            else:
                self._read_operator(line, col)

        self.tokens.append(Token("EOF", None, self.line, self.col))
        return self.tokens

    def _skip_trivia(self) -> None:
        while self.pos < len(self.source):
            ch = self._peek()
            if ch in " \t\r\n":
                self._advance()
            elif ch == "/" and self._peek(1) == "/":
                while self.pos < len(self.source) and self._peek() != "\n":
                    self._advance()
            elif ch == "/" and self._peek(1) == "*":
                start_line, start_col = self.line, self.col
                self._advance()
                self._advance()
                while self.pos < len(self.source) and not (
                    self._peek() == "*" and self._peek(1) == "/"
                ):
                    self._advance()
                if self.pos >= len(self.source):
                    self._error("Unterminated block comment", start_line, start_col)
                self._advance()  # *
                self._advance()  # /
            else:
                return

    def _read_number(self, line: int, col: int) -> None:
        start = self.pos
        while self._peek().isdigit():
            self._advance()
        if self._peek() == "." and self._peek(1).isdigit():
            self._advance()
            while self._peek().isdigit():
                self._advance()
        text = self.source[start:self.pos]
        value: float | int = float(text) if "." in text else int(text)
        self.tokens.append(Token("NUMBER", value, line, col))

    def _read_identifier(self, line: int, col: int) -> None:
        start = self.pos
        while self._peek().isalnum() or self._peek() == "_":
            self._advance()
        text = self.source[start:self.pos]
        if text in ("true", "false"):
            self.tokens.append(Token("BOOL", text == "true", line, col))
        elif text in KEYWORDS:
            self.tokens.append(Token("KEYWORD", text, line, col))
        else:
            self.tokens.append(Token("IDENT", text, line, col))

    def _read_string(self, line: int, col: int) -> None:
        self._advance()  # opening quote
        chars: List[str] = []
        while self.pos < len(self.source) and self._peek() != '"':
            ch = self._peek()
            if ch == "\\":
                self._advance()
                esc = self._advance() if self.pos < len(self.source) else ""
                chars.append({"n": "\n", "t": "\t", "\\": "\\", '"': '"'}.get(esc, esc))
            elif ch == "\n":
                self._error("Unterminated string literal", line, col)
            else:
                chars.append(self._advance())
        if self.pos >= len(self.source):
            self._error("Unterminated string literal", line, col)
        self._advance()  # closing quote
        self.tokens.append(Token("STRING", "".join(chars), line, col))

    def _read_operator(self, line: int, col: int) -> None:
        ch = self._advance()
        two = ch + self._peek()
        if two in ("==", "!=", "<=", ">="):
            self._advance()
            self.tokens.append(Token("OP", two, line, col))
            return
        single = {
            "(": "LPAREN", ")": "RPAREN",
            "{": "LBRACE", "}": "RBRACE",
            ",": "COMMA", ";": "SEMI",
        }
        if ch in single:
            self.tokens.append(Token(single[ch], ch, line, col))
            return
        if ch in "+-*/%=<>":
            self.tokens.append(Token("OP", ch, line, col))
            return
        self._error(f"Unexpected character {ch!r}", line, col)
