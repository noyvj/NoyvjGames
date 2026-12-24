import json

import game
import jobs


def call(request):
    return json.loads(game.handle(json.dumps(request)))


def fresh():
    return call({"action": "reset", "level": "normal"})


def solve_job(job_id):
    """Open a job and enter every module's right answer; returns the last view."""
    view = call({"action": "job", "id": job_id}) if not job_id.startswith("e:") else call({"action": "code", "code": job_id[2:]})
    for i, module in enumerate(jobs.modules(job_id)):
        call({"action": "module", "i": i})
        view = call({"action": "answer", "value": module["answer"]})
        assert view["ok"], view["message"]
    return view
