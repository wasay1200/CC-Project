# GeoTurtle

> CS4031 — Compiler Construction · Spring 2026 · Course Project

GeoTurtle is a small domain-specific language for drawing geometric
shapes, patterns, and simple animations using turtle-style commands.
Source files use the `.geo` extension and are processed by a complete
compiler pipeline written in pure Python.

```
.geo source ─► Lexer ─► Parser ─► Semantic ─► IR ─► (codegen | interpreter)
                                                         │            │
                                                  Python turtle    drawing
```

---

## Quick start

GeoTurtle requires only **Python 3.10+** with a working `tkinter`
installation (which is bundled with CPython on macOS, Windows, and most
Linux distributions). There are no third-party dependencies.

```bash
# Run a program (opens a turtle graphics window)
python compiler.py examples/square_spiral.geo

# Emit a self-contained Python turtle script
python compiler.py examples/square_spiral.geo -o spiral.py

# Show every intermediate representation (tokens, AST, symbol table, IR, target)
python compiler.py examples/square_spiral.geo --debug --no-run

# Start the interactive REPL
python compiler.py --interactive

# Compile-only (type/scope check without running)
python compiler.py examples/polygon.geo --no-run --no-window
```

---

## CLI reference

| Form | Behaviour |
| --- | --- |
| `python compiler.py input.geo` | Compile and execute the program in a turtle window. |
| `python compiler.py input.geo -o output.py` | Compile and emit a stand-alone Python turtle script. |
| `python compiler.py input.geo --debug` | Print tokens, AST, symbol table, three-address IR, and target Python code. |
| `python compiler.py --interactive` | Drop into the GeoTurtle REPL. |
| `python compiler.py input.geo --no-run` | Front-end only (lex, parse, type-check). |
| `python compiler.py input.geo --no-window` | Run the program but don't open a turtle window (useful for tests). |

The REPL supports `:help`, `:tokens <code>`, `:ast <code>`, `:ir <code>`,
`:env`, `:procs`, `:clear`, `:reset`, and `:exit`.

Diagnostics carry exact line and column information and are rendered
with a caret pointing at the offending source location, e.g.

```
SyntaxError [line 5, col 13]: expected '}', got KEYWORD 'forward'
     5 |     forward step
                     ^
```

---

## The language at a glance

### Movement and pen commands

```text
forward N         backward N        left N            right N
penup             pendown           color "red"       width 3
goto X, Y         home              clear             bgcolor "black"
hide              show              speed N
```

### Variables and arithmetic

```text
step = 20
step = step + 10
angle = 360 / sides
```

Operators: `+ - * / %`, comparisons `== != < > <= >=`, and the
short-circuiting `and`, `or`, `not` keywords. Parentheses group as
expected.

### Control flow

```text
repeat 8 {
    forward step
    right 90
}

if step > 100 {
    color "red"
} else {
    color "blue"
}
```

### User-defined procedures

```text
to polygon(sides, length) {
    angle = 360 / sides
    repeat sides {
        forward length
        right angle
    }
}

polygon(6, 80)
```

Procedures introduce a new scope, may be mutually recursive (forward
references are resolved during a first analysis pass), and can `return`
a value.

### Comments

```text
// single-line comment
/* block
   comment */
```

---

## Project layout

```
.
├── compiler.py                 # thin CLI entry point
├── geoturtle/                  # the compiler package
│   ├── __init__.py
│   ├── errors.py               # CompilerError + diagnostic formatting
│   ├── lexer.py                # tokenizer with line/col tracking
│   ├── ast_nodes.py            # AST node dataclasses
│   ├── parser.py               # recursive-descent parser
│   ├── semantic.py             # scope + reference checks
│   ├── ir.py                   # three-address-code generator (--debug)
│   ├── codegen.py              # Python turtle code generator (-o)
│   ├── interpreter.py          # tree-walking executor
│   ├── repl.py                 # interactive mode
│   └── cli.py                  # argparse driver + pretty printers
├── examples/                   # sample .geo programs
│   ├── square_spiral.geo       # the proposal's example
│   ├── polygon.geo
│   ├── flower.geo
│   └── star.geo
├── CC_Project_Proposal.md      # the original proposal
├── requirements.txt
└── README.md                   # this file
```

The legacy single-file prototype (`geoturtle.py` + `game.gt`) is kept
alongside for reference; it is **not** used by the current compiler.

---

## Compiler pipeline in detail

| Phase | Module | Output |
| --- | --- | --- |
| Lexical analysis | `geoturtle/lexer.py` | List of `Token`s with line / column |
| Parsing | `geoturtle/parser.py` | AST rooted at a `Program` node |
| Semantic analysis | `geoturtle/semantic.py` | Symbol table; raises on undefined names, arity errors, etc. |
| IR generation | `geoturtle/ir.py` | Flat 3-address code listing (debug only) |
| Code generation | `geoturtle/codegen.py` | Self-contained Python turtle script |
| Execution | `geoturtle/interpreter.py` | Live drawing in a turtle window |

Both back-ends (codegen and interpreter) consume the validated AST
directly, so you can switch between them simply by passing or omitting
`-o`.

---

## Example: the proposal program

`examples/square_spiral.geo`:

```text
step = 20
color "blue"
repeat 8 {
    forward step
    right 90
    step = step + 10
}

penup
goto -120, -120
pendown

color "red"
repeat 3 {
    forward 60
    right 120
}
```

Run with `python compiler.py examples/square_spiral.geo` — a window
opens, the turtle draws a growing square spiral in blue, lifts its pen,
relocates, and finishes with a small red triangle.
