"""Interactive read–eval–print loop for GeoTurtle.

The REPL keeps a single :class:`~geoturtle.interpreter.Interpreter` alive
across inputs so that variables, procedures, and the turtle's screen
state persist between commands. Multi-line input is supported: the
prompt continues until every opening ``{`` has a matching ``}``.

Meta-commands all start with ``:`` and let the user inspect the
intermediate representations of any snippet without executing it.
"""

from __future__ import annotations

from typing import List

from .errors import CompilerError
from .interpreter import Interpreter
from .ir import IRGenerator, format_ir
from .lexer import Lexer
from .parser import Parser


_BANNER = (
    "GeoTurtle REPL  ·  type :help for commands, :exit to quit\n"
    "Variables, procedures, and the canvas persist across inputs."
)


_HELP = """
Available REPL commands:
  :help                 show this message
  :tokens <code>        tokenize a snippet without running it
  :ast <code>           pretty-print the parsed AST
  :ir <code>            print the 3-address intermediate representation
  :env                  list current variable bindings
  :procs                list user-defined procedures
  :clear                erase the canvas (turtle.clear)
  :reset                reset the interpreter state
  :exit, :quit, :q      leave the REPL
""".rstrip()


class REPL:
    def __init__(self) -> None:
        self.interpreter = Interpreter(use_turtle=True)

    # ----- entry ---------------------------------------------------
    def run(self) -> int:
        print(_BANNER)
        buffer = ""
        while True:
            prompt = ">>> " if not buffer else "... "
            try:
                line = input(prompt)
            except EOFError:
                print()
                break
            except KeyboardInterrupt:
                print("\n(use :exit to quit)")
                buffer = ""
                continue

            if not buffer and line.strip().startswith(":"):
                if not self._meta(line.strip()):
                    break
                continue

            buffer = (buffer + "\n" + line) if buffer else line
            if not self._is_complete(buffer):
                continue
            self._execute(buffer)
            buffer = ""

        try:
            self.interpreter.update_screen()
        except Exception:
            pass
        return 0

    # ----- evaluation ----------------------------------------------
    def _execute(self, code: str) -> None:
        if not code.strip():
            return
        try:
            tokens = Lexer(code).tokenize()
            program = Parser(tokens, code).parse()
            self.interpreter.source_lines = code.splitlines()
            self.interpreter.run(program)
            self.interpreter.update_screen()
        except CompilerError as e:
            print(e.detailed())

    @staticmethod
    def _is_complete(code: str) -> bool:
        depth = 0
        in_string = False
        escape = False
        for ch in code:
            if in_string:
                if escape:
                    escape = False
                elif ch == "\\":
                    escape = True
                elif ch == '"':
                    in_string = False
            else:
                if ch == '"':
                    in_string = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
        return depth <= 0 and not in_string

    # ----- meta-commands -------------------------------------------
    def _meta(self, line: str) -> bool:
        if line in (":exit", ":quit", ":q"):
            return False
        if line in (":help", ":?"):
            print(_HELP); return True
        if line == ":env":
            self._show_env(); return True
        if line == ":procs":
            self._show_procs(); return True
        if line == ":clear":
            try:
                if self.interpreter.turtle is not None:
                    self.interpreter.turtle.clear()
                self.interpreter.update_screen()
            except Exception as exc:
                print(f"could not clear: {exc}")
            return True
        if line == ":reset":
            try:
                if self.interpreter.turtle is not None:
                    self.interpreter.turtle.reset()
            except Exception:
                pass
            self.interpreter = Interpreter(use_turtle=True)
            print("interpreter reset.")
            return True

        for prefix in (":tokens", ":ast", ":ir"):
            if line == prefix or line.startswith(prefix + " "):
                snippet = line[len(prefix):].strip()
                if not snippet:
                    print(f"usage: {prefix} <code>")
                    return True
                self._show(prefix, snippet)
                return True

        print(f"unknown command: {line}  (try :help)")
        return True

    def _show_env(self) -> None:
        env = self.interpreter.env
        if not env.vars:
            print("  (no variables defined)")
            return
        for name, value in env.vars.items():
            print(f"  {name} = {value!r}")

    def _show_procs(self) -> None:
        procs = self.interpreter.procs
        if not procs:
            print("  (no procedures defined)")
            return
        for name, proc in procs.items():
            print(f"  {name}({', '.join(proc.params)})")

    def _show(self, kind: str, snippet: str) -> None:
        try:
            tokens = Lexer(snippet).tokenize()
            if kind == ":tokens":
                for t in tokens:
                    print(f"  {t.type:<8} {repr(t.value):<22} (line {t.line}, col {t.col})")
                return
            program = Parser(tokens, snippet).parse()
            if kind == ":ast":
                from .cli import format_ast
                print(format_ast(program)); return
            if kind == ":ir":
                print(format_ir(IRGenerator().generate(program)))
        except CompilerError as e:
            print(e.detailed())
