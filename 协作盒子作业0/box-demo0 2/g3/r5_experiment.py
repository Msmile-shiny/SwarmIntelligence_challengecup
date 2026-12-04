"""确定性合成变异实验；不调用大模型。"""

import argparse
import copy
import json
from pathlib import Path

from box import contracts as C
from box.world import World, simulate_plan
from g3.validator import validate_plan
from g3.verifier import verify_goal


def variants(steps, scene):
    for i, step in enumerate(steps):
        yield f"delete_{i}", steps[:i] + steps[i + 1:]
        if step["skill"] == "navigate_to":
            for location in scene["locations"]:
                if location["id"] != step["args"]["location"]:
                    changed = copy.deepcopy(steps)
                    changed[i]["args"]["location"] = location["id"]
                    yield f"destination_{i}_{location['id']}", changed
        elif step["skill"] == "wait" and step["args"]["seconds"] > 0:
            changed = copy.deepcopy(steps)
            changed[i]["args"]["seconds"] = 0
            yield f"short_wait_{i}", changed


def experiment():
    scene, skills = C.load_scene(), C.load_skills()
    records, counts = [], {}
    for split in ("tune", "report"):
        stats = {"correct": 0, "errors": 0, "detected": 0, "false_positives": 0,
                 "invalid_mutants": 0, "equivalent_mutants": 0, "baseline_detected": 0}
        for item in C.load_instructions(split):
            # 冻结第一轮实验的原始 40 条，避免扩充指令后覆盖既有报告分母。
            original_ids = {f"{prefix}{i:02d}" for prefix, count in (("s", 8), ("m", 12), ("c", 10), ("i", 10))
                            for i in range(1, count + 1)}
            if item["id"] not in original_ids:
                continue
            if not item["feasible"]:
                continue
            candidates = [("reference", item["reference_plan"])] + list(variants(item["reference_plan"], scene))
            seen = set()
            for kind, steps in candidates:
                key = json.dumps(steps, sort_keys=True)
                if key in seen:
                    continue
                seen.add(key)
                plan = {"feasible": True, "steps": steps, "reason": "R5 synthetic case"}
                errors = validate_plan(plan, skills, scene, item["robot"])
                if errors:
                    if kind == "reference":
                        raise AssertionError((item["id"], errors))
                    stats["invalid_mutants"] += 1
                    continue
                simulation = simulate_plan(scene, item["robot"], steps, skills, World(scene))
                assert simulation["ok"]
                verification = verify_goal(simulation["world"], item["robot"], item["goal"])
                # 此处以数据集目标标注定义错误，因此这是谓词核验能力的功能实验，非独立模型准确率估计。
                wrong = not verification["ok"]
                if kind != "reference" and not wrong:
                    stats["equivalent_mutants"] += 1
                    continue
                if kind == "reference":
                    stats["correct"] += 1
                    stats["false_positives"] += int(wrong)
                else:
                    stats["errors"] += 1
                    stats["detected"] += int(wrong)
                records.append({"id": item["id"], "split": split, "variant": kind,
                                "instruction": item["instruction"], "robot": item["robot"],
                                "steps": steps, "goal": item["goal"],
                                "baseline_rejected": False, "verification": verification})
        counts[split] = stats
    return {"method": "reference-plan mutation; dataset goals; digital-world simulation",
            "counts": counts, "records": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=C.ROOT / "results/g3/r5_results.json")
    args = parser.parse_args()
    result = experiment()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["counts"], indent=2))


if __name__ == "__main__":
    main()
