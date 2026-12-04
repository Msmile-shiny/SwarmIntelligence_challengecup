# 第三组：技能库与盒子主程序

结论：五个技能包、加载器、执行器、计划校验器及盒子主程序已实现，单盒子替身演示已跑通。此阶段不代表 R5 或两机断网联调完成。

数据位置：`results/g3/` 保存 A、B 两个独立替身演示的消息记录和验证说明。复现方式：在项目根目录按下方命令运行。

## 环境与运行

需要 Python 3.10 或更新版本。当前使用 Conda 环境 `box`，Python 3.10.22。环境已经安装依赖时可直接运行。

```bat
conda activate box
python -m pip install "jsonschema>=4.18" "pytest>=8"
python -m box.check_data
python -m pytest tests/test_g3_skills.py tests/test_g3_box.py -q
python -m g3.main --robot box_a --planner stub --transport stub --out results/g3/stub_box_a.json
python -m g3.main --robot box_b --planner stub --transport stub --out results/g3/stub_box_b.json
```

任务书的 uv 方式同样适用：`uv sync --locked`，再将上述 `python` 换成 `uv run python`。pip 安装满足版本范围，uv 则使用仓库锁文件统一依赖版本。

A 缺省执行 t1（红箱子到 A 实验室）；B 缺省执行 t2（水杯到中央台）。二者是独立演示，不是两个盒子的完整协作。`--task t3` 可指定演示任务，`--time-scale 0.1` 设置实际等待为模拟耗时的十分之一，`--timeout 30` 设置演示等待上限。无人认领时最终会超时退出。

## 模块与流程

| 文件 | 用途 |
| --- | --- |
| `skills/*/skill.json`、`impl.py` | 五个技能的说明和动作实现 |
| `g3/loader.py` | 扫描包、校验说明书、按需加载 run 函数 |
| `g3/executor.py` | 校验参数、故障注入、子进程执行和超时终止 |
| `g3/validator.py` | 在世界副本中按标准语义预演计划 |
| `g3/box.py` | 消息协商、心跳、任务队列、规划执行与回报 |
| `g3/main.py` | 命令行入口及单盒子替身演示 |
| `tests/adapters.py` | 四个 g3 接口与实现的接线 |

流程：TASK → BID → 收齐或超时后选中标者 → CLAIM → 入队 → 同步场景 → 规划 → 校验 → 执行 → RESULT。消息线程和执行线程分别工作。使用 `sync_world` 和 pending 记录防止旧快照覆盖本地未被中央确认的变化。

执行器中的技能在子进程操作世界副本，成功后主进程合并状态；超时终止子进程，不合并副本。Windows 启动子进程有额外开销，模拟耗时不包含这部分实际运行时间。独立脚本调用执行器时应把入口放在 `if __name__ == "__main__":` 保护中。

## 接入其他组

`--planner g1.planner:plan` 加载符合 Planner 接口的函数。`--transport 某模块:工厂函数` 调用工厂函数并传入 robot_id，工厂需返回符合 Transport 接口、已连接的端点；连接参数可由该工厂处理。使用真实通信时通过 `--peers box_a box_b` 指定参与者，入口等待中央下发任务。具体适配需与第一、二组联调确认。

## 当前边界与后续任务

- R5 已完成第一轮合成变异实验和盒子集成，见 `results/g3/r5_report.md`。使用 `--verify-result` 开启送达核验；真实模型错误采集、人工外部验证与自动重规划尚未开展。
- 新插件可由加载器和执行器发现、执行；计划预演目前使用共用 execute_step，只支持其定义的五个技能，新动作的预演语义需要后续约定。
- 当前测试覆盖基础竞标、执行、心跳、规划异常和旧快照保护；断线恢复、竞标消息丢失或重发的一致性仍需与组二研究联调。
- 规划器当前在执行线程同步调用，没有独立的规划超时机制。
- Shuxiao Ma 已新增 10 条难指令并完成数据与基线检查，见 `results/g3/hard_instructions.md`；他组人工复核和第一组最佳模型评测待完成。最终两机断网完整演示尚未完成。
