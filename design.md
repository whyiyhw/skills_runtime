# `skills_runtime` 架构设计文档

本文档描述 `skills_runtime` 的架构、canonical 模型与开发路线图；**v0.1 与 v0.2 已按本设计在仓库中实现**，代码位于 `src/skills_runtime/`，示例与测试见 `examples/workspace/` 与 `tests/`。

---

## 目录

1. [项目定位](#1-项目定位)
2. [架构分层](#2-架构分层)
3. [Canonical Model 设计](#3-canonical-model-设计)
4. [Adapter 设计](#4-adapter-设计)
5. [Workspace 模型](#5-workspace-模型)
6. [运行时主流程](#6-运行时主流程)
7. [Python 项目骨架](#7-python-项目骨架)
8. [开发路线图](#8-开发路线图)
9. [非功能性原则](#9-非功能性原则)
10. [v0.1 完成定义](#10-v01-完成定义)
11. [v0.2 完成定义](#11-v02-完成定义)
12. [v0.5 完成定义](#12-v05-完成定义)
13. [v0.8 完成定义](#13-v08-完成定义)
14. [v1.0 完成定义](#14-v10-完成定义)
15. [推荐配套文档](#15-推荐配套文档)

---

## 1. 项目定位

`skills_runtime` 的核心定位：

> **它是一个兼容型 skill 执行宿主，而不是新的 skill 标准，也不是大而全的 agent 平台。**

它要解决的问题：

- 已有 skill bundle 怎么被发现
- 怎么被选中
- 怎么被加载
- 怎么按需读取资源
- 怎么安全执行
- 怎么把执行过程暴露给上层 agent

如果要把整套设计压成一句话：

> **`skills_runtime` 是一个基于 Python 的兼容型 skill 执行内核，围绕目录型 skill bundle、workspace 宿主、渐进加载和受控执行设计，优先对齐 Claude / OpenClaw 风格技能生态，并通过 adapter 兼容 Codex 类宿主环境。**

---

## 2. 架构分层

整体架构遵循清晰分层：

```text
Agent / Host
  -> Skill Router
  -> Skill Runtime Core
  -> Ecosystem Adapters
  -> Resource / Script Execution Layer
  -> Sandbox / Workspace Layer
```

共 6 层，各层职责如下。

---

### 第一层：Host Interface

上层 agent 与 `skills_runtime` 的边界层。

职责：
- 判断当前用户请求是否该走 skill
- 提供当前 workspace 信息
- 声明宿主允许哪些工具
- 将 skill 执行结果回传给上层

最小接口：

```python
class RuntimeHost:
    def get_workspace_root(self) -> str: ...
    def get_user_input(self) -> str: ...
    def get_host_context(self) -> dict: ...
    def emit_event(self, event: dict) -> None: ...
```

后续如需兼容多种宿主（本地 CLI agent、Web agent、Codex 风格 coding host、OpenClaw 风格 workspace host），这层可平滑扩展。

---

### 第二层：Skill Registry

职责：知道"有什么 skill"。

做：
- 扫描 workspace/skills 目录
- 建 skill 索引
- 提供 skill metadata
- 给 router 提供候选列表

不做：
- 执行 skill
- 加载 references
- 跑脚本

**主要模块**：`scanner.py`、`parser.py`、`catalog.py`

---

### 第三层：Skill Router

职责：从候选 skill 中选出最匹配的一个。

输入：
- 用户请求
- 当前 host context
- registry 中的 skill metadata

输出：
- 选中的 skill
- 或"不使用任何 skill"
- 或多个候选 skill 的排序结果

Router 不读取完整 skill 包，只基于最小 metadata 做判断。独立出来的原因是：routing 是一个独立问题，后续升级为 embedding 检索或 LLM rerank 时不会污染 runtime core。

---

### 第四层：Runtime Core

项目的核心执行层。

职责：
- 加载选中的 skill
- 构造执行上下文
- 按需读取 resources
- 驱动脚本执行
- 收集结果
- 管理执行状态

这层只处理内部统一模型，不直接关心某个生态的细节。

---

### 第五层：Ecosystem Adapters

兼容 Codex / Claude Code / OpenClaw 的关键层。

职责：
- 解析不同生态的 skill layout 差异
- 识别 metadata 来源差异
- 提供宿主上下文桥接
- 将外部 skill bundle 规范映射为内部 canonical model

示例 adapter：
- `ClaudeSkillAdapter`
- `OpenClawSkillAdapter`
- `CodexHostAdapter`

设计原则：**对外兼容差异，对内保持稳定。**

---

### 第六层：Execution & Sandbox Layer

负责资源和脚本的真正执行。

包括：
- references 读取
- assets 定位
- scripts 执行
- cwd 限制
- timeout
- 路径约束
- 默认禁网
- 未来的容器隔离

可视为 runtime 的"执行后端"。

---

## 3. Canonical Model 设计

第一版只定义 5 个核心对象，不过度抽象。

---

### 3.1 `SkillRecord`

表示"已发现但未加载"的 skill，服务于 registry、routing 和 discovery UI。

```python
# models/skill.py
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Optional

SkillSource = Literal["local", "bundled", "managed", "imported"]


@dataclass
class SkillRecord:
    id: str
    name: str
    root_dir: Path
    entrypoint: Path
    description: Optional[str] = None
    ecosystem: Optional[str] = None
    source: SkillSource = "local"
    frontmatter: Optional[dict[str, Any]] = None
```

v0.2 起 `source` 用于标记 skill 来源（local / bundled / managed / imported），便于适配层与 UI 区分。

---

### 3.2 `LoadedSkill`

表示"已选中并加载入口文件"的 skill。

```python
# models/skill.py（续）
from dataclasses import dataclass, field
from typing import Any


@dataclass
class LoadedSkill:
    record: SkillRecord
    instructions: str
    frontmatter: dict[str, Any] | None = None
    resolved_resources: list[str] = field(default_factory=list)
```

职责：
- 保存 `SKILL.md` 正文
- 保存已识别的资源引用
- 作为构造 execution context 的输入

---

### 3.3 `ResourceRef`

表示 skill 中某个可加载资源，将"skill 内提到的文件"显式化。

```python
# models/resource.py
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


ResourceKind = Literal["reference", "script", "asset"]


@dataclass
class ResourceRef:
    kind: ResourceKind
    rel_path: str
    abs_path: Path
```

---

### 3.4 `ExecutionContext`

表示当前一次 skill 执行的运行时上下文，将执行状态显式化而非散落在函数参数里。

```python
# models/execution.py
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionContext:
    user_input: str
    workspace_root: str
    host_context: dict[str, Any] = field(default_factory=dict)
    loaded_references: list[str] = field(default_factory=list)
    tool_outputs: list[str] = field(default_factory=list)
```

---

### 3.5 `ExecutionResult`

表示 skill 执行后的统一输出，所有消费方（CLI、API、UI、agent orchestration）只消费这种结构。

```python
# models/execution.py（续）
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ExecutionResult:
    skill_id: str
    success: bool
    output: Optional[str] = None
    error: Optional[str] = None
    logs: list[dict[str, Any]] = field(default_factory=list)
```

---

## 4. Adapter 设计

Adapter 分两类：**Skill Bundle Adapter** 和 **Host Adapter**。

---

### 4.1 Skill Bundle Adapter

负责适配外部 skill 目录形态。

典型职责：
- 如何发现 skill root
- 如何识别 entrypoint
- 如何解析 metadata
- 如何识别 resource layout

接口：

```python
# adapters/base.py
from pathlib import Path
from skills_runtime.models.resource import ResourceRef
from skills_runtime.models.skill import LoadedSkill, SkillRecord, SkillSource


class SkillBundleAdapter:
    ecosystem_name: str = "generic"

    def detect(self, skill_root: Path) -> bool:
        raise NotImplementedError

    def parse_record(self, skill_root: Path) -> SkillRecord:
        raise NotImplementedError

    def load_skill(self, record: SkillRecord) -> LoadedSkill:
        raise NotImplementedError

    def list_resources(self, skill_root: Path) -> list[ResourceRef]:
        """发现 skill 内资源（references、scripts、assets）。"""
        raise NotImplementedError

    def get_default_source(self) -> SkillSource:
        """返回该 adapter 默认的 source 类型。"""
        return "local"
```

**ClaudeSkillAdapter**（v0.2 已完整实现）：兼容 `SKILL.md`、references / scripts / assets、本地目录工作方式；`detect` / `parse_record` / `load_skill` / `list_resources` 均实现，`ecosystem="claude"`，`source="local"`。

**OpenClawSkillAdapter**（v0.2 已完整实现）：兼容 workspace 下的 `skills/<skill>/SKILL.md`、宿主 workspace 语义；支持从 frontmatter 推断 `source`（local / bundled / managed / imported）。

---

### 4.2 Host Adapter

负责适配宿主环境，而非 skill 目录本身。

```python
# adapters/host_base.py
class HostAdapter:
    host_name: str = "generic"

    def get_workspace_root(self) -> str: ...
    def get_runtime_context(self) -> dict: ...
    def get_allowed_tools(self) -> list[str]: ...
```

**CodexHostAdapter**（v0.2 雏形已实现）属于 Host Adapter 而非 Bundle Adapter，继承 `HostAdapter`，实现 `get_workspace_root()`（当前工作目录）、`get_runtime_context()`（`host` / `mode`）、`get_allowed_tools()`（如 `shell`、`file_read`、`file_write`）。后续可继续扩展当前仓库路径、当前文件上下文、shell policy 等。

---

## 5. Workspace 模型

Workspace 是一等公民，从第一版就显式建模：

```text
workspace/
  AGENTS.md
  TOOLS.md
  skills/
    prd-writer/
      SKILL.md
      references/
      scripts/
    code-review/
      SKILL.md
```

两个好处：
1. skill 不是孤立运行，而是运行在 workspace 中，宿主上下文更自然
2. 与 OpenClaw workspace skill 模型对齐，后续几乎不需要返工

---

## 6. 运行时主流程

```text
1.  Scan workspace skills
2.  Build skill catalog
3.  Route user request
4.  Select adapter
5.  Load SKILL.md
6.  Resolve referenced resources
7.  Build execution context
8.  Execute scripts/resources on demand
9.  Return structured result
10. Emit logs/events
```

这条链路的价值：将 skill runtime 变成一个**有状态、有阶段、有边界**的执行系统，而不是一次性 prompt 拼接器。

---

## 7. Python 项目骨架

### 7.1 推荐目录结构

```text
skills_runtime/
  pyproject.toml
  README.md

  src/
    skills_runtime/
      __init__.py
      main.py

      config.py
      exceptions.py
      logging.py

      models/
        __init__.py
        skill.py          # SkillRecord, LoadedSkill
        resource.py       # ResourceRef
        execution.py      # ExecutionContext, ExecutionResult

      registry/
        __init__.py
        scanner.py        # 扫描 workspace/skills 目录
        parser.py         # 解析 SKILL.md frontmatter + body
        catalog.py        # SkillCatalog，管理 SkillRecord 列表

      routing/
        __init__.py
        retrieve.py       # 关键词评分检索
        router.py         # SkillRouter，路由入口

      runtime/
        __init__.py
        loader.py         # 加载 SKILL.md -> LoadedSkill
        resolver.py       # 路径安全解析（防路径逃逸）
        context_builder.py # 构造 prompt 级执行上下文
        executor.py       # 读取 reference、执行脚本

      adapters/
        __init__.py
        base.py           # SkillBundleAdapter 基类
        host_base.py      # HostAdapter 基类
        registry.py       # AdapterRegistry，bundle adapter 注册与检测
        claude.py         # ClaudeSkillAdapter
        openclaw.py       # OpenClawSkillAdapter
        codex_host.py     # CodexHostAdapter

      tools/
        __init__.py
        base.py
        local_tools.py

      sandbox/
        __init__.py
        policy.py         # SandboxPolicy
        process_runner.py # 受控子进程执行

      workspace/
        __init__.py
        manager.py        # WorkspaceManager

  examples/
    workspace/
      AGENTS.md
      TOOLS.md
      skills/
        demo-skill/
          SKILL.md
          references/
            template.md
          scripts/
            hello.py
        openclaw-demo/   # v0.2：OpenClaw 示例（ecosystem/source 标记）
          SKILL.md
          references/
          scripts/

  tests/
    conftest.py        # workspace_root, skills_root fixtures
    test_parser.py
    test_scanner.py
    test_resolver.py
    test_executor.py
    test_main.py       # 端到端 SkillsRuntime.handle() 测试
    test_adapters.py   # v0.2：SkillBundleAdapter、AdapterRegistry
    test_host_adapter.py # v0.2：HostAdapter、CodexHostAdapter
```

上述结构已在当前仓库中实现；v0.2 起 adapter 层（含 registry、host_base）完整接入 scanner/catalog/main；`config.py`、`exceptions.py`、`logging.py` 为最小实现，`tools/` 为占位。

---

### 7.2 核心模块代码

#### `registry/parser.py`

```python
import re
from pathlib import Path
from typing import Any
import yaml


def parse_skill_markdown(path: Path) -> tuple[dict[str, Any] | None, str]:
    content = path.read_text(encoding="utf-8")

    match = re.match(r"^---\n(.*?)\n---\n(.*)$", content, re.DOTALL)
    if not match:
        return None, content

    frontmatter_raw = match.group(1)
    body = match.group(2)

    try:
        frontmatter = yaml.safe_load(frontmatter_raw) or {}
    except Exception:
        frontmatter = None

    return frontmatter, body
```

---

#### `registry/scanner.py`

```python
import uuid
from pathlib import Path
from skills_runtime.models.skill import SkillRecord
from skills_runtime.registry.parser import parse_skill_markdown


def scan_skills(skills_root: Path) -> list[SkillRecord]:
    results: list[SkillRecord] = []

    if not skills_root.exists():
        return results

    for child in skills_root.iterdir():
        if not child.is_dir():
            continue

        skill_md = child / "SKILL.md"
        if not skill_md.exists():
            continue

        frontmatter, body = parse_skill_markdown(skill_md)

        name = (
            frontmatter.get("name")
            if frontmatter and isinstance(frontmatter.get("name"), str)
            else child.name
        )
        description = (
            frontmatter.get("description")
            if frontmatter and isinstance(frontmatter.get("description"), str)
            else body[:200].strip().replace("\n", " ")
        )

        results.append(
            SkillRecord(
                id=str(uuid.uuid4()),
                name=name,
                description=description,
                root_dir=child,
                entrypoint=skill_md,
                frontmatter=frontmatter,
            )
        )

    return results
```

---

#### `registry/catalog.py`

```python
from pathlib import Path
from skills_runtime.models.skill import SkillRecord
from skills_runtime.registry.scanner import scan_skills


class SkillCatalog:
    def __init__(self, skills_root: Path):
        self.skills_root = skills_root
        self._skills: list[SkillRecord] = []

    def refresh(self) -> None:
        self._skills = scan_skills(self.skills_root)

    def list(self) -> list[SkillRecord]:
        return self._skills

    def get(self, skill_id: str) -> SkillRecord | None:
        for skill in self._skills:
            if skill.id == skill_id:
                return skill
        return None
```

---

#### `routing/retrieve.py`

```python
from skills_runtime.models.skill import SkillRecord


def retrieve_skills(query: str, skills: list[SkillRecord], top_k: int = 5) -> list[SkillRecord]:
    query_lower = query.lower()
    scored: list[tuple[int, SkillRecord]] = []

    for skill in skills:
        score = 0

        if skill.name.lower() in query_lower:
            score += 3

        if skill.description:
            for token in query_lower.split():
                if token in skill.description.lower():
                    score += 1

        scored.append((score, skill))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [skill for score, skill in scored[:top_k] if score > 0]
```

v0.1 先用关键词评分，后续可替换为 embedding 检索或 LLM rerank，不影响 router 接口。

---

#### `routing/router.py`

```python
from skills_runtime.models.skill import SkillRecord
from skills_runtime.routing.retrieve import retrieve_skills


class SkillRouter:
    def route(self, user_input: str, skills: list[SkillRecord]) -> SkillRecord | None:
        candidates = retrieve_skills(user_input, skills, top_k=1)
        return candidates[0] if candidates else None
```

---

#### `runtime/loader.py`

```python
from skills_runtime.models.skill import SkillRecord, LoadedSkill
from skills_runtime.registry.parser import parse_skill_markdown


def load_skill(record: SkillRecord) -> LoadedSkill:
    frontmatter, body = parse_skill_markdown(record.entrypoint)
    return LoadedSkill(
        record=record,
        instructions=body,
        frontmatter=frontmatter,
    )
```

---

#### `runtime/resolver.py`

路径安全解析，是后续读取 references、运行 scripts、读取 assets 的基础，必须优先实现。

```python
from pathlib import Path


def resolve_skill_path(skill_root: Path, rel_path: str) -> Path:
    skill_root = skill_root.resolve()
    resolved = (skill_root / rel_path).resolve()

    if resolved != skill_root and skill_root not in resolved.parents:
        raise ValueError(f"Path escapes skill root: {rel_path}")

    return resolved
```

---

#### `runtime/context_builder.py`

```python
from skills_runtime.models.skill import LoadedSkill
from skills_runtime.models.execution import ExecutionContext


def build_skill_context(skill: LoadedSkill, context: ExecutionContext) -> str:
    parts = [
        "You are executing a selected skill inside a controlled runtime.",
        "Only use resources that have been explicitly loaded.",
        "Do not invent file contents or execution results.",
        "",
        "[SKILL INSTRUCTIONS]",
        skill.instructions,
        "",
        "[USER TASK]",
        context.user_input,
    ]

    if context.loaded_references:
        parts.extend(["", "[LOADED REFERENCES]", *context.loaded_references])

    if context.tool_outputs:
        parts.extend(["", "[TOOL OUTPUTS]", *context.tool_outputs])

    return "\n".join(parts)
```

---

#### `runtime/executor.py`

v0.1 只支持读取 reference 和执行 Python 脚本。

```python
from pathlib import Path
from skills_runtime.models.skill import LoadedSkill
from skills_runtime.runtime.resolver import resolve_skill_path
import subprocess


def load_reference(skill: LoadedSkill, rel_path: str) -> str:
    path = resolve_skill_path(skill.record.root_dir, rel_path)
    return path.read_text(encoding="utf-8")


def run_skill_script(skill: LoadedSkill, rel_path: str, args: list[str] | None = None) -> dict:
    args = args or []
    script_path = resolve_skill_path(skill.record.root_dir, rel_path)

    result = subprocess.run(
        ["python", str(script_path), *args],
        cwd=skill.record.root_dir,
        capture_output=True,
        text=True,
        timeout=30,
    )

    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.returncode,
    }
```

---

#### `sandbox/policy.py`

```python
from dataclasses import dataclass


@dataclass
class SandboxPolicy:
    allow_network: bool = False
    timeout_seconds: int = 30
    allow_python_scripts: bool = True
```

---

#### `sandbox/process_runner.py`

```python
import subprocess
from pathlib import Path
from skills_runtime.sandbox.policy import SandboxPolicy


def run_process(
    command: list[str], cwd: Path, policy: SandboxPolicy
) -> dict:
    result = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=policy.timeout_seconds,
    )
    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.returncode,
    }
```

---

#### `workspace/manager.py`

```python
from pathlib import Path


class WorkspaceManager:
    def __init__(self, root: Path):
        self.root = root

    @property
    def skills_root(self) -> Path:
        return self.root / "skills"

    @property
    def agents_file(self) -> Path:
        return self.root / "AGENTS.md"

    @property
    def tools_file(self) -> Path:
        return self.root / "TOOLS.md"
```

---

#### `main.py`（最小执行链路）

```python
from pathlib import Path

from skills_runtime.models.execution import ExecutionContext
from skills_runtime.registry.catalog import SkillCatalog
from skills_runtime.routing.router import SkillRouter
from skills_runtime.runtime.context_builder import build_skill_context
from skills_runtime.runtime.loader import load_skill


class SkillsRuntime:
    def __init__(self, workspace_root: Path):
        self.workspace_root = Path(workspace_root)
        self.catalog = SkillCatalog(self.workspace_root / "skills")
        self.router = SkillRouter()

    def refresh(self) -> None:
        self.catalog.refresh()

    def handle(self, user_input: str) -> dict:
        skills = self.catalog.list()
        selected = self.router.route(user_input, skills)

        if not selected:
            return {
                "mode": "base",
                "skill": None,
                "context": None,
            }

        loaded = load_skill(selected)
        exec_ctx = ExecutionContext(
            user_input=user_input,
            workspace_root=str(self.workspace_root),
        )

        context = build_skill_context(loaded, exec_ctx)

        return {
            "mode": "skill",
            "skill": loaded.record.name,
            "context": context,
        }
```

---

### 7.3 推荐开发顺序

**第 1 批**（能发现）：
- `models/skill.py`
- `registry/parser.py`
- `registry/scanner.py`
- `registry/catalog.py`

**第 2 批**（能选中、能加载）：
- `routing/retrieve.py`
- `routing/router.py`
- `runtime/loader.py`

**第 3 批**（能构造运行时上下文）：
- `runtime/resolver.py`
- `runtime/context_builder.py`
- `main.py`

**第 4 批**（能安全执行）：
- `runtime/executor.py`
- `sandbox/policy.py`
- `sandbox/process_runner.py`

**第 5 批**（兼容生态、留扩展接口）：
- `adapters/base.py`
- `adapters/claude.py`
- `adapters/openclaw.py`
- `workspace/manager.py`

---

## 8. 开发路线图

### v0.1 — 可加载的最小 runtime

目标：**能挂接，能执行。**

- workspace 扫描
- `SKILL.md` 发现
- `SkillRecord` 建模
- skill routing（关键词级）
- `LoadedSkill` 加载
- 基础 context builder
- references 按需读取
- Python scripts 执行
- `resolve_skill_path`（路径逃逸保护）
- timeout + cwd 限制

---

### v0.2 — 兼容适配层（已实现）

目标：**能兼容。**

- [x] `SkillBundleAdapter` 接口（含 `list_resources`、`get_default_source`）
- [x] `ClaudeSkillAdapter` 完整实现
- [x] `OpenClawSkillAdapter` 完整实现
- [x] `HostAdapter` 基础接口
- [x] `CodexHostAdapter` 雏形
- [x] skill source 标记（local / bundled / managed / imported）
- [x] `AdapterRegistry` 与 scanner/catalog/main 集成；不传 adapter 时回退 v0.1 内联逻辑

---

### v0.5 — 可观测与稳定化（已实现）

目标：**能看见，能排障。**

- [x] `ExecutionResult` 统一返回（`handle()` 返回 `ExecutionResult`，含 `logs`、`route_explanation`）
- [x] skill 选择日志（`RuntimeEventLogger` 记录 route 阶段）
- [x] resource 加载日志（`load_reference` 可选 event_logger）
- [x] script 执行日志（`run_skill_script` 集成 SandboxPolicy、event_logger）
- [x] 错误模型标准化（SkillParseError、ResourceLoadError、ScriptExecutionError、AdapterError 等）
- [x] 简单 cache（`SkillCache` mtime 缓存，集成 parser/scanner/catalog）
- [x] routing explanation（`RouteCandidate`、`RouteExplanation`，router 返回 (selected, explanation)）

---

### v0.8 — workflow 化（已实现）

目标：**能组合。**

- [x] 多 skill chaining（`handle_chain(steps)`、`ChainExecutor`、`ChainStep`、`ChainResult`）
- [x] skill fallback（`FallbackPolicy`: abort / skip / try_next）
- [x] step-based execution（`StepOutput`、`previous_outputs` 注入 context_builder）
- [x] 子 skill 调用（`invoke(skill_id_or_query, input)`，递归深度限制 `MaxDepthError`）
- [x] output 结构化传递（`StepOutput` 含 text、data、references_loaded、script_results、logs）

---

### v1.0 — 生态就绪版（已实现）

目标：**能沉淀，能扩展。**

- [x] zip / git install（`install_skill`、`ZipInstaller`、`GitInstaller`；`SkillsRuntime.install(source, name)`）
- [x] private registry adapter（`RegistryClient`、`RegistryEntry`、`HttpRegistryClient`；`install_from_registry(name, version, registry)`）
- [x] stronger sandbox（`SandboxPolicy` 扩展：max_output_bytes、allowed_paths、env_whitelist；process_runner 截断输出与 env 过滤）
- [x] permission hooks（`PermissionHook`、before_script_execute/network/file_write；executor 集成）
- [x] stable public Python API（统一导出；CodexHostAdapter 移至 `adapters.codex_host` 显式导入）
- [x] 兼容性清理：Claude/OpenClaw 合并为 `DefaultSkillAdapter`，去除 ecosystem/source、to_dict、scanner 回退，删除 COMPATIBILITY.md

---

## 9. 非功能性原则

以下为必须坚守的设计红线：

| 红线 | 说明 |
|------|------|
| **不强制 manifest** | 没有 manifest 也能跑 |
| **不全量注入 skill 内容** | 只能渐进加载 |
| **不允许路径逃逸** | 所有路径都从 skill root 解析 |
| **不允许默认任意执行** | 默认只支持白名单执行模型 |
| **不把 adapter 差异写死在 core** | 生态差异必须通过 adapter 吸收 |

---

## 10. v0.1 完成定义

v0.1 的 Done Definition（当前代码已满足）：

- [x] 能扫描 `workspace/skills` 下的 skill 目录
- [x] 能识别 `SKILL.md`
- [x] 能构建 `SkillRecord`
- [x] 能根据用户请求选中一个 skill
- [x] 能加载 `SKILL.md`
- [x] 能生成执行上下文
- [x] 能按路径读取一个 reference
- [x] 能执行一个 Python 脚本
- [x] 有路径逃逸保护
- [x] 有 timeout

以上 10 项由 `registry/`、`routing/`、`runtime/`（含 `resolver`、`executor`）及 `tests/`（含 `test_main.py` 端到端）覆盖；运行 `pytest tests/` 可验证。

---

## 11. v0.2 完成定义

v0.2 的 Done Definition（当前代码已满足）：

- [x] `SkillRecord` 含 `source` 字段（`SkillSource` 类型）
- [x] `SkillBundleAdapter` 含 `list_resources()`、`get_default_source()`
- [x] `ClaudeSkillAdapter` 实现 detect / parse_record / load_skill / list_resources，`ecosystem="claude"`
- [x] `OpenClawSkillAdapter` 同上，`ecosystem="openclaw"`，source 可从 frontmatter 推断
- [x] `HostAdapter` 基类与 `CodexHostAdapter` 实现 get_workspace_root / get_runtime_context / get_allowed_tools
- [x] `AdapterRegistry` 默认注册 Claude、OpenClaw；scanner 可选通过 adapter 解析；无匹配时回退 v0.1 逻辑
- [x] `SkillsRuntime` 支持可选 `host_adapter`、`bundle_adapters`；host context 注入 `ExecutionContext` 并参与 context_builder
- [x] 测试：`test_adapters.py`、`test_host_adapter.py` 及 main 集成用例；`examples/workspace/skills/openclaw-demo` 示例

运行 `pytest tests/` 可验证 v0.1 + v0.2 行为。

---

## 12. v0.5 完成定义

v0.5 的 Done Definition（当前代码已满足）：

- [x] `handle()` 返回 `ExecutionResult`（含 `skill_id`、`success`、`output`、`error`、`logs`、`route_explanation`、`skill_name`）
- [x] `RuntimeEvent`、`RuntimeEventLogger`；事件 phase（scan/route/load/resolve/execute）、level、message、data、timestamp
- [x] `RouteCandidate`（skill_name、skill_id、score、matched_tokens）、`RouteExplanation`（query、candidates、selected、reason）；`SkillRouter.route()` 返回 `(SkillRecord | None, RouteExplanation)`
- [x] 异常层级：SkillParseError、SkillNotFoundError、ResourceLoadError、ScriptExecutionError、AdapterError
- [x] `SkillCache`（get/put/invalidate）；`parse_skill_markdown(path, cache)`、`scan_skills(..., cache)`、`SkillCatalog(..., skill_cache)` 集成
- [x] executor 使用 `SandboxPolicy`、`run_process`，可选 `event_logger` 记录执行
- [x] `ExecutionResult.to_dict()` 向后兼容旧 dict 形状
- [x] 测试：test_event_logger、test_route_explanation、test_cache；test_main、test_executor 更新

运行 `pytest tests/` 可验证 v0.1 + v0.2 + v0.5 行为。

---

## 13. v0.8 完成定义

v0.8 的 Done Definition（当前代码已满足）：

- [x] `handle_chain(steps: list[ChainStep])` 返回 `ChainResult`（steps、success、error、logs）
- [x] `invoke(skill_id_or_query, input, depth, max_depth)` 返回 `StepOutput`，深度超限抛 `MaxDepthError`
- [x] `StepOutput`（skill_id、skill_name、success、error、text、data、references_loaded、script_results、logs）
- [x] `ChainStep`（query、skill_id、input_override、fallback、max_fallback_candidates）
- [x] `FallbackPolicy`：abort / skip / try_next；try_next 时按路由候选依次尝试
- [x] `build_skill_context(..., previous_outputs)` 注入 `[PREVIOUS STEP OUTPUTS]`
- [x] 异常：`WorkflowError`、`MaxDepthError`
- [x] 测试：test_workflow_models、test_chain、test_fallback、test_sub_skill；test_main 增加 handle_chain / invoke 用例；示例 `examples/workspace/skills/summarizer`

运行 `pytest tests/` 可验证 v0.1 + v0.2 + v0.5 + v0.8 行为。

---

## 14. v1.0 完成定义

v1.0 的 Done Definition（当前代码已满足）：

- [x] 兼容性清理：`DefaultSkillAdapter` 替代 Claude/OpenClaw；`SkillRecord` 去除 ecosystem、source；去除 `ExecutionResult.to_dict()`；scanner 要求 `adapter_registry`，无回退；删除 COMPATIBILITY.md
- [x] `install_skill(source, target_dir, name)`；`ZipInstaller`、`GitInstaller`；`SkillsRuntime.install(source, name)` 返回 `SkillRecord`
- [x] `RegistryClient`、`RegistryEntry`、`HttpRegistryClient`；`SkillsRuntime.install_from_registry(name, version, registry)`
- [x] `SandboxPolicy`：max_output_bytes、allowed_paths、env_whitelist、hooks；`run_process` 输出截断与 env 过滤
- [x] `PermissionHook`（before_script_execute 等）；executor 执行前调用 hooks
- [x] 公开 API：`InstallError`、`install_skill`、`RegistryClient`、`RegistryEntry`、`SandboxPolicy`、`PermissionHook`；CodexHostAdapter 仅从 `skills_runtime.adapters.codex_host` 导入
- [x] 测试：test_installer、test_registry_client、test_sandbox_enhanced、test_permission_hooks；test_main 增加 install_from_zip

运行 `pytest tests/` 可验证 v0.1～v1.0 行为。

---

## 15. 推荐配套文档

代码之外，同步维护以下 2 份文档：

- **`README.md`**：项目定位、安装、快速开始、v1.0 范围（含 install、install_from_registry、SandboxPolicy、PermissionHook）、运行测试
- **`ARCHITECTURE.md`**：模块分层与 canonical model（含 Installer、PermissionHook、DefaultSkillAdapter）

包入口 **`src/skills_runtime/__init__.py`** 导出：`__version__`（`"1.0.0"`）、`SkillsRuntime`、`SkillRecord`、`LoadedSkill`、`ExecutionContext`、`ExecutionResult`、`RuntimeEvent`、`RouteCandidate`、`RouteExplanation`、`RuntimeEventLogger`、`SkillCache`、`HostAdapter`、`AdapterRegistry`、`DefaultSkillAdapter`、`SandboxPolicy`、`PermissionHook`、`install_skill`、`RegistryClient`、`RegistryEntry`，workflow 类型 `ChainExecutor`、`ChainResult`、`ChainStep`、`FallbackPolicy`、`StepOutput`，以及异常类 `SkillsRuntimeError`、`PathEscapeError`、`SkillParseError`、`SkillNotFoundError`、`ResourceLoadError`、`ScriptExecutionError`、`AdapterError`、`WorkflowError`、`MaxDepthError`、`InstallError`。**`CodexHostAdapter`** 从 **`skills_runtime.adapters.codex_host`** 显式导入。
