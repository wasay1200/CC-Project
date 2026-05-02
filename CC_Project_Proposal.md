**CS4031 – Compiler Construction**

**Course Project Proposal**

**Spring 2026**

| Project Title: | GeoTurtle |
| :---- | :---- |
| **Theme:** | Turtle Graphics DSL |

---

1\. Language Concept  
GeoTurtle is a small domain-specific language for drawing geometric shapes, patterns, and simple animations using turtle-style commands. It is designed for beginners and students who want an easy way to express visual ideas without writing low-level graphics code. The language uses readable commands for movement, rotation, pen control, color, loops, and reusable procedures. Our compiler will process GeoTurtle source files and execute them through a Python-based turtle graphics runtime.

2\. Key Features  
(List 3-5 core features your language will support.)

* Feature 1: Movement commands such as forward, backward, left, and right

* Feature 2: Pen commands including penup, pendown, color, and width

* Feature 3: Repeat loops for drawing polygons, spirals, and patterns

* Feature 4: Variables and arithmetic expressions for sizes and angles

* Feature 5: User-defined procedures for reusable drawing logic

3\. Example Program  
(Provide at least one small but concrete code snippet showing what your language looks like.)

text

// Draw a square spiral and a triangle

step \= 20

color "blue"

repeat 8 {

    forward step

    right 90

    step \= step \+ 10

}

color "red"

repeat 3 {

    forward 60

    right 120

}

4\. Target Output  
(What does your compiler produce?)

* Direct execution and display of results through a turtle graphics interpreter

* Optional generated Python turtle code for the final drawing

* Intermediate representation in debug mode for testing compiler phases

* A simple drawing window that renders the final geometric output

* Meaningful error messages with line and column information during compilation

* Other: Source files will use the custom .geo extension

5\. Expected Challenges  
(Identify 2-3 potential technical or design difficulties.)

* Challenge 1: Designing an unambiguous grammar for loops, procedures, and nested drawing blocks.

* Challenge 2: Building semantic checks for undefined variables or procedures and invalid command arguments.

* Challenge 3: Translating high-level drawing constructs into a consistent intermediate representation and executable turtle actions.

