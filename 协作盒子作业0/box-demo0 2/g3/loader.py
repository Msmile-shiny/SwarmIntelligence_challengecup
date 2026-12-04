"""发现技能包，读取说明书，并按需加载实现。"""

import hashlib
import importlib.util
from pathlib import Path

from box import contracts as C


class SkillLoader:
    def __init__(self, skills_dirs):
        self.manifests = {}
        self.impl_paths = {}
        self._runs = {}
        for directory in skills_dirs:
            root = Path(directory)
            if not root.is_dir():
                raise ValueError(f"技能目录不存在：{root}")
            for package in sorted(root.iterdir()):
                manifest_path = package / "skill.json"
                if not package.is_dir() or not manifest_path.is_file():
                    continue
                manifest = C.read_json(manifest_path)
                errors = C.schema_errors(manifest, "skill")
                if errors:
                    raise ValueError(f"{manifest_path}: {'; '.join(errors)}")
                name = manifest["name"]
                if name in self.manifests:
                    raise ValueError(f"技能名称重复：{name}")
                impl_path = package / "impl.py"
                if not impl_path.is_file():
                    raise ValueError(f"缺少技能实现：{impl_path}")
                self.manifests[name] = manifest
                self.impl_paths[name] = impl_path.resolve()

    def list_skills(self):
        """列出说明书；此时不执行插件中的 Python 代码。"""
        return list(self.manifests.values())

    def load_run(self, name):
        """首次使用时加载实现，之后复用同一个 run 函数。"""
        if name not in self._runs:
            path = self.impl_paths[name]
            module_name = "g3_skill_" + hashlib.sha256(str(path).encode()).hexdigest()
            spec = importlib.util.spec_from_file_location(module_name, path)
            if spec is None or spec.loader is None:
                raise ValueError(f"无法加载技能实现：{path}")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            run = getattr(module, "run", None)
            if not callable(run):
                raise ValueError(f"技能实现缺少可调用的 run：{path}")
            self._runs[name] = run
        return self._runs[name]


def list_skills(skills_dirs):
    return SkillLoader(skills_dirs).list_skills()
