// R4-PS-1: relief requests.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "relief", title: "Relief", group: "Stories", about: "Outposts asking for one-off shipments",
    render(body, data, act) {
      body.append(ft.para("Answered " + data.done.length + " of " + data.total + ". Requests wait as long as you like."));
      data.waiting.forEach((r) => body.append(ft.card([
        ft.para(r.outpost + " needs " + r.amount + " " + r.resource + " from " + r.world + "."),
        ft.para("Lasting thanks: " + r.perk + ".", "ft-note"),
        ft.button("Send", () => act("send", r.id), { key: "send-" + r.id, disabled: !r.can, title: "Send " + r.amount + " " + r.resource }),
      ])));
      if (!data.waiting.length) body.append(ft.para("No requests right now. New worlds bring new neighbours.", "ft-note"));
      data.done.forEach((r) => body.append(ft.card([ft.para(r.outpost + " ✓"), ft.para(r.thanks + " (" + r.perk + ")", "ft-note")], "ft-done")));
    },
  });
})();

// R4-PS-4: the robots' logs.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "robots", title: "Robots", group: "Stories", about: "The maintenance robot on each world keeps a log",
    render(body, data) {
      body.append(ft.para("Log entries found: " + data.found + " of " + data.total + "."));
      data.robots.forEach((r) => body.append(ft.card([
        ft.heading(r.name + " · " + r.world),
        ft.el("ol", { class: "ft-log" }, r.log.map((line) => ft.el("li", { text: line }))),
      ])));
    },
  });
})();

// R4-PS-16: the Governor's dry remarks, under its controls.
(function () {
  "use strict";
  const ft = window.SolFt;
  const ui = window.SolUI;

  ui.ready.then(() => {
    const line = ft.el("p", { class: "ft-note", id: "ft-quip" });
    document.getElementById("governor").appendChild(line);
    ui.addSetting("sol-quips", "Governor remarks", true, (on) => { line.hidden = !on; });
    line.hidden = !ui.get("sol-quips", true);
    ft.every(() => {
      const text = ft.read("voices").governor;
      if (text && line.textContent !== "“" + text + "”") line.textContent = "“" + text + "”";
    });
  });
})();

// R4-PS-24: the book of colony tales, newest first.
(function () {
  "use strict";
  const ft = window.SolFt;

  ft.register({
    id: "tales", title: "Tales", group: "Stories", about: "Short stories written from what you did",
    render(body, data) {
      body.append(ft.para("Tales written: " + data.tales.length + " of " + data.total + "."));
      if (!data.tales.length) body.append(ft.para("Build something. Somebody will write it down.", "ft-note"));
      data.tales.forEach((t) => body.append(ft.card([ft.heading(t.title), ft.para(t.text)])));
    },
  });
})();

// R4-PS-30: the pen-pal planet.
(function () {
  "use strict";
  const ft = window.SolFt;
  const typed = { name: "", code: "", world: "0" };

  function field(id, label, key, extra) {
    const input = ft.el("input", Object.assign({ type: "text", id: id, "data-key": id, autocomplete: "off", value: typed[key] }, extra));
    input.addEventListener("input", () => { typed[key] = input.value; });
    return [ft.el("label", { for: id, text: label }), input];
  }

  ft.register({
    id: "penpal", title: "Penpal", group: "Stories", about: "A friend's world sends a small gift each visit",
    render(body, data, act) {
      const send = (action, value) => { document.activeElement.blur(); act(action, value); };
      if (data.pal) {
        body.append(ft.card([ft.heading(data.pal.name + " · " + data.pal.world),
          ft.para(data.waiting ? "A parcel is waiting." : "The next parcel comes on your next visit."),
          ft.button("Open", () => send("gift"), { key: "gift", disabled: !data.waiting, title: "Open the parcel" }),
          ft.button("Forget", () => send("forget"), { key: "forget" })]));
      }
      body.append(...field("ft-pal-code", "A friend's code", "code", { maxlength: "40" }),
        ft.button("Add", () => send("add", typed.code), { key: "add" }));
      if (!data.finished) {
        body.append(ft.para("Your own postcard can be written once your system is finished.", "ft-note"));
        return;
      }
      const select = ft.el("select", { id: "ft-pal-world", "data-key": "ft-pal-world" }, data.worlds.map((w, i) => ft.el("option", { value: String(i), text: w })));
      select.value = typed.world;
      select.addEventListener("change", () => { typed.world = select.value; });
      body.append(ft.heading("Your postcard"), ...field("ft-pal-name", "Your name (12 letters)", "name", { maxlength: "12" }),
        ft.el("label", { for: "ft-pal-world", text: "Your world" }), select,
        ft.button("Write", () => send("write", typed.world + ":" + typed.name), { key: "write" }));
      if (data.code) body.append(ft.para(data.code, "ft-code"));
    },
  });
})();
