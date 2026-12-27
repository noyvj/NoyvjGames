"""The tavern and meeting hall puzzles (planning/tavern-plan.md): the builder's workshop engine (workshop_core.py) with the tavern's own words. No DOM."""

import workshop_core


class Tavern(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh evening at the tavern. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
