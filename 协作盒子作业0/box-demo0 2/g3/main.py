"""盒子命令行入口；stub 模式在进程内下发一个演示任务。"""

import argparse
import importlib
import json
import queue
from pathlib import Path

from box import contracts as C
from box.stubs import InMemoryBus, OraclePlanner
from box.world import World, default_bid
from g3.box import Box


def _import_value(reference):
    module, name = reference.split(":", 1)
    return getattr(importlib.import_module(module), name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--robot", choices=["box_a", "box_b"], required=True)
    parser.add_argument("--planner", default="stub", help="stub 或 module:function（规划函数）")
    parser.add_argument("--transport", default="stub", help="stub 或 module:factory（接收 robot_id，返回通信端点）")
    parser.add_argument("--peers", nargs="+", help="所有盒子编号；stub 缺省只有自己")
    parser.add_argument("--task", help="stub 演示任务编号，缺省 A 做 t1、B 做 t2")
    parser.add_argument("--time-scale", type=float, default=0.0)
    parser.add_argument("--timeout", type=float, default=30.0, help="stub 演示等待上限（秒）")
    parser.add_argument("--out", type=Path, help="可选的消息记录 JSON 文件路径")
    parser.add_argument("--verify-result", action="store_true", help="R5：执行后核对子任务物体送达目标")
    args = parser.parse_args()
    if args.timeout <= 0 or args.time_scale < 0:
        parser.error("timeout 必须为正数，time-scale 不能为负数")
    planner = OraclePlanner() if args.planner == "stub" else _import_value(args.planner)
    bus, central = None, None
    inbox = queue.Queue()
    if args.transport == "stub":
        bus = InMemoryBus()
        central = bus.endpoint(C.CENTRAL_ID)
        central.on_message(inbox.put)
        transport = bus.endpoint(args.robot)
    else:
        transport = _import_value(args.transport)(args.robot)
    scene = C.load_scene()
    box = Box(args.robot, World(scene), planner, transport, default_bid,
              [C.ROOT / "skills"], args.peers or [args.robot], time_scale=args.time_scale,
              verify_result=args.verify_result)
    try:
        box.start()
        if central is None:
            print("Box started; press Ctrl+C to stop.", flush=True)
            box.stopped.wait()
            return 0
        task_id = args.task or ("t1" if args.robot == "box_a" else "t2")
        task = next((t for t in C.load_subtasks() if t["task_id"] == task_id), None)
        if task is None:
            parser.error(f"未知任务：{task_id}")
        central.send(C.make_message("TASK", C.CENTRAL_ID, "*", task_id,
                                    {"subtask": task, "scene": scene}))
        import time
        deadline = time.monotonic() + args.timeout
        while time.monotonic() < deadline:
            try:
                message = inbox.get(timeout=min(0.2, max(0.001, deadline - time.monotonic())))
            except queue.Empty:
                continue
            if message["type"] != "HEARTBEAT":
                print(json.dumps(message, ensure_ascii=True), flush=True)
            if message["type"] == "RESULT":
                return 0 if message["payload"]["ok"] else 1
        print("No RESULT before timeout (the robot may be unable to bid).", flush=True)
        return 1
    except KeyboardInterrupt:
        return 0
    finally:
        box.stop()
        transport.close()
        if bus is not None:
            bus.close()
            if args.out:
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(json.dumps(bus.sent, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
