/* Shared Station, Desktop boot only (loaded by pc.html). The guided tutorial for the Desktop layout: the Classic walkthrough names toolbar buttons, which
   the Desktop layout turns into icons, the Menu and windows. app-3-kit.js uses these steps when they exist (window.SHARED_STATION_PC_TUTORIAL_STEPS). */
window.SHARED_STATION_PC_TUTORIAL_STEPS = [
  { title: "Lantern Ring", text: "This is your station. Finish things in the other games and its rooms light up. Nothing is timed and no light ever goes out. Skip any time and reopen this from the Menu." },
  { selector: "#station-holder", title: "Six rings", text: "Click a ring to move the camera there, then a room. The arrow keys walk from room to room." },
  { selector: "#room-card", title: "One room, one deed", text: "Each room names a game and what lights it. A lit room shows its plaque." },
  { selector: "#goals", title: "Nearest lights", text: "Three rooms you are closest to, in any order." },
  { selector: "#hint-button", title: "Suggestions are free", text: "A nudge, then the deed, then where to start. Only when you press." },
  { selector: "#pc-menu-button", title: "Icons and the Menu", text: "The icons make your card, visit stations, and open Achievements and Settings. The Menu holds this tutorial, About, the guest shelf and What's New." },
  { title: "You are ready", text: "Press Look again after playing, and see what arrived." }
];
