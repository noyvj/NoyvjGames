/* Repair the Ship's Code, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar
   buttons, which the Desktop layout turns into icons, the Menu and windows, and puts the ship in a side column. index.html uses these steps when they
   exist (window.SHIP_CODE_PC_TUTORIAL_STEPS) and its own otherwise. */
window.SHIP_CODE_PC_TUTORIAL_STEPS = [
  {
    title: "The Wren needs you",
    text: "The ship is limping home on broken code. Each system is one short function with something wrong in it. Nothing is timed and nothing is lost. Skip any time and reopen this from the Menu.",
  },
  {
    selector: "#ship-map",
    title: "Thirty-six systems",
    text: "In the column on the right: six chapters of six. Press any one to open it. A repaired system lights up with a tick.",
  },
  {
    selector: "#level-system",
    title: "What it should do",
    text: "Read this first. It is the whole rule the function has to follow.",
  },
  {
    selector: "#test-list",
    title: "The tests",
    text: "Each says what is asked and what should come back. Open one to see the details, and any error in plain words.",
  },
  {
    selector: "#run-button",
    title: "Run is free",
    text: "Run as often as you like, with the button or Control and Enter. Reset code brings the broken version back.",
  },
  {
    selector: "#hint-button",
    title: "Hints are free",
    text: "A nudge names the line, a hint names the kind of bug, and the answer shows the change. Only when you press.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Bug Bestiary, Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New.",
  },
  {
    title: "You are ready",
    text: "Start with the Fuel gauge, or anywhere you like. Your repairs are saved as you go.",
  },
];
