"""复现 Shuxiao Ma 新增难指令的朴素基线成绩。"""

import json

from box import contracts as C
from box.baselines import keyword_plan
from box.eval_plan import score_item


def main():
    scene, skills = C.load_scene(), C.load_skills()
    records = []
    for item in C.load_instructions():
        if not item["id"].startswith("sm_h"):
            continue
        plan = keyword_plan(item["instruction"], item["robot"], skills, scene)
        score = score_item(item, plan, scene, skills)
        records.append({"id": item["id"], "split": item["split"], "instruction": item["instruction"],
                        "baseline_success": score["success"], "baseline_plan": plan, "score": score,
                        "best_model_success": None, "human_review": "pending"})
    result = {"author": "Shuxiao Ma", "baseline": "box.baselines:keyword_plan",
              "best_model_status": "pending group 1 alignment", "records": records}
    path = C.ROOT / "results/g3/hard_instructions_results.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Baseline: {sum(r['baseline_success'] for r in records)}/{len(records)}")


if __name__ == "__main__":
    main()
