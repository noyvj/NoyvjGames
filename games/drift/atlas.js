// GI-4: Play on a Region Atlas card (shared level select) starts that region: Python on_atlas_start in drift_handlers.py.
window.NoyvjLevelStart = function (levelId) {
  var start = window.pyodide && window.pyodide.globals.get("on_atlas_start");
  if (start) { start(String(levelId)); }
  if (window.NoyvjLevels && window.NoyvjLevels.close) { window.NoyvjLevels.close(); }
};
