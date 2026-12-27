"""The mine and bunker puzzles (planning/mine-plan.md): the builder's workshop engine (workshop_core.py) with the mine's own words. No DOM."""

import workshop_core


class Shaft(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh start at the mine. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
