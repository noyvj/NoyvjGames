"""The apothecary and kitchen puzzles (planning/apothecary-plan.md): the builder's workshop engine (workshop_core.py) with the kitchen's own words. No DOM."""

import workshop_core


class Apothecary(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh start in the kitchen. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
