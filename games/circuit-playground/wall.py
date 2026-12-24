"""Circuit Playground -- the Workshop Wall (drawer slots, Discovery cards, job tags and one completion bar) and the job picker."""

import discoveries
import drawer
import jobs
import parts
import symbols


def job_sets(bench):
    return [{"id": set_id, "name": name, "done": sum(1 for j in members if j["id"] in bench.jobs),
             "jobs": [{"id": j["id"], "name": j["name"], "done": j["id"] in bench.jobs, "current": bench.job == j["id"]} for j in members]}
            for set_id, name, members in jobs.SETS]


def percent(bench):
    total = len(parts.ORDER) + len(discoveries.ALL) + len(jobs.ALL)
    return (len(bench.met) + len(bench.found) + len(bench.jobs)) * 100 // total


def view(bench):
    return {
        "percent": percent(bench),
        "drawer": [{"kind": k, "name": parts.name(k), "met": k in bench.met, "icon": symbols.icon(k), "card": drawer.CARDS[k] if k in bench.met else ""}
                   for k in parts.ORDER],
        "discoveries": [{"id": i, "name": name, "found": i in bench.found, "text": text if i in bench.found else "Not seen yet. " + clue}
                        for i, name, clue, text, _test in discoveries.ALL],
    }
