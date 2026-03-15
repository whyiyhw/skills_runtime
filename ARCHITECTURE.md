# skills_runtime 架构简述

## 模块分层

```text
Agent / Host
  -> Skill Router
  -> Skill Runtime Core
  -> Workflow
  -> Installer（v1.0）
  -> Adapters
  -> Resource / Script Execution Layer
  -> Sandbox / Permission Hooks
  -> Workspace Layer
```

- **Registry**（`registry/`）：扫描 workspace/skills、解析 SKILL.md、维护 SkillCatalog（需 AdapterRegistry）。
- **Routing**（`routing/`）：基于用户输入与 skill metadata 选出候选/单个 skill。
- **Runtime Core**（`runtime/`）：加载 skill、解析路径、构造执行上下文、执行 reference/script。
- **Workflow**（`workflow/`）：多步链式执行、fallback、子 skill 调用（invoke）、StepOutput 传递。
- **Installer**（`installer/`，v1.0）：zip/git 安装（install_skill、ZipInstaller、GitInstaller）、RegistryClient、HttpRegistryClient。
- **Adapters**（`adapters/`）：DefaultSkillAdapter（目录型 skill）、HostAdapter（宿主上下文）；CodexHostAdapter 在 `adapters.codex_host`。
- **Sandbox**（`sandbox/`）：SandboxPolicy（timeout、max_output_bytes、env_whitelist、hooks）、PermissionHook、run_process。
- **Workspace**（`workspace/`）：WorkspaceManager 统一 workspace 根、skills 目录、AGENTS.md、TOOLS.md。

## Canonical Model

| 模型 | 含义 |
|------|------|
| **SkillRecord** | 已发现、未加载的 skill（id, name, root_dir, entrypoint, description, frontmatter） |
| **LoadedSkill** | 已加载的 skill（record + instructions + frontmatter + resolved_resources） |
| **ResourceRef** | 可加载资源引用（kind: reference/script/asset, rel_path, abs_path） |
| **ExecutionContext** | 单次执行的上下文（user_input, workspace_root, host_context, loaded_references, tool_outputs） |
| **ExecutionResult** | 统一执行结果（skill_id, success, output, error, logs: list[RuntimeEvent], route_explanation） |
| **RuntimeEvent** | 单次事件（phase, level, message, data, timestamp） |
| **RouteExplanation** | 路由解释（query, candidates, selected, reason） |
| **SkillCache** | mtime 缓存（get/put/invalidate），用于 parser/scanner |
| **StepOutput** | 单步输出（skill_id, skill_name, success, error, text, data, references_loaded, script_results, logs） |
| **ChainStep** | 链步骤定义（query, skill_id, input_override, fallback, max_fallback_candidates） |
| **ChainResult** | 链执行结果（steps: list[StepOutput], success, error, logs） |
| **RegistryEntry**（v1.0） |  registry 条目（name, version, description, install_url） |
| **SandboxPolicy** | 执行策略（timeout、max_output_bytes、env_whitelist、hooks） |
| **PermissionHook**（v1.0） | 执行前钩子（before_script_execute 等） |

## 主流程

1. Scan workspace skills → Build catalog  
2. Route user request → Select skill  
3. Load SKILL.md → Resolve resources → Build execution context  
4. Execute scripts/resources on demand  
5. Return structured result / emit events  

详见 [design.md](design.md)。
