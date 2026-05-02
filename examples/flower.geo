// examples/flower.geo
// Nested loops produce a colourful flower-like pattern.

bgcolor "black"
width 2
speed 10

to petal(size) {
    repeat 4 {
        forward size
        right 90
    }
}

i = 0
repeat 36 {
    if i % 4 == 0 { color "red"    }
    if i % 4 == 1 { color "yellow" }
    if i % 4 == 2 { color "cyan"   }
    if i % 4 == 3 { color "magenta"}
    petal(80)
    right 10
    i = i + 1
}
