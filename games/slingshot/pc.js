/* Slingshot, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough points at the
   Missions, Moon Atlas and Settings buttons, which the Desktop layout turns into icons, the Menu and windows. index.html uses these steps when
   they exist (window.SLINGSHOT_PC_TUTORIAL_STEPS) and its own otherwise. */
window.SLINGSHOT_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to Kestrel Desk",
    text: "You plan the burns; a probe called Wren flies them exactly as planned. Each mission names a goal and a fuel budget. Nothing is timed, nothing can go wrong, and you can skip this walkthrough at any time. It covers the Desktop layout; reopen it from the Menu.",
  },
  {
    selector: "#chart",
    title: "The chart",
    text: "The whole flight is drawn as soon as the plan changes: the glowing line is the path, a numbered diamond is a burn, a dashed ring marks the goal. Drag the time slider underneath, or use Left and Right, to see where everything is at any moment.",
  },
  {
    selector: "#plan-panel",
    title: "Burns",
    text: "In the right-hand column a burn is three numbers: when, which way and how hard. The way is measured from Wren's own travel: 0 is straight ahead, 180 is backwards. Add a burn, or press B on the chart.",
  },
  {
    selector: "#fly-button",
    title: "Fly this plan",
    text: "Fly makes the flight count. A miss is only a report in words: the plan stays, the fuel is not lost, and you change it and fly again.",
  },
  {
    selector: "#hint-box",
    title: "Stuck? Ask",
    text: "The suggestion button never opens by itself. A nudge says whose pull matters and about when, a hint shows the first burn as a ghost on the chart, and the last rung shows the whole plan. Every mission can be finished without guessing.",
  },
  {
    selector: "#difficulty-slot",
    title: "Difficulty",
    text: "Easy, Normal and Hard change only how the suggestions open. The missions, the budgets and your records are the same on all three.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order. Every flight and every mission you finish counts toward something on the screen.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Missions (36, all open from the start), the Moon Atlas with a card for every place you reach, Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New. Each opens as a window over the game, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Take your time. Your progress is saved as you go, and the same save works on the Classic layout.",
  },
];
