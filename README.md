# skills_runtime

**skills_runtime** 是目录型 skill bundle 的执行宿主：围绕 workspace、渐进加载和受控执行设计，支持 zip/git 安装、私有 registry、沙箱策略与权限钩子。

它不是新的 skill 标准，也不是大而全的 agent 平台，而是解决：skill 如何被发现、选中、加载、按需读取资源、安全执行，以及如何把执行过程暴露给上层 agent。

## 安装

```bash
pip install -e .
```

开发依赖（运行测试）：

```bash
pip install -e ".[dev]"
```

## 快速开始

```python
from pathlib import Path
from skills_runtime import SkillsRuntime

workspace = Path("examples/workspace")
rt = SkillsRuntime(workspace)
rt.refresh()

result = rt.handle("run demo skill")
# result 为 ExecutionResult：result.success, result.skill_id, result.output, result.logs, result.route_explanation
```

链式执行与子 skill 调用：

```python
from skills_runtime.workflow import ChainStep, ChainResult

chain_result = rt.handle_chain([
    ChainStep(query="run demo skill"),
    ChainStep(query="summarize the output"),
])
# chain_result.steps[i].text 为每步输出；第二步会收到 [PREVIOUS STEP OUTPUTS]

step_out = rt.invoke("demo skill", input="custom input")  # 单 skill 调用，返回 StepOutput
```

安装 skill（zip 或 git；git 支持子路径）：

```python
record = rt.install("https://example.com/skill.zip", name="my-skill")  # 返回 SkillRecord
# Git 子路径安装（如 deer-flow 的 ppt-generation）：
record = rt.install(
    "https://github.com/bytedance/deer-flow.git",
    name="ppt-generation",
    subpath="skills/public/ppt-generation",
)
# 或从 registry：rt.install_from_registry("skill-name", version="1.0", registry=my_registry)
```

可选：传入 Host Adapter 与自定义 Bundle Adapters（CodexHostAdapter 需从 `skills_runtime.adapters.codex_host` 导入）：

```python
from pathlib import Path
from skills_runtime import SkillsRuntime, AdapterRegistry, DefaultSkillAdapter
from skills_runtime.adapters.codex_host import CodexHostAdapter

rt = SkillsRuntime(
    Path("workspace"),
    host_adapter=CodexHostAdapter(),
    bundle_adapters=[DefaultSkillAdapter()],
)
rt.refresh()
result = rt.handle("run demo skill")
```

## v1.0 范围

- **单请求**：`handle()` 返回 `ExecutionResult`（success、output、error、logs、route_explanation）。
- **链式执行**：`handle_chain(steps)` 返回 `ChainResult`；`ChainStep` 支持 query/skill_id、input_override、FallbackPolicy。
- **子 skill 调用**：`invoke(skill_id_or_query, input)` 返回 `StepOutput`；递归深度限制。
- **安装**：`install(source, name)`（zip/git）、`install_from_registry(name, version, registry)`；`install_skill`、`RegistryClient`、`RegistryEntry`。
- **沙箱**：`SandboxPolicy`（max_output_bytes、env_whitelist、hooks）；`PermissionHook`（before_script_execute 等）。
- **适配**：`DefaultSkillAdapter` 统一目录型 skill；无 ecosystem/source 兼容层。
- **可观测**：RuntimeEvent、RouteExplanation、SkillCache。

## PPT 生成 Demo

从 [deer-flow](https://github.com/bytedance/deer-flow) 加载 **ppt-generation** 与 **image-generation** skill，按 SKILL 流程生成演示 PPT：

```bash
pip install -e ".[demo]"   # pillow、python-pptx、requests
python examples/demo_ppt_generation.py
```

- **无 API Key**：内置演示规划 + Pillow 占位图，合成 `examples/ppt_demo_workspace/outputs/presentation.pptx`。
- **OpenRouter（规划）**：设置 `OPENROUTER_API_KEY` 后，可传入主题由 LLM 生成规划：

```bash
set OPENROUTER_API_KEY=sk-or-...
python examples/demo_ppt_generation.py "Create a 5-slide product launch for an AI coding assistant"
```

- **Gemini（真实出图）**：设置 `GEMINI_API_KEY` 后，使用 deer-flow 的 [image-generation](https://github.com/bytedance/deer-flow/tree/main/skills/public/image-generation) skill 逐页生成图片（首页定风格，后续页以上一页为 reference 保持一致性），再合成 PPTX。默认每页间隔 5 秒以减轻 429 限流；可设 `GEMINI_IMAGE_DELAY_SECONDS=10` 等调整。若遇 429，稍等约 1 分钟后重试。

```bash
set GEMINI_API_KEY=...
python examples/demo_ppt_generation.py "Create a 5-slide product launch for an AI coding assistant"
```

可同时设置 `OPENROUTER_API_KEY` 与 `GEMINI_API_KEY`，实现「LLM 规划 + Gemini 出图 + ppt-generation 合成」的完整流程。

## Surprise Me Demo（LLM 选 skill + 实际产物）

用 [deer-flow surprise-me](https://github.com/bytedance/deer-flow/tree/main/skills/public/surprise-me) 测试 runtime 能否**自主决定**选用该 skill 并给出**实际可交付结果**：

- 本地已内置 `examples/workspace/skills/surprise-me/`（SKILL.md 与 deer-flow 一致）。
- **无 API Key**：用内置关键词检索（"surprise me" → surprise-me），再 `invoke` 执行，输出为供上层 agent 使用的完整 SKILL 说明 + 用户输入。
- **有 OpenRouter**：设置 `OPENROUTER_API_KEY` 后，（1）由 LLM 根据用户自然语言选出 skill_id 并 `invoke`；（2）若选中的是 surprise-me，再调用 LLM 按 SKILL 流程生成**单页 HTML 惊喜产物**，保存到 `examples/surprise_me_output/surprise_<timestamp>.html`，终端打印文件路径，可直接用浏览器打开查看实际结果。

```bash
pip install -e ".[demo]"
python examples/demo_surprise_me.py
python examples/demo_surprise_me.py "surprise me"
python examples/demo_surprise_me.py "给我来点有意思的"
# 设置 OPENROUTER_API_KEY 后：LLM 选 skill + 生成 HTML 产物
```

## 运行测试

```bash
pytest
```

从项目根目录执行，会使用 `src` 作为 `pythonpath`，测试目录为 `tests/`。

## 文档

- [design.md](design.md) — 架构与 v0.1～v1.0 设计说明
- [ARCHITECTURE.md](ARCHITECTURE.md) — 模块分层与 canonical model 简述
