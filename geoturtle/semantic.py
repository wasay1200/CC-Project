"""Semantic analysis pass.

Performs:

* a forward-pass collection of procedure definitions so that procedures
  can be called before they are textually defined,
* scope tracking for variables and procedure parameters,
* undefined-variable / undefined-procedure detection,
* arity checks on procedure calls,
* `return` outside of a procedure rejection.
"""

from __future__ import annotations

from typing import Dict, List

from . import ast_nodes as ast
from .errors import SemanticError


class SemanticAnalyzer:
    def __init__(self, source_lines: List[str] | None = None) -> None:
        self.source_lines = source_lines or []
        self.scopes: List[Dict[str, str]] = [{}]
        self.procs: Dict[str, ast.ProcDef] = {}
        self.in_proc = 0

    # ----- helpers --------------------------------------------------
    def _error(self, message: str, node) -> None:
        line = getattr(node, "line", 0)
        col = getattr(node, "col", 0)
        src = self.source_lines[line - 1] if 0 <= line - 1 < len(self.source_lines) else ""
        raise SemanticError(message, line, col, src)

    def _push(self) -> None:
        self.scopes.append({})

    def _pop(self) -> None:
        self.scopes.pop()

    def _define(self, name: str, kind: str = "variable") -> None:
        self.scopes[-1][name] = kind

    def _resolve(self, name: str) -> str | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    # ----- entry ---------------------------------------------------
    def analyze(self, program: ast.Program) -> dict:
        # First pass: collect every procedure definition (forward
        # references are allowed and useful for mutually recursive
        # procedures).
        for stmt in program.statements:
            if isinstance(stmt, ast.ProcDef):
                if stmt.name in self.procs:
                    self._error(f"procedure {stmt.name!r} redefined", stmt)
                self.procs[stmt.name] = stmt
        # Second pass: scope and reference checks.
        for stmt in program.statements:
            self._visit(stmt)
        return {
            "globals": [(n, k) for n, k in self.scopes[0].items()],
            "procedures": {
                name: list(proc.params) for name, proc in self.procs.items()
            },
        }

    # ----- visitor dispatch ----------------------------------------
    def _visit(self, node) -> None:
        method = getattr(self, f"_v_{node.__class__.__name__}", None)
        if method is None:
            return
        method(node)

    # ----- expression visitors -------------------------------------
    def _v_Number(self, n) -> None: ...
    def _v_String(self, n) -> None: ...
    def _v_Bool(self, n) -> None: ...

    def _v_Var(self, n) -> None:
        if self._resolve(n.name) is None:
            self._error(f"undefined variable {n.name!r}", n)

    def _v_BinOp(self, n) -> None:
        self._visit(n.left)
        self._visit(n.right)

    def _v_UnaryOp(self, n) -> None:
        self._visit(n.operand)

    # ----- statement visitors --------------------------------------
    def _v_Assign(self, n) -> None:
        self._visit(n.value)
        # Variable enters scope after the right-hand side has been
        # checked; this lets ``x = x + 1`` correctly fail when ``x`` was
        # not previously defined.
        self._define(n.name)

    def _v_Command(self, n) -> None:
        for a in n.args:
            self._visit(a)

    def _v_Repeat(self, n) -> None:
        self._visit(n.count)
        self._push()
        for s in n.body:
            self._visit(s)
        self._pop()

    def _v_If(self, n) -> None:
        self._visit(n.cond)
        self._push()
        for s in n.then_branch:
            self._visit(s)
        self._pop()
        if n.else_branch:
            self._push()
            for s in n.else_branch:
                self._visit(s)
            self._pop()

    def _v_ProcDef(self, n) -> None:
        self.in_proc += 1
        self._push()
        for p in n.params:
            self._define(p, "parameter")
        for s in n.body:
            self._visit(s)
        self._pop()
        self.in_proc -= 1

    def _v_ProcCall(self, n) -> None:
        if n.name not in self.procs:
            self._error(f"undefined procedure {n.name!r}", n)
        proc = self.procs[n.name]
        if len(n.args) != len(proc.params):
            self._error(
                f"procedure {n.name!r} expects {len(proc.params)} "
                f"argument(s), got {len(n.args)}",
                n,
            )
        for a in n.args:
            self._visit(a)

    def _v_Return(self, n) -> None:
        if not self.in_proc:
            self._error("'return' used outside of a procedure", n)
        if n.value is not None:
            self._visit(n.value)

    def _v_Program(self, n) -> None:
        for s in n.statements:
            self._visit(s)
