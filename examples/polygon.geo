// examples/polygon.geo
// User-defined procedures for reusable drawing logic.

to polygon(sides, length) {
    angle = 360 / sides
    repeat sides {
        forward length
        right angle
    }
}

color "green"
polygon(6, 80)

penup
goto 120, 0
pendown

color "purple"
polygon(8, 60)

penup
goto -150, 80
pendown

color "orange"
polygon(3, 100)
