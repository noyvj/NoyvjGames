/* Overclock, Desktop boot only (loaded by pc.html): the tutorial for this layout. The Classic walkthrough points at toolbar buttons, which here are icons
   in the top bar, and at a single column of panels. app-6-help.js uses these steps when they exist. */
window.OVERCLOCK_PC_TUTORIAL_STEPS = [
  { title: "Overclock", text: "Your ship fires whatever sits at the top of its Reactor Ring. No luck, nothing timed, nothing lost. This walkthrough covers the Desktop layout; reopen it from the Menu." },
  { selector: "#ring-panel", title: "The ring", text: "Slot 1 fires, then everything turns one step. So you can see every future shot. Arrows or keys 1 to 8 pick a slot." },
  { selector: "#chart-panel", title: "Pick a sector", text: "Three fights each, on the left. Every sector is open from the start." },
  { title: "Refit first", text: "Before each fight, arrange your modules. An Amp boosts the module after it. Coolant makes its neighbours cheaper to overclock." },
  { title: "Read the enemy", text: "The enemy takes the left side and shows its next moves. Line up Shield for the big hits and weapons for the quiet turns." },
  { selector: "#pc-side", title: "Actions", text: "Engage, Overclock and Fire live in this column. The line above Fire shows the result first. Press Enter to swap, O to overclock, Space to fire." },
  { title: "Watch the heat", text: "Above 10 the reactor melts down. It hurts, but it is never the end." },
  { selector: "#pc-side", title: "Your modules", text: "Between fights the shelf is here: pick a slot, then a module to put there. Two of each at most." },
  { selector: "#pc-topbar", title: "Unlocks", text: "Every new medal gives a core. Spend cores on new modules and ships with the tree button up here. The book is your collection." },
  { selector: "#goals", title: "Three goals", text: "Always in view, in any order." },
  { title: "Ready", text: "Stuck? Ask for a suggestion. It never appears unless you press it." }
];
