"""Circuit Playground -- the Parts Drawer: fourteen cards, one for each part, filled in the first time it goes on the board (a wire,
the first time one is drawn). Each card is one plain line about what the part does in this game."""

CARDS = {
    "wire": "Joins two ends so they are the same point. It only joins at its ends.",
    "battery": "Holds a steady voltage between its plus and minus ends and pushes current round a loop.",
    "resistor": "Holds current back. Bigger numbers let less through; the amps are the volts divided by the ohms.",
    "lamp": "Glows with the voltage across it. Each lamp has a rating; far above it, it would burn out.",
    "led": "A light that only lets current one way. It needs a resistor in line or it takes far too much.",
    "switch": "A gap you can open and close. It stays how you leave it.",
    "button": "A switch that is closed only while you hold it down.",
    "pot": "A resistor with a third pin that slides along it. Turn the dial to share the resistance differently.",
    "capacitor": "Stores charge. It fills and empties a Step at a time, and passes nothing once it is full.",
    "diode": "A one-way valve: it lets current through in the direction of the arrow and drops about 0.7 V.",
    "ground": "The point every voltage is measured from. All Ground pins are joined to each other.",
    "voltmeter": "Reads the voltage between its two ends without taking any current.",
    "ammeter": "Reads the current through it, and lets it pass almost freely. It goes in the loop, not across.",
    "buzzer": "A bell that shows how loud it would be, with no sound at all.",
}
