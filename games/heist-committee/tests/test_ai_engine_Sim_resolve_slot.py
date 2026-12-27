
import bots
import engine


def test_resolve_slot_sets_outcome_and_event(C):
    """Normal case: resolve_slot sets slot outcome/done and adds a matching action event."""
    sim = engine.Sim(C, "pigeon_museum", ["dot", "pip", "bea", "tomasz", "hank"], bots.greedy_plan(C, "pigeon_museum", ["dot", "pip", "bea", "tomasz", "hank"]), seed=10)
    sim.run()

    task_slot = next((s for lane_slots in sim.slots for s in lane_slots if s and s["action"]["kind"] == "task"), None)
    assert task_slot is not None

    action_events = [e for e in sim.events if e["type"] == "action" and e.get("lane") == task_slot["lane"]]
    assert len(action_events) > 0
    last_ev = action_events[-1]

    assert task_slot["outcome"] == last_ev["outcome"]
    assert task_slot["done"] is True
    assert task_slot["margin"] is not None


def test_resolve_slot_handles_partial_outcome(C):
    """Normal case: resolve_slot correctly records a partial outcome and adds the event."""
    crew = ["dot", "pip", "bea", "tomasz", "hank"]
    # a plan made by dice: the sensible planner leaves so much margin that nothing ever comes out partial
    sim = engine.Sim(C, "pigeon_museum", crew, bots.random_plan(C, "pigeon_museum", crew, 0), seed=0)
    sim.run()

    partial_slot = None
    for lane_slots in sim.slots:
        for s in lane_slots:
            if s and s["action"]["kind"] == "task" and s["outcome"] == "partial":
                partial_slot = s
                break
        if partial_slot:
            break

    assert partial_slot is not None
    action_events = [e for e in sim.events if e["type"] == "action" and e.get("lane") == partial_slot["lane"]
                     and e.get("start") == partial_slot["start"]]
    assert action_events and action_events[-1]["outcome"] == "partial"
    assert partial_slot["done"] is True


def test_resolve_slot_sidelined_edge_case(C):
    """Edge case: a sidelined slot skips resolution, sets outcome to 'sidelined', and adds a fail event."""
    sim = engine.Sim(C, "pigeon_museum", ["dot", "pip", "bea", "tomasz", "hank"], bots.greedy_plan(C, "pigeon_museum", ["dot", "pip", "bea", "tomasz", "hank"]), seed=1)

    task_slot = None
    for lane_slots in sim.slots:
        for s in lane_slots:
            if s and s["action"]["kind"] == "task":
                task_slot = s
                break
        if task_slot:
            break

    assert task_slot is not None, "No task slot found"

    # Mark as sidelined
    task_slot["lost"] = True
    sim.b = task_slot["start"]
    sim.preview = False

    sim.resolve_slot(task_slot, sim.b)

    assert task_slot["outcome"] == "sidelined"
    assert task_slot["done"] is True
    assert len(sim.events) > 0
    last_ev = sim.events[-1]
    assert last_ev["type"] == "action"
    assert last_ev["outcome"] == "fail"
    assert last_ev["why"] == "Sidelined during this job."
