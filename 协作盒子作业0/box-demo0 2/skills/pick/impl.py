"""拿起技能：参数由执行器校验，检查通过后调用本体接口。"""

from box import contracts as C


def run(world, robot_id, args):
    obj = args["object"]
    robot = world.robots[robot_id]

    def fail(code, detail):
        return {"ok": False, "error_code": code, "detail": detail, "duration_s": 0.0}

    if obj not in world.objects:
        return fail(C.E_UNKNOWN_TARGET, f"没有物体 {obj!r}")
    if robot["holding"] is not None:
        return fail(C.E_HANDS_FULL, f"手上已经拿着 {robot['holding']}")
    if world.objects[obj]["at"] != robot["at"]:
        return fail(C.E_NOT_HERE, f"{obj} 不在 {robot['at']}")
    if world.objects[obj]["weight_kg"] > robot["payload_kg"]:
        return fail(
            C.E_TOO_HEAVY,
            f"{obj} 重 {world.objects[obj]['weight_kg']}kg，超过载重 {robot['payload_kg']}kg",
        )
    duration = world.durations["pick"]
    world.attach(robot_id, obj)
    world.advance(robot_id, duration)
    return {"ok": True, "error_code": None, "detail": "", "duration_s": round(duration, 3)}
