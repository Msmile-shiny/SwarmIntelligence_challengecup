"""在独立进程里执行技能，成功后才合并数字世界状态。"""

import multiprocessing
import time

from box import contracts as C
from g3.loader import SkillLoader


def _fail(code, detail):
    return {"ok": False, "error_code": code, "detail": detail, "duration_s": 0.0}


def _worker(connection, skills_dirs, world, robot_id, name, args):
    """子进程只操作自己的世界副本，通过管道送回结果。"""
    try:
        run = SkillLoader(skills_dirs).load_run(name)
        result = run(world, robot_id, args)
        connection.send((True, result, world))
    except Exception as exc:
        connection.send((False, str(exc), None))
    finally:
        connection.close()


def call_skill(skills_dirs, world, robot_id, name, args, timeout_s=10.0, inject=None):
    if inject is not None:
        return _fail(inject, "故障注入")
    loader = SkillLoader(skills_dirs)
    if name not in loader.manifests:
        return _fail(C.E_UNKNOWN_SKILL, f"没有名为 {name!r} 的 skill")
    errors = C.args_errors(args, loader.manifests[name])
    if errors:
        return _fail(C.E_BAD_ARGS, "; ".join(errors))
    if timeout_s <= 0:
        return _fail(C.E_TIMEOUT, "技能执行超时")

    context = multiprocessing.get_context("spawn")
    receive, send = context.Pipe(duplex=False)
    process = context.Process(target=_worker, args=(send, skills_dirs, world, robot_id, name, args))
    deadline = time.monotonic() + timeout_s
    try:
        process.start()
        send.close()
        if not receive.poll(max(0.0, deadline - time.monotonic())):
            return _fail(C.E_TIMEOUT, "技能执行超时")
        try:
            completed, result, updated_world = receive.recv()
        except EOFError:
            return _fail(C.E_INJECTED, "技能进程异常退出")
        if not completed:
            return _fail(C.E_INJECTED, f"技能异常：{result}")
        if result["ok"]:
            world.__dict__.update(updated_world.__dict__)
        return result
    finally:
        if process.pid is not None:
            if process.is_alive():
                process.terminate()
            process.join()
        receive.close()
        send.close()
