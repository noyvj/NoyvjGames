/* AI Mistakes, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough points at buttons
   the Desktop layout turns into icons, the Menu and windows, and the verdict, result and suggestions sit in a column on the right.
   index.html uses these steps when they exist (window.AI_MISTAKES_PC_TUTORIAL_STEPS) and its own otherwise. */
window.AI_MISTAKES_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to the lab",
    text: "Pip is a very small machine in a desk lamp. It has learned from a tiny pile of examples you can read, and now it guesses. Your job is to check the guess. Nothing is timed, nothing can fail and nothing is lost. This walkthrough covers the Desktop layout. Skip it any time and reopen it from the Menu.",
  },
  {
    selector: "#pip-label",
    title: "Pip's guess",
    text: "This is Pip's answer to the new one, with how sure it says it is. The three lights on the lamp show the same thing, and so do the words.",
  },
  {
    selector: "#train-list",
    title: "What Pip learned from",
    text: "These are all the examples Pip has ever seen. Remove or relabel one to see Pip answer again: that is the Fix step, it is free and it never changes your mark.",
  },
  {
    selector: "#verdict-box",
    title: "Fine or Mistake?",
    text: "The verdict sits in the column on the right. Mistake means the answer is wrong, or Pip got there for a bad reason. Then you pick the kind.",
  },
  {
    selector: "#pc-side",
    title: "The column on the right",
    text: "It holds your three goals, the verdict, the result, what your change did and the suggestion button.",
  },
  {
    selector: "#hints",
    title: "Stuck? Ask",
    text: "The suggestion button never opens by itself. A nudge, then a hint that marks examples, then, after a question, the answer.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Lab Wall, the Field Guide, the 14 Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New. Each opens as a window, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Take your time. Your progress is saved as you go, and the same save works on the Classic layout. Press ? at any time for the keyboard help.",
  },
];

/* The icons take their names from each button's whole text, so drop the short phone labels here ("Lab Wall", not "Lab WallWall"). */
document.addEventListener("DOMContentLoaded", function () {
  document.querySelectorAll(".btn-short").forEach(function (node) { node.remove(); });
});
