/* Teach the Machine, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough points at
   the Lessons, Notebook, Achievements and Settings buttons, which the Desktop layout turns into icons, the Menu and windows, and puts the
   suggestion box, the goals, Pip's tree and the test result in a column on the right. index.html uses these steps when they exist
   (window.TEACH_THE_MACHINE_PC_TUTORIAL_STEPS) and its own otherwise. */
window.TEACH_THE_MACHINE_PC_TUTORIAL_STEPS = [
  {
    title: "Welcome to the workshop",
    text: "Pip is a small sorting machine. You choose what Pip may look at, press Train, and see how it does on cases it has never seen. Nothing is timed, nothing can fail and nothing is lost. This walkthrough covers the Desktop layout. Skip it any time and reopen it from the Menu.",
  },
  {
    selector: "#feature-list",
    title: "What may Pip look at?",
    text: "Each switch lets Pip see one thing about a case. ON means Pip may use it, OFF means it is blind to it. Fewer, better-chosen features often teach Pip more than all of them. Keys 1 to 8 flip the switches.",
  },
  {
    selector: "#train-button",
    title: "Train and Test",
    text: "Train makes Pip study its training cases and grow a tree of questions from only the features that are on. Test then asks about cases it has never seen. The tree and the answers appear in the column on the right.",
  },
  {
    selector: "#pc-side",
    title: "The column on the right",
    text: "It holds your three goals, the suggestion button, Pip's tree and the unseen cases. Each wrong answer has a Why button that shows the exact questions the case went through and which of five kinds of mistake it was.",
  },
  {
    selector: "#hint-box",
    title: "Stuck? Ask",
    text: "The suggestion button never opens by itself. A nudge says what Pip might be fooled by, a hint marks one switch to turn (or one training case to look at), and the last rung, after a question, names the best switches and can set them for you. Suggestions are free.",
  },
  {
    selector: "#goals",
    title: "Your goals",
    text: "Three goals stay in view, in any order: clearing lessons, explaining wrong answers, filling the Failure Notebook and training Pip.",
  },
  {
    selector: "#lamp-words",
    title: "Pip's lamp",
    text: "The lamp on Pip's head and the sentence under it say how the lesson stands: waiting, trained, puzzled or pleased. The sentence always says it in words as well.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the lessons (five shelves of eight, any five cleared on a shelf open the next), the Failure Notebook, the 14 Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New. Each opens as a window, and Escape closes the top one.",
  },
  {
    title: "You are ready",
    text: "Take your time. Your progress is saved as you go, and the same save works on the Classic layout. Press ? at any time for the keyboard help.",
  },
];
