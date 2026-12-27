"""The library puzzles (planning/library-plan.md): the builder's workshop engine (workshop_core.py) with the library's own words. No DOM."""

import workshop_core


class Library(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh start at the library. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
