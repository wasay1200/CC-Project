"""Recursive-descent parser that turns tokens into an AST.

Grammar (informal)::

    program     := statement*
    statement   := assignment | proc_def | repeat_stmt | if_stmt
                 | return_stmt | command | proc_call
    assignment  := IDENT '=' expression
    proc_def    := 'to' IDENT '(' params? ')' block
    repeat_stmt := 'repeat' expression block
    if_stmt     := 'if' expression block ('else' block)?
    return_stmt := 'return' expression?
    command     := KEYWORD expression*
    proc_call   := IDENT '(' args? ')'
    block       := '{' statement* '}'
    expression  := or_expr
    or_expr     := and_expr ('or' and_expr)*
    and_expr    := cmp_expr ('and' cmp_expr)*
    cmp_expr    := add_expr (('=='|'!='|'<'|'>'|'<='|'>=') add_expr)?
    add_expr    := mul_expr (('+'|'-') mul_expr)*
    mul_expr    := unary (('*'|'/'|'%') unary)*
    unary       := ('-'|'not') unary | atom
    atom        := NUMBER | STRING | BOOL | IDENT [proc_call_tail]
                 | '(' expression ')'
"""

from __future__ import annotations

from typing import List

from . import ast_nodes as ast
from .errors import ParseError
from .lexer import COMMAND_NAMES, Token


_ZERO_ARG_CMDS = {"penup", "pendown", "home", "clear", "hide", "show"}
_ONE_ARG_CMDS = {"forward", "backward", "left", "right", "color",
                 "width", "bgcolor", "speed"}
_TWO_ARG_CMDS = {"goto"}


class Parser:
    """Convert a list of tokens (terminated by EOF) into a :class:`Program`."""

    def __init__(self, tokens: List[Token], source: str) -> None:
        self.tokens = tokens
        self.pos = 0
        self.source_lines = source.splitlines()

    # ----- helpers --------------------------------------------------
    def _cur(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        return self.tokens[idx] if idx < len(self.tokens) else self.tokens[-1]

    def _at_value(self, *values: str) -> bool:
        return self._cur().value in values

    def _at_type(self, *types: str) -> bool:
        return self._cur().type in types

    def _eat_type(self, type_: str) -> Token:
        tok = self._cur()
        if tok.type != type_:
            self._error(f"expected {type_}, got {tok.type} {tok.value!r}", tok)
        self.pos += 1
        return tok

    def _eat_value(self, value: str) -> Token:
        tok = self._cur()
        if tok.value != value:
            self._error(f"expected {value!r}, got {tok.value!r}", tok)
        self.pos += 1
        return tok

    def _error(self, message: str, tok: Token) -> None:
        src = self.source_lines[tok.line - 1] if 0 <= tok.line - 1 < len(self.source_lines) else ""
        raise ParseError(message, tok.line, tok.col, src)

    # ----- entry points --------------------------------------------
    def parse(self) -> ast.Program:
        statements = []
        while not self._at_type("EOF"):
            statements.append(self._statement())
            while self._at_type("SEMI"):
                self.pos += 1
        return ast.Program(statements=statements)

    def _block(self) -> List:
        self._eat_type("LBRACE")
        body = []
        while not self._at_type("RBRACE", "EOF"):
            body.append(self._statement())
            while self._at_type("SEMI"):
                self.pos += 1
        if self._at_type("EOF"):
            self._error("unexpected end of input, expected '}'", self._cur())
        self._eat_type("RBRACE")
        return body

    # ----- statements ----------------------------------------------
    def _statement(self):
        tok = self._cur()
        if tok.type == "KEYWORD":
            kw = tok.value
            if kw == "repeat":
                return self._repeat()
            if kw == "if":
                return self._if()
            if kw == "to":
                return self._proc_def()
            if kw == "return":
                return self._return()
            if kw in COMMAND_NAMES:
                return self._command()
        if tok.type == "IDENT":
            nxt = self._peek(1)
            if nxt.value == "=" and nxt.type == "OP":
                return self._assign()
            if nxt.type == "LPAREN":
                return self._proc_call_stmt()
        self._error(f"unexpected token {tok.value!r}", tok)

    def _assign(self) -> ast.Assign:
        ident = self._eat_type("IDENT")
        self._eat_value("=")
        value = self._expression()
        return ast.Assign(ident.value, value, ident.line, ident.col)

    def _repeat(self) -> ast.Repeat:
        kw = self._eat_value("repeat")
        count = self._expression()
        body = self._block()
        return ast.Repeat(count, body, kw.line, kw.col)

    def _if(self) -> ast.If:
        kw = self._eat_value("if")
        cond = self._expression()
        then_branch = self._block()
        else_branch: List = []
        if self._at_value("else"):
            self.pos += 1
            else_branch = self._block()
        return ast.If(cond, then_branch, else_branch, kw.line, kw.col)

    def _proc_def(self) -> ast.ProcDef:
        kw = self._eat_value("to")
        name = self._eat_type("IDENT").value
        self._eat_type("LPAREN")
        params: List[str] = []
        if not self._at_type("RPAREN"):
            params.append(self._eat_type("IDENT").value)
            while self._at_type("COMMA"):
                self.pos += 1
                params.append(self._eat_type("IDENT").value)
        self._eat_type("RPAREN")
        body = self._block()
        return ast.ProcDef(name, params, body, kw.line, kw.col)

    def _return(self) -> ast.Return:
        kw = self._eat_value("return")
        if self._at_type("RBRACE", "EOF", "SEMI"):
            return ast.Return(None, kw.line, kw.col)
        return ast.Return(self._expression(), kw.line, kw.col)

    def _proc_call_stmt(self) -> ast.ProcCall:
        ident = self._eat_type("IDENT")
        return self._finish_proc_call(ident)

    def _finish_proc_call(self, ident: Token) -> ast.ProcCall:
        self._eat_type("LPAREN")
        args = []
        if not self._at_type("RPAREN"):
            args.append(self._expression())
            while self._at_type("COMMA"):
                self.pos += 1
                args.append(self._expression())
        self._eat_type("RPAREN")
        return ast.ProcCall(ident.value, args, ident.line, ident.col)

    def _command(self) -> ast.Command:
        kw = self._eat_type("KEYWORD")
        name = kw.value
        if name in _ZERO_ARG_CMDS:
            return ast.Command(name, [], kw.line, kw.col)
        if name in _ONE_ARG_CMDS:
            arg = self._expression()
            return ast.Command(name, [arg], kw.line, kw.col)
        if name in _TWO_ARG_CMDS:
            a = self._expression()
            # Multi-argument commands separate arguments with a comma so
            # that ``goto -120, -120`` is unambiguous (otherwise the
            # subtraction operator would eat the second argument).
            self._eat_type("COMMA")
            b = self._expression()
            return ast.Command(name, [a, b], kw.line, kw.col)
        self._error(f"unknown command {name!r}", kw)

    # ----- expressions ---------------------------------------------
    def _expression(self):
        return self._or()

    def _or(self):
        left = self._and()
        while self._at_value("or"):
            tok = self._cur(); self.pos += 1
            right = self._and()
            left = ast.BinOp("or", left, right, tok.line, tok.col)
        return left

    def _and(self):
        left = self._compare()
        while self._at_value("and"):
            tok = self._cur(); self.pos += 1
            right = self._compare()
            left = ast.BinOp("and", left, right, tok.line, tok.col)
        return left

    def _compare(self):
        left = self._add()
        if self._at_value("==", "!=", "<", ">", "<=", ">="):
            tok = self._cur(); self.pos += 1
            right = self._add()
            return ast.BinOp(tok.value, left, right, tok.line, tok.col)
        return left

    def _add(self):
        left = self._mul()
        while self._at_value("+", "-"):
            tok = self._cur(); self.pos += 1
            right = self._mul()
            left = ast.BinOp(tok.value, left, right, tok.line, tok.col)
        return left

    def _mul(self):
        left = self._unary()
        while self._at_value("*", "/", "%"):
            tok = self._cur(); self.pos += 1
            right = self._unary()
            left = ast.BinOp(tok.value, left, right, tok.line, tok.col)
        return left

    def _unary(self):
        if self._at_value("-", "not"):
            tok = self._cur(); self.pos += 1
            operand = self._unary()
            return ast.UnaryOp(tok.value, operand, tok.line, tok.col)
        return self._atom()

    def _atom(self):
        tok = self._cur()
        if tok.type == "NUMBER":
            self.pos += 1
            return ast.Number(tok.value, tok.line, tok.col)
        if tok.type == "STRING":
            self.pos += 1
            return ast.String(tok.value, tok.line, tok.col)
        if tok.type == "BOOL":
            self.pos += 1
            return ast.Bool(tok.value, tok.line, tok.col)
        if tok.type == "IDENT":
            self.pos += 1
            if self._at_type("LPAREN"):
                return self._finish_proc_call(tok)
            return ast.Var(tok.value, tok.line, tok.col)
        if tok.type == "LPAREN":
            self.pos += 1
            expr = self._expression()
            self._eat_type("RPAREN")
            return expr
        self._error(f"unexpected token {tok.value!r} in expression", tok)
