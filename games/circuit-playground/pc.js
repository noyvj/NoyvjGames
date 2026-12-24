/* Circuit Playground, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names
   toolbar buttons, which the Desktop layout turns into icons, the Menu and windows, and puts the parts and the job in a side column.
   index.html uses these steps when they exist (window.CIRCUIT_PC_TUTORIAL_STEPS) and its own otherwise. */
window.CIRCUIT_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to Lowfield Station",
    text: "This is a workbench for circuits, in the Desktop layout. Nothing breaks, nothing is timed and nothing is lost. Skip any time, and reopen this from the Menu.",
  },
  {
    selector: "#drawer-panel",
    title: "The parts",
    text: "In the column on the right. Press a part to put it on the board. Start with a battery and a lamp.",
  },
  {
    selector: "#board-holder",
    title: "The board",
    text: "Click the end of one part, then the end of another, to wire them, or drag between them. A lamp needs a wire to it and a wire back.",
  },
  {
    selector: "#part-card",
    title: "The part card",
    text: "Pick a part to see its volts, amps and power, change its value, flip a switch, move it or remove it.",
  },
  {
    selector: "#undo-button",
    title: "Undo and Clear",
    text: "Both are free. Try anything.",
  },
  {
    selector: "#step-button",
    title: "Step",
    text: "Capacitors charge a Step at a time, and only when you press it, or the S key.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order. Everything you build counts toward something.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Workbench jobs, the Workshop Wall, Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New.",
  },
  {
    title: "You are ready",
    text: "Take your time. The bench is saved as you go.",
  },
];
