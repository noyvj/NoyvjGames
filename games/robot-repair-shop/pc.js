/* Robot Repair Shop, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar buttons,
   which the Desktop layout turns into icons, the Menu and windows, and puts the Test Rig and hints in a side column. index.html uses these steps when
   they exist (window.ROBOT_REPAIR_PC_TUTORIAL_STEPS) and its own otherwise. */
window.ROBOT_REPAIR_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to Sparrow Row",
    text: "Quirky robots roll in with their wires crossed. Your job is to put them right. Nothing is timed and nothing is lost. This walkthrough covers the Desktop layout. Skip any time, and reopen it from the Menu.",
  },
  {
    selector: "#figure-holder",
    title: "The robot",
    text: "This is whoever is on the bench. When you press a command, the part that moves wiggles, is outlined, and is named underneath.",
  },
  {
    selector: "#probe-buttons",
    title: "Probes are free",
    text: "Click a command (or press its number) to see what it does now. Probing tells you where each port leads. Press as often as you like.",
  },
  {
    selector: "#bays-holder",
    title: "The patch bay",
    text: "Drag a cable from a command to a port, or click the cable then the port. The other cable takes the old port. The lists under the patch bay do the same.",
  },
  {
    selector: "#test-button",
    title: "The Test Rig",
    text: "In the column on the right. It runs every command and says Right or Wrong. A wrong run costs nothing but the few-probes tag.",
  },
  {
    selector: "#hint-button",
    title: "Hints are free",
    text: "A nudge says what to press, a hint names one right cable, and the answer draws them all. They only come when you press.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order. Every repair counts toward something on the screen.",
  },
  {
    selector: "#difficulty-panel",
    title: "Easy, Normal or Hard",
    text: "Normal is the game as designed. Easy and Hard only change how much help the hint ladder gives. Nothing is locked by any choice.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the robots, the Friends shelf, Achievements and Settings. The Menu, or Escape when nothing else is open, holds the rest: this tutorial, About and What's New. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Take your time. The shop is saved as you go.",
  },
];
