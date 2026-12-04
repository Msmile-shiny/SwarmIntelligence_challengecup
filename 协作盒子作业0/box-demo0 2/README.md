# 协作盒子 作业 0：第一版 demo

任务说明见 **Tasks.pdf**。第三组运行与验收说明见 [g3/README.md](g3/README.md)。

```bash
uv sync --locked                 # 有网时装好依赖
uv run pytest                    # 起始包自测 7 项通过，其余先失败
uv run python -m box.check_data  # 检查指令集
```

目录：`data/` 统一输入，`schemas/` 数据格式，`box/` 共用部分（不要改），`g1/` `g2/` `g3/` 各组代码，`skills/` skill 包，`tests/` 测试（各组改 `tests/adapters.py` 接线），`results/` 实验结果。
