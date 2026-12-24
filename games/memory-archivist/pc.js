/* Memory Archivist, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar buttons,
   which the Desktop layout turns into icons, the Menu and windows. index.html uses these steps when they exist
   (window.MEMORY_ARCHIVIST_PC_TUTORIAL_STEPS). */
window.MEMORY_ARCHIVIST_PC_TUTORIAL_STEPS = [
  { title: "Tern Station", text: "HALCY, the caretaker AI, is in pieces. Each memory is cut into scraps: put them back in the order they happened. Nothing is timed and nothing is lost. Skip any time and reopen this from the Menu." },
  { selector: "#tray", title: "Loose scraps", text: "Each has a line and a few chips. Press Add to strip, drag it, or use the number keys." },
  { selector: "#strip", title: "The strip", text: "First at the top. Move a scrap with its arrows, or pick it up and press another slot. A full, correct strip plays the memory." },
  { selector: "#tracks-list", title: "Notes", text: "What changes in this memory, and in which direction." },
  { selector: "#check-button", title: "Check", text: "It says how many scraps are in the right place, never which ones." },
  { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then the next slot, then the whole order. Only when you press." },
  { selector: "#pc-menu-button", title: "Icons and the Menu", text: "The icons open the Archive, Achievements and Settings. The Menu, or Escape when nothing else is open, holds this tutorial, About and What's New." },
  { title: "You are ready", text: "Put your first scrap on the strip. It saves as you go." }
];
