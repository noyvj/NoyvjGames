/* Radio Decode, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar buttons, which
   the Desktop layout turns into icons, the Menu and windows, and puts the receiver in a side column. index.html uses these steps when they exist
   (window.RADIO_DECODE_PC_TUTORIAL_STEPS) and its own otherwise. */
window.RADIO_DECODE_PC_TUTORIAL_STEPS = [
  {
    title: "Cold Harbour Post",
    text: "You are the night listener. Messages drift in on a quiet band, and you decode them one at a time. Nothing is timed and nothing is lost. Skip any time and reopen this from the Menu.",
  },
  {
    selector: "#dial",
    title: "Turn the knob",
    text: "In the column on the right: drag the slider, use the buttons, or press the comma and full stop keys. Next unheard station does the turning for you.",
  },
  {
    selector: "#scope-holder",
    title: "The scope",
    text: "A rough line is static. A smooth wave is a signal you have locked on to. The words under it say the same.",
  },
  {
    selector: "#bench-panel",
    title: "The decoder bench",
    text: "Choose a decoder for what you see. For bits, hex and Morse you read each symbol: type its letter or press it in the table.",
  },
  {
    selector: "#hint-button",
    title: "Hints are free",
    text: "A nudge says which kind of decoder it looks like, a hint puts it on the bench, and the answer fills in the settings and the first word. Only when you press.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order. Every message you file counts toward them.",
  },
  {
    selector: "#difficulty-panel",
    title: "Easy, Normal or Hard",
    text: "Normal is the game as designed. Easy and Hard only change how much help the hint ladder gives. Nothing is locked by any choice.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Logbook, the Toolkit, Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New.",
  },
  {
    title: "You are ready",
    text: "Turn the knob and listen. Your Logbook is saved as you go.",
  },
];
