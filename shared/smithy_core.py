"""The smithy and metalwork puzzles (planning/smithy-plan.md): the builder's workshop engine (workshop_core.py) with the forge's own words. No DOM."""

import workshop_core


class Smithy(workshop_core.Workshop):
    def dispatch(self, request):
        if request.get("action") == "reset":
            self.reset()
            return self.view("A fresh fire in the smithy. Every %s is waiting again." % self.rules.THING)
        return super().dispatch(request)
