"""The healer's hut and shrine puzzles (planning/healer-plan.md): the builder's workshop engine (workshop_core.py) with the hut's own words. No DOM."""

import workshop_core


class Healer(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A quiet start at the hut. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
