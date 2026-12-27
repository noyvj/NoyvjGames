"""The sawmill puzzles (planning/sawmill-plan.md): the builder's workshop engine (workshop_core.py) with the sawmill's own words. No DOM."""

import workshop_core


class Mill(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh start at the sawmill. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
