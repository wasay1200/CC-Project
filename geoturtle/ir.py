"""Three-address-code intermediate representation.

The goal of this pass is to make the compiler's translation of the
source program **inspectable** in `--debug` mode. Each instruction is a
small tuple printed in a flat, label/jump style that is easy to read and
that makes the control flow of `repeat`, `if`, and procedure calls
explicit.

The interpreter does not depend on this IR; it walks the AST directly.
"""

from __future__ import annotations

from typing import Any, List, Tuple

from . import ast_nodes as ast


Instruction = Tuple[Any, ...]


class IRGenerator:
    def __init__(self) -> None:
        self.instructions: List[Instruction] = []
        self._tmp = 0
        self._lbl = 0

    # ----- helpers --------------------------------------------------
    def _new_temp(self) -> str:
        self._tmp += 1
        return f"t{self._tmp}"

    def _new_label(self, hint: str = "L") -> str:
        self._lbl += 1
        return f"{hint}{self._lbl}"

    def _emit(self, *parts: Any) -> None:
        self.instructions.append(parts)

    # ----- entry ---------------------------------------------------
    def generate(self, program: ast.Program) -> List[Instruction]:
        for stmt in program.statements:
            self._gen(stmt)
        return self.instructions

    def _gen(self, node):
        return getattr(self, f"_g_{node.__class__.__name__}")(node)

    # ----- expressions ---------------------------------------------
    def _g_Number(self, n) -> str:
        t = self._new_temp()
        self._emit(t, "=", repr(n.value))
        return t

    def _g_String(self, n) -> str:
        t = self._new_temp()
        self._emit(t, "=", repr(n.value))
        return t

    def _g_Bool(self, n) -> str:
        t = self._new_temp()
        self._emit(t, "=", "true" if n.value else "false")
        return t

    def _g_Var(self, n) -> str:
        return n.name

    def _g_BinOp(self, n) -> str:
        l = self._gen(n.left)
        r = self._gen(n.right)
        t = self._new_temp()
        self._emit(t, "=", l, n.op, r)
        return t

    def _g_UnaryOp(self, n) -> str:
        v = self._gen(n.operand)
        t = self._new_temp()
        self._emit(t, "=", n.op, v)
        return t

    def _g_ProcCall(self, n) -> str:
        args = [self._gen(a) for a in n.args]
        for a in args:
            self._emit("PARAM", a)
        t = self._new_temp()
        self._emit(t, "=", "CALL", n.name, len(args))
        return t

    # ----- statements ----------------------------------------------
    def _g_Assign(self, n) -> None:
        v = self._gen(n.value)
        self._emit(n.name, "=", v)

    def _g_Command(self, n) -> None:
        args = [self._gen(a) for a in n.args]
        if args:
            self._emit("CMD", n.name, ", ".join(args))
        else:
            self._emit("CMD", n.name)

    def _g_Repeat(self, n) -> None:
        count_val = self._gen(n.count)
        counter = self._new_temp()
        self._emit(counter, "=", count_val)
        loop = self._new_label("L_loop")
        end = self._new_label("L_end")
        self._emit("LABEL", loop)
        self._emit("IF", counter, "<=", "0", "JMP", end)
        for s in n.body:
            self._gen(s)
        self._emit(counter, "=", counter, "-", "1")
        self._emit("JMP", loop)
        self._emit("LABEL", end)

    def _g_If(self, n) -> None:
        cond = self._gen(n.cond)
        else_lbl = self._new_label("L_else")
        end_lbl = self._new_label("L_endif")
        self._emit("IFFALSE", cond, "JMP", else_lbl)
        for s in n.then_branch:
            self._gen(s)
        self._emit("JMP", end_lbl)
        self._emit("LABEL", else_lbl)
        for s in n.else_branch:
            self._gen(s)
        self._emit("LABEL", end_lbl)

    def _g_ProcDef(self, n) -> None:
        skip_lbl = self._new_label("L_skip")
        self._emit("JMP", skip_lbl)
        self._emit("LABEL", f"proc_{n.name}")
        for p in n.params:
            self._emit("RECV", p)
        for s in n.body:
            self._gen(s)
        self._emit("RETURN")
        self._emit("LABEL", skip_lbl)

    def _g_Return(self, n) -> None:
        if n.value is not None:
            v = self._gen(n.value)
            self._emit("RETURN", v)
        else:
            self._emit("RETURN")


def format_ir(instructions: List[Instruction]) -> str:
    """Pretty-print a flat IR listing."""
    lines = []
    for instr in instructions:
        if instr and instr[0] == "LABEL":
            lines.append(f"{instr[1]}:")
        else:
            lines.append("    " + " ".join(str(x) for x in instr))
    return "\n".join(lines)
