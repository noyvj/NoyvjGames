/* Zero-G Shift, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar buttons, which
   the Desktop layout turns into icons, the Menu and windows, and puts the thrust buttons and hints in a side column. index.html uses these steps when they
   exist (window.ZERO_G_SHIFT_PC_TUTORIAL_STEPS) and its own otherwise. */
window.ZERO_G_SHIFT_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome aboard the Marrow",
    text: "You are a loader in a bay with no gravity. Every thrust sends you or a crate gliding until something stops it. Dock every crate. Nothing is timed and nothing is lost. This walkthrough covers the Desktop layout. Skip it any time, and reopen it from the Menu.",
  },
  {
    selector: "#bay-holder",
    title: "The bay",
    text: "You are the round suit. A crate has a shape and a letter, and its pad is a dashed outline of the same shape and letter. Slide into a loose crate and you stop while it glides on. A pad catches a crate of its own kind.",
  },
  {
    selector: "#thrust-pad",
    title: "Thrusting",
    text: "Press the arrow keys or W, A, S and D, drag across the bay, or click these four buttons, in the column on the right. Every thrust goes until something blocks the way.",
  },
  {
    selector: "#back-button",
    title: "Step back and Restart",
    text: "Both are free and unlimited. Step back (Z) undoes one move; Restart (R) puts the bay back at its start, and Step back straight after it brings your attempt back.",
  },
  {
    selector: "#check-button",
    title: "Can I still win?",
    text: "Some thrusts make a bay impossible to clear. This (C) tells you whether the bay can still be cleared and, if not, which move broke it. It never changes anything.",
  },
  {
    selector: "#hint-button",
    title: "Hints are free",
    text: "A nudge says which crate to look at, a hint draws an arrow for the first thrust, and the answer draws the whole way. They only come when you press, and the bay still counts.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order. Moves you make and bays you deliver all count toward something on the screen.",
  },
  {
    selector: "#difficulty-panel",
    title: "Easy, Normal or Hard",
    text: "Normal is the game as designed. Easy and Hard only change how much help the hint ladder gives. Nothing is locked by any choice.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Cargo Manifest (every bay on the ship, all open), Achievements and Settings. The Menu, or Escape when nothing else is open, holds the rest: this tutorial, About and What's New. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Take your time. Your bays are saved as you go.",
  },
];
