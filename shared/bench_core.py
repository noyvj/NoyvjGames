"""The workshop and robotics bench puzzles (planning/bench-plan.md): the builder's workshop engine (workshop_core.py) with the bench's own words. No DOM."""

import workshop_core


class Bench(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A cleared bench. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
