"""Command-line interface for the GeoTurtle compiler.

Usage::

    python compiler.py input.geo                # compile and run
    python compiler.py input.geo -o output.py   # also emit Python turtle code
    python compiler.py input.geo --debug        # show every IR phase
    python compiler.py --interactive            # REPL mode
    python compiler.py input.geo --no-run       # type-check only
    python compiler.py input.geo --no-window    # run without a turtle window
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import is_dataclass, fields as dc_fields
from pathlib import Path
from typing import Any, List

from .codegen import CodeGenerator
from .errors import CompilerError
from .interpreter import Interpreter
from .ir import IRGenerator, format_ir
from .lexer import Lexer, Token
from .parser import Parser
from .semantic import SemanticAnalyzer


# ---------------------------------------------------------------------------
# Pretty-printers used by --debug.
# ---------------------------------------------------------------------------

def format_tokens(tokens: List[Token]) -> str:
    rows = []
    for t in tokens:
        rows.append(
            f"  {t.type:<8} {repr(t.value):<22} (line {t.line:>3}, col {t.col:>3})"
        )
    return "\n".join(rows)


def format_ast(node: Any, indent: int = 0) -> str:
    pad = "  " * indent
    if is_dataclass(node):
        cls = node.__class__.__name__
        body = []
        for f in dc_fields(node):
            if f.name in ("line", "col"):
                continue
            v = getattr(node, f.name)
            if isinstance(v, list):
                if not v:
                    body.append(f"{pad}  {f.name}: []")
                    continue
                body.append(f"{pad}  {f.name}:")
                for item in v:
                    body.append(format_ast(item, indent + 2))
            elif is_dataclass(v):
                body.append(f"{pad}  {f.name}:")
                body.append(format_ast(v, indent + 2))
            else:
                body.append(f"{pad}  {f.name}: {v!r}")
        loc = f"  @ line {node.line}, col {node.col}" if hasattr(node, "line") else ""
        return f"{pad}{cls}{loc}\n" + "\n".join(body) if body else f"{pad}{cls}{loc}"
    return f"{pad}{node!r}"


def format_symbols(info: dict) -> str:
    lines = ["  Globals:"]
    if info["globals"]:
        for name, kind in info["globals"]:
            lines.append(f"    - {name:<16} : {kind}")
    else:
        lines.append("    (none)")
    lines.append("  Procedures:")
    if info["procedures"]:
        for name, params in info["procedures"].items():
            lines.append(f"    - {name}({', '.join(params)})")
    else:
        lines.append("    (none)")
    return "\n".join(lines)


def _section(title: str) -> None:
    bar = "=" * 60
    print(bar)
    print(title)
    print(bar)


# ---------------------------------------------------------------------------
# Front-end pipeline.
# ---------------------------------------------------------------------------

def compile_pipeline(source: str):
    tokens = Lexer(source).tokenize()
    program = Parser(tokens, source).parse()
    sem = SemanticAnalyzer(source.splitlines())
    sym_info = sem.analyze(program)
    return tokens, program, sym_info


# ---------------------------------------------------------------------------
# Argparse driver.
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="geoturtle",
        description="GeoTurtle DSL compiler — turtle graphics, the easy way.",
    )
    p.add_argument("input", nargs="?", help="path to a .geo source file")
    p.add_argument("-o", "--output",
                   help="emit a self-contained Python turtle script to this path")
    p.add_argument("--debug", action="store_true",
                   help="print tokens, AST, symbol table, and 3-AC IR")
    p.add_argument("--interactive", "-i", action="store_true",
                   help="start an interactive REPL")
    p.add_argument("--no-run", action="store_true",
                   help="skip executing the program (compile-only)")
    p.add_argument("--no-window", action="store_true",
                   help="execute without opening a turtle window")
    return p


def main(argv: List[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.interactive:
        from .repl import REPL
        return REPL().run()

    if not args.input:
        print("error: input file required (or pass --interactive)", file=sys.stderr)
        return 2

    path = Path(args.input)
    if not path.is_file():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 2
    if path.suffix not in (".geo", ".gt"):
        print(
            f"warning: expected .geo extension, got {path.suffix!r}",
            file=sys.stderr,
        )

    source = path.read_text(encoding="utf-8")

    try:
        tokens, program, sym_info = compile_pipeline(source)
    except CompilerError as e:
        print(e.detailed(), file=sys.stderr)
        return 1

    if args.debug:
        _section("PHASE 1 — TOKENS")
        print(format_tokens(tokens))
        print()
        _section("PHASE 2 — ABSTRACT SYNTAX TREE")
        print(format_ast(program))
        print()
        _section("PHASE 3 — SYMBOL TABLE")
        print(format_symbols(sym_info))
        print()
        _section("PHASE 4 — INTERMEDIATE REPRESENTATION (3-AC)")
        print(format_ir(IRGenerator().generate(program)))
        print()
        _section("PHASE 5 — TARGET (Python turtle)")
        print(CodeGenerator().generate(program))
        print()

    if args.output:
        target = Path(args.output)
        target.write_text(CodeGenerator().generate(program), encoding="utf-8")
        print(f"generated: {target}")

    if not args.no_run:
        try:
            interp = Interpreter(
                use_turtle=not args.no_window,
                source_lines=source.splitlines(),
            )
            interp.run(program)
            interp.finish(block=not args.no_window)
        except CompilerError as e:
            print(e.detailed(), file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
