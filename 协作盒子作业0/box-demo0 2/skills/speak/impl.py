"""向用户发送一句话；参数由执行器校验。"""


def run(world, robot_id, args):
    duration = world.durations["speak"]
    world.say(robot_id, args["text"])
    world.advance(robot_id, duration)
    return {"ok": True, "error_code": None, "detail": "", "duration_s": round(duration, 3)}
