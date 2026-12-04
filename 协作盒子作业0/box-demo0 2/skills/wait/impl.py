"""记录原地等待，并增加模拟时间；参数由执行器校验。"""


def run(world, robot_id, args):
    duration = float(args["seconds"])
    world.idle(robot_id, duration)
    world.advance(robot_id, duration)
    return {"ok": True, "error_code": None, "detail": "", "duration_s": round(duration, 3)}
