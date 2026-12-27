"""The farm and greenhouse puzzles (planning/farm-plan.md): the builder's workshop engine (workshop_core.py) with the farm's own words. No DOM."""

import workshop_core


class Plot(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh season on the farm. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
