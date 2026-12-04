"""R5 的独立功能检查，不修改共用测试。"""

import queue

import pytest

from box import contracts as C
from box.stubs import InMemoryBus, spec_plan
from box.world import World, default_bid
from g3.box import Box
from g3.verifier import verify_delivery, verify_goal


def test_goal_verification_observes_events():
    world = World(C.load_scene())
    goal = [{"waited_min_s": 3}, {"told_user": True}]
    assert not verify_goal(world, "box_a", goal)["ok"]
    world.idle("box_a", 3)
    world.say("box_a", "done")
    assert verify_goal(world, "box_a", goal)["ok"]
    assert not verify_delivery(world, {"object": "missing", "to": "lab_a"})["ok"]


@pytest.mark.parametrize("verify,destination,ok", [(False, "meeting", True),
                                                    (True, "meeting", False),
                                                    (True, "lab_a", True)])
def test_box_final_goal(verify, destination, ok):
    scene = C.load_scene()
    task = C.load_subtasks()[0]

    def planner(instruction, robot_id, skills, snapshot):
        steps = spec_plan({"object": "red_box", "to": destination}, snapshot)
        return {"feasible": True, "steps": steps, "reason": "R5 controlled plan"}

    bus = InMemoryBus()
    central = bus.endpoint("central")
    results = queue.Queue()
    central.on_message(lambda m: results.put(m) if m["type"] == "RESULT" else None)
    box = Box("box_a", World(scene), planner, bus.endpoint("box_a"), default_bid,
              [C.ROOT / "skills"], ["box_a"], verify_result=verify)
    try:
        box.start()
        central.send(C.make_message("TASK", "central", "*", task["task_id"],
                                    {"subtask": task, "scene": scene}))
        result = results.get(timeout=15)["payload"]
        assert result["ok"] is ok
        assert result["error_code"] == (None if ok else "E_GOAL_MISMATCH")
        assert result["state"]["objects"]["red_box"] == destination
    finally:
        box.stop()
        bus.close()
