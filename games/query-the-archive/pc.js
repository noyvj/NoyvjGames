/* Query the Archive, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar buttons,
   which the Desktop layout turns into icons, the Menu and windows, and puts the stacks in a side column. index.html uses these steps when they exist
   (window.QUERY_ARCHIVE_PC_TUTORIAL_STEPS) and its own otherwise. */
window.QUERY_ARCHIVE_PC_TUTORIAL_STEPS = [
  {
    title: "Cinder Station records",
    text: "You are the new records clerk. Every request is a question for the Archive, and you answer by writing a query. Nothing is timed. Skip any time and reopen this from the Menu.",
  },
  {
    selector: "#slip-panel",
    title: "The request slip",
    text: "At the top of the column on the right: what someone wants to know. The bold line starting with Show says which columns to give, and the order if it matters.",
  },
  {
    selector: "#editor",
    title: "Your question",
    text: "A first one: SELECT name FROM crew. Type it, or place the words with the clause chips. Ctrl or Cmd plus Enter searches.",
  },
  {
    selector: "#search-button",
    title: "Search",
    text: "The Archive shows the table it finds below. If it is the one the slip wants, the slip is stamped and filed. A wrong try costs nothing.",
  },
  {
    selector: "#stacks-panel",
    title: "The Stacks",
    text: "Six shelves of six drawers, further down the same column, open in any order, with the free desk at the end.",
  },
  {
    selector: "#hint-button",
    title: "Hints are free",
    text: "A nudge names the table, a hint names the clause, and the answer writes a working query you can use. Only when you press.",
  },
  {
    selector: "#pc-menu-button",
    title: "Icons and the Menu",
    text: "The icons open the Archive index, the Clause Drawer, Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New.",
  },
  {
    title: "Nothing can be deleted",
    text: "The Archive only reads. Try to change something and it will politely say no. Your filed slips are saved as you go.",
  },
];
