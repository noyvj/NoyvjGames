// R4-PS-7: the number shelf.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "shelf", title: "Numbers", group: "Collections", about: "A plaque for each huge size you reach",
    render(body, data) {
      body.append(ft.para(data.earned.length + " of " + data.total + " plaques. Gathered in all: " + Math.floor(data.gathered).toLocaleString("en-GB") + "."));
      if (data.next) body.append(ft.para("Next plaque: " + data.next.name + " (1 followed by " + data.next.power + " zeros)."),
        ft.meter(data.gathered, Math.pow(10, data.next.power), "Toward " + data.next.name));
      data.earned.forEach((p) => body.append(ft.card([ft.heading(p.name + " · 10^" + p.power), ft.para(p.note, "ft-note")], "ft-done ft-plaque")));
    },
  });
})();
