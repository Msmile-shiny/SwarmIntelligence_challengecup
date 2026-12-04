"""在场景副本中检查计划，不改变实际执行状态。"""

from box import contracts as C
from box.world import World, execute_step


def validate_plan(plan, skills, scene, robot_id):
    errors = C.schema_errors(plan, "plan")
    if errors:
        return errors

    if not plan["feasible"]:
        return []

    world = World(scene)
    if robot_id not in world.robots:
        return [f"机器人不存在：{robot_id}"]
    index = {skill["name"]: skill for skill in skills}
    for number, step in enumerate(plan["steps"], start=1):
        name = step["skill"]
        if name not in index:
            return [f"第 {number} 步：未知技能 {name!r}"]
        errors = C.args_errors(step["args"], index[name])
        if errors:
            return [f"第 {number} 步：{error}" for error in errors]
        result = execute_step(world, robot_id, step, skills)
        if not result["ok"]:
            return [f"第 {number} 步：{result['error_code']}，{result['detail']}"]
    return []
