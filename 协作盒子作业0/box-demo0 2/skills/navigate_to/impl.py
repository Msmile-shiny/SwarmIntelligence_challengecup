"""移动技能：参数由执行器校验，本文件负责目标检查和实际移动。"""

from box import contracts as C


def run(world, robot_id, args):
    to = args["location"]
    if to not in world.loc_xy:
        return {
            "ok": False,
            "error_code": C.E_UNKNOWN_TARGET,
            "detail": f"没有地点 {to!r}",
            "duration_s": 0.0,
        }
    duration = world.travel_time(robot_id, to)
    world.move(robot_id, to)
    world.advance(robot_id, duration)
    return {
        "ok": True,
        "error_code": None,
        "detail": "",
        "duration_s": round(duration, 3),
    }
