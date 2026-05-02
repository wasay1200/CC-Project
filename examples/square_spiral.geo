// examples/square_spiral.geo
// The example program from the GeoTurtle proposal:
// a growing square spiral followed by a small triangle.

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
