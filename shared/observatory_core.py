"""The observatory puzzles (planning/observatory-plan.md): the builder's workshop engine (workshop_core.py) with the observatory's own words. No DOM."""

import workshop_core


class Observatory(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh night at the observatory. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
