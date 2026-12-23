// I-2 Scenario Builder: draws the sliders into #scenario-panel from what Python offers, and hands the choices back.
(function () {
  "use strict";
  var button = document.getElementById("scenario-toggle-button");
  var panel = document.getElementById("scenario-panel");
  if (!button || !panel) return;

  function py(name) {
    return window.pyodide && window.pyodide.globals.get(name);
  }

  function make(tag, props, parent) {
    var el = document.createElement(tag);
    Object.keys(props || {}).forEach(function (k) { el[k] = props[k]; });
    if (parent) parent.appendChild(el);
    return el;
  }

  function build() {
    panel.textContent = "";
    make("h2", { textContent: "Scenario Builder" }, panel);
    make("p", { className: "panel-note", textContent: "Set a start, then share its code. Custom runs keep no bests and earn no achievements." }, panel);
    var sliders = JSON.parse(py("scenario_options")()).map(function (field) {
      var row = make("label", { className: "scenario-row", textContent: field.label + ": " }, panel);
      var input = make("input", { type: "range", id: "scenario-" + field.key, min: 0, max: field.choices.length - 1, step: 1 }, row);
      input.value = field.start;
      var out = make("output", { textContent: field.choices[field.start] }, row);
      input.setAttribute("aria-valuetext", field.choices[field.start]);
      input.addEventListener("input", function () {
        out.textContent = field.choices[Number(input.value)];
        input.setAttribute("aria-valuetext", out.textContent);
      });
      return input;
    });
    var start = make("button", { type: "button", id: "scenario-build-button", textContent: "Start this scenario" }, panel);
    var row = make("div", { className: "scenario-row" }, panel);
    var code = make("input", { type: "text", id: "scenario-code-input", placeholder: "SC-222222-K", autocomplete: "off" }, row);
    code.setAttribute("aria-label", "Scenario code");
    code.value = py("current_scenario_code")();
    var load = make("button", { type: "button", id: "scenario-load-button", textContent: "Load code" }, row);
    var result = make("p", { id: "scenario-result", className: "comparison-message" }, panel);
    result.setAttribute("role", "status");

    function done(message) {
      result.textContent = message;
      code.value = py("current_scenario_code")();
    }
    start.addEventListener("click", function () {
      done(py("on_scenario_build")(JSON.stringify(sliders.map(function (s) { return Number(s.value); }))));
    });
    load.addEventListener("click", function () { done(py("on_scenario_load")(code.value)); });
  }

  button.addEventListener("click", function () {
    if (!py("scenario_options")) return;
    if (panel.hidden) build();
    panel.hidden = !panel.hidden;
  });
})();
