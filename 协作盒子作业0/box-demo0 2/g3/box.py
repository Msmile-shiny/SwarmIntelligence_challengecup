"""盒子运行程序：消息协商与顺序执行分别由两个线程负责。"""

import queue
import threading
import time

from box import contracts as C
from box.world import initial_robot_state, pick_winner, report_state, sync_world
from g3.executor import call_skill
from g3.loader import SkillLoader
from g3.validator import validate_plan
from g3.verifier import verify_delivery


class Box:
    def __init__(self, robot_id, world, planner, transport, bidder, skills_dirs,
                 peers, heartbeat_s=0.5, bid_timeout_s=1.0, time_scale=0.0,
                 verify_result=False):
        self.robot_id, self.world = robot_id, world
        self.planner, self.transport, self.bidder = planner, transport, bidder
        self.skills_dirs = skills_dirs
        self.skills = SkillLoader(skills_dirs).list_skills()
        self.peers = set(peers)
        self.heartbeat_s, self.bid_timeout_s, self.time_scale = heartbeat_s, bid_timeout_s, time_scale
        self.messages, self.jobs = queue.Queue(), queue.Queue()
        self.stopped = threading.Event()
        self.auctions, self.early_bids, self.pending = {}, {}, {}
        self.robot_state = initial_robot_state(world.state(), robot_id)
        self.threads = []
        self.verify_result = verify_result

    def _send(self, kind, task_id, payload, to="*"):
        self.transport.send(C.make_message(kind, self.robot_id, to, task_id, payload))

    def start(self):
        if self.threads:
            return
        self.transport.on_message(self.messages.put)
        for target in (self._message_loop, self._execute_loop):
            thread = threading.Thread(target=target, daemon=True)
            self.threads.append(thread)
            thread.start()

    def stop(self):
        self.stopped.set()
        for thread in self.threads:
            thread.join(timeout=12)

    def _message_loop(self):
        next_heartbeat = 0.0
        while not self.stopped.is_set():
            now = time.monotonic()
            if now >= next_heartbeat:
                self._send("HEARTBEAT", None, {"state": report_state(self.world, self.robot_id, [])})
                next_heartbeat = now + self.heartbeat_s
            try:
                message = self.messages.get(timeout=0.02)
            except queue.Empty:
                message = None
            if message is not None:
                tid, payload = message["task_id"], message["payload"]
                if message["type"] == "TASK":
                    bid = self.bidder(payload["subtask"]["spec"], dict(self.robot_state), payload["scene"])
                    bids = self.early_bids.pop(tid, {})
                    bids[self.robot_id] = bid
                    self.auctions[tid] = {"payload": payload, "bids": bids,
                                          "deadline": time.monotonic() + self.bid_timeout_s}
                    self._send("BID", tid, {"cost_s": bid})
                elif message["type"] == "BID" and message["from"] in self.peers:
                    auction = self.auctions.get(tid)
                    bids = auction["bids"] if auction else self.early_bids.setdefault(tid, {})
                    bids[message["from"]] = payload["cost_s"]
            for tid, auction in list(self.auctions.items()):
                if self.peers <= auction["bids"].keys() or time.monotonic() >= auction["deadline"]:
                    del self.auctions[tid]
                    if pick_winner(auction["bids"]) == self.robot_id:
                        payload = auction["payload"]
                        self.robot_state = {"robot_id": self.robot_id,
                                            "at": payload["subtask"]["spec"]["to"],
                                            "busy_until_s": auction["bids"][self.robot_id]}
                        self._send("CLAIM", tid, {"cost_s": auction["bids"][self.robot_id]})
                        self.jobs.put((tid, payload))

    def _execute_loop(self):
        while not self.stopped.is_set():
            try:
                tid, payload = self.jobs.get(timeout=0.05)
            except queue.Empty:
                continue
            self._execute(tid, payload)

    def _execute(self, tid, payload):
        sync_world(self.world, payload["scene"], self.robot_id, self.pending)
        touched = set()
        duration = 0.0
        code, detail = None, ""
        try:
            plan = self.planner(payload["subtask"]["text"], self.robot_id, self.skills, self.world.state())
        except Exception as exc:
            code, detail = C.E_PLANNER, str(exc)
        else:
            errors = validate_plan(plan, self.skills, self.world.state(), self.robot_id)
            if errors:
                code, detail = C.E_INVALID_PLAN, "; ".join(errors)
            elif not plan["feasible"]:
                code, detail = C.E_INFEASIBLE, plan["reason"]
            else:
                for step in plan["steps"]:
                    if self.stopped.is_set():
                        return
                    held = self.world.robots[self.robot_id]["holding"]
                    result = call_skill(self.skills_dirs, self.world, self.robot_id, step["skill"], step["args"])
                    duration += result["duration_s"]
                    if not result["ok"]:
                        code, detail = result["error_code"], result["detail"]
                        break
                    if step["skill"] == "pick":
                        touched.add(step["args"]["object"])
                    elif step["skill"] == "place" and held is not None:
                        touched.add(held)
                    if self.stopped.wait(result["duration_s"] * self.time_scale):
                        return
        if code is None and self.verify_result:
            verification = verify_delivery(self.world, payload["subtask"]["spec"])
            if not verification["ok"]:
                code, detail = "E_GOAL_MISMATCH", "; ".join(verification["missing"])
        for obj in touched:
            self.pending[obj] = tid
        self._send("RESULT", tid, {"ok": code is None, "error_code": code, "detail": detail,
                                   "duration_s": round(duration, 3),
                                   "state": report_state(self.world, self.robot_id, list(touched))}, C.CENTRAL_ID)
