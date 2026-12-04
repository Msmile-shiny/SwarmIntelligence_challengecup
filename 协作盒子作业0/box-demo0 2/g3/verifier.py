"""R5：用任务方提供的独立目标核对执行结果。"""

from box.world import goal_satisfied


def verify_goal(world, robot_id, goal):
    """返回核验结果；goal 必须来自任务标注，而非待核验计划本身。"""
    ok, missing = goal_satisfied(world, robot_id, goal)
    return {"ok": ok, "missing": missing}


def verify_delivery(world, spec):
    """用于中央子任务的结构化物体送达要求。"""
    obj, destination = spec["object"], spec["to"]
    actual = world.objects.get(obj, {}).get("at")
    ok = obj in world.objects and actual == destination
    return {"ok": ok, "missing": [] if ok else [f"object_at={[obj, destination]}"],
            "actual": actual}
