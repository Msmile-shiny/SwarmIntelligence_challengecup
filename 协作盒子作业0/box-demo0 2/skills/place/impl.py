"""放下手上的物体；参数由执行器校验。"""

from box import contracts as C


def run(world, robot_id, args):
    if world.robots[robot_id]["holding"] is None:
        return {
            "ok": False,
            "error_code": C.E_HANDS_EMPTY,
            "detail": "手上没有物体",
            "duration_s": 0.0,
        }
    duration = world.durations["place"]
    world.detach(robot_id)
    world.advance(robot_id, duration)
    return {"ok": True, "error_code": None, "detail": "", "duration_s": round(duration, 3)}
