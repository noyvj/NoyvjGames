// E-10: up to three named local profiles. The shared save widget draws the menu and keeps each profile's save code
// (it reads window.NoyvjSaveProfiles when it loads, so this file comes before it); aftermath_profiles.py moves the
// skill tree, history, pins and achievements with the profile. Signed-in players use their account's save slots.
window.NoyvjSaveProfiles = {
  noun: "profile",
  defaultName: "My settlement",
  gameKeys: [],
  startNew() {
    window.pyodide.globals.get("profile_start_new")();
  },
  afterSwitch() {
    window.pyodide.globals.get("profile_sync")();
  },
};
// Another tab switching profiles changes the data under this one, so this one reloads rather than writing over it.
window.addEventListener("storage", (event) => {
  if (event.key === "aftermath_profile_owner_v1") location.reload();
});
