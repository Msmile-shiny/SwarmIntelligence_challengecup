# 第三组复现部分验证记录

## 最新扩充后的回归验证

新增 sm_h01–sm_h10 并加入 R5 后，运行 `python -m pytest tests/test_g3_skills.py tests/test_g3_box.py g3/test_r5.py -q -p no:cacheprovider`，179/179 通过，本次耗时 137.57 秒。`python -m box.check_data` 检查全部 50 条指令通过。下文 130/130 为扩充前的历史验证，不应与本次样本规模混用。

结论：技能与盒子测试合计 130/130 通过；两个独立单盒子替身演示成功。尚未验证两机完整协作，尚未进行 R5 研究。

数据位置：本目录的 `stub_box_a.json`、`stub_box_b.json` 为消息记录。复现命令见下文及 `g3/README.md`。

## 环境

- 验证日期：2026-12-04（Asia/Shanghai）。
- 系统：Windows，平台标识 Windows-10-10.0.26200-SP0。
- Python：Conda box 环境，3.10.22。
- 依赖：pytest 9.2.0、jsonschema 4.26.0。
- 规划器：OraclePlanner 替身；无模型推理、无量化配置。
- 通信：InMemoryBus 进程内替身；无真实网络。
- 本次仅报告功能正确性；CPU、显卡和内存配置未采集，不以运行时长作为性能对比。

## 检查结果

```bat
python -m box.check_data
python -m pytest tests/test_g3_skills.py tests/test_g3_box.py -q -p no:cacheprovider
```

数据检查：40 条现有指令全部通过。第三组测试：130/130 通过，本次耗时 100.33 秒；实际耗时会随机器负载和子进程启动开销变化。

```bat
python -m g3.main --robot box_a --planner stub --transport stub --out results/g3/stub_box_a.json
python -m g3.main --robot box_b --planner stub --transport stub --out results/g3/stub_box_b.json
```

| 独立演示 | 任务 | 结果 | 模拟耗时 | 最终物体位置 |
| --- | --- | --- | --- | --- |
| box_a | t1 | 成功 | 36.25 秒 | red_box → lab_a |
| box_b | t2 | 成功 | 19 秒 | cup → central |

两份消息日志全部通过 message Schema 校验。消息编号和时间戳每次运行不同。完整的六任务分配、两机断网、掉线恢复、模型推理表现与 R5 不属于本次验证结果。
