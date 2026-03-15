"""
Demo: 用 LLM 决定是否选用 surprise-me skill，并执行得到有效回复与实际产物。

- 从 examples/workspace 加载 skills（含 surprise-me、demo-skill 等）
- 用户输入如 "surprise me" / "给我来点惊喜" / "something interesting"
- 通过 OpenRouter 调用 LLM 做 skill 选择（见 prompts_skill_select.txt）
- 若选中 surprise-me，则 rt.invoke 执行，再调用 LLM 生成可交付的惊喜产物（单页 HTML），保存到 examples/surprise_me_output/
- 输出 StepOutput、route 解释，以及实际生成的文件路径

运行（需 OPENROUTER_API_KEY 才有实际产物）:
  python examples/demo_surprise_me.py
  python examples/demo_surprise_me.py "surprise me"
  python examples/demo_surprise_me.py "给我来点有意思的"
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

# 确保能 import skills_runtime 和 examples 下的 llm_openrouter
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "examples") not in sys.path:
    sys.path.insert(0, str(ROOT / "examples"))

from skills_runtime import SkillsRuntime
from skills_runtime.adapters import DefaultSkillAdapter
from skills_runtime.models.skill import SkillRecord


def load_prompt_template() -> str:
    p = Path(__file__).resolve().parent / "prompts_skill_select.txt"
    return p.read_text(encoding="utf-8")


def build_skill_list(skills: list[SkillRecord]) -> str:
    lines = []
    for s in skills:
        desc = (s.description or "(no description)").replace("\n", " ")
        lines.append(f"- id: {s.id}\n  name: {s.name}\n  description: {desc}")
    return "\n".join(lines)


def llm_select_skill(user_message: str, skills: list[SkillRecord]) -> tuple[str | None, str]:
    """用 OpenRouter LLM 从 skills 中选出最合适的 skill_id；返回 (skill_id, reason)。无 API key 时用内置 retrieve 模拟选一个。"""
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        # 无 API key：用内置检索选最高分 skill，模拟“LLM 决定”
        from skills_runtime.routing.retrieve import retrieve_skills
        candidates = retrieve_skills(user_message, skills, top_k=1)
        if not candidates:
            return None, "no_match (no OPENROUTER_API_KEY, used built-in retrieve)"
        c = candidates[0]
        return c.skill_id, f"built-in retrieve: {c.matched_tokens} (set OPENROUTER_API_KEY for LLM selection)"

    try:
        from llm_openrouter import chat
    except ImportError:
        return None, "llm_openrouter not available (run from examples or set PYTHONPATH)"

    template = load_prompt_template()
    skill_list = build_skill_list(skills)
    prompt = template.replace("{{SKILL_LIST}}", skill_list).replace(
        "{{USER_MESSAGE}}", user_message
    )
    messages = [{"role": "user", "content": prompt}]
    response = chat(messages, temperature=0.1).strip()

    # 解析 JSON（允许被 markdown 包裹）
    json_str = response
    m = re.search(r"\{[^{}]*\"skill_id\"[^{}]*\}", response, re.DOTALL)
    if m:
        json_str = m.group(0)
    try:
        data = json.loads(json_str)
        skill_id = data.get("skill_id")
        reason = data.get("reason") or ""
        if skill_id is None or (isinstance(skill_id, str) and skill_id.lower() in ("null", "none", "")):
            return None, reason
        # 允许 LLM 返回 name 而非 id（catalog.get 只认 id）
        id_set = {s.id for s in skills}
        if isinstance(skill_id, str) and skill_id not in id_set:
            for s in skills:
                if s.name and s.name.lower() == skill_id.lower().strip():
                    skill_id = s.id
                    break
        return skill_id, reason
    except json.JSONDecodeError:
        return None, f"LLM response not valid JSON: {response[:200]}"


def _extract_html_from_llm_response(raw: str) -> str:
    """从 LLM 输出中提取完整 HTML（允许被 ```html ... ``` 包裹）。"""
    raw = raw.strip()
    # 去掉 markdown 代码块
    m = re.search(r"```(?:html)?\s*\n?(.*?)```", raw, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    if "<!DOCTYPE" in raw or "<html" in raw:
        start = raw.find("<!DOCTYPE") if "<!DOCTYPE" in raw else raw.find("<html")
        end = raw.rfind("</html>")
        if end != -1:
            end += len("</html>")
        return raw[start:end] if end != -1 else raw[start:]
    return raw


def produce_surprise_artifact(skill_context: str, out_dir: Path) -> Path | None:
    """根据 surprise-me 的上下文调用 LLM 生成单页 HTML，保存到 out_dir，返回文件路径。"""
    if not os.environ.get("OPENROUTER_API_KEY"):
        return None
    try:
        from llm_openrouter import chat
    except ImportError:
        return None
    prompt_path = Path(__file__).resolve().parent / "prompts_surprise_artifact.txt"
    prompt = prompt_path.read_text(encoding="utf-8").replace("{{CONTEXT}}", skill_context)
    messages = [{"role": "user", "content": prompt}]
    response = chat(messages, temperature=0.7)
    html = _extract_html_from_llm_response(response)
    if not html.strip():
        return None
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"surprise_{int(time.time())}.html"
    out_path.write_text(html, encoding="utf-8")
    return out_path


def main() -> None:
    user_input = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else "surprise me"
    workspace = ROOT / "examples" / "workspace"
    rt = SkillsRuntime(workspace, bundle_adapters=[DefaultSkillAdapter()])
    rt.refresh()

    skills = rt.catalog.list()
    if not skills:
        print("No skills in catalog. Exiting.")
        return

    print("Available skills:", [s.name for s in skills])
    print("User input:", repr(user_input))
    print()

    # 1) LLM 选择 skill
    selected_id, reason = llm_select_skill(user_input, skills)
    print(f"LLM selection: skill_id={selected_id!r}, reason={reason!r}")

    if not selected_id:
        print("No skill selected. Fallback: rt.handle(user_input)")
        result = rt.handle(user_input)
        print("Fallback route result:", result.skill_id or "(none)", result.route_explanation)
        return

    # 2) 用 invoke 执行选中的 skill
    try:
        step_out = rt.invoke(selected_id, input=user_input)
        print()
        print("--- Step output ---")
        print("skill_id:", step_out.skill_id)
        print("skill_name:", step_out.skill_name)
        print("text:", (step_out.text or "")[:800] + ("..." if len(step_out.text or "") > 800 else ""))
        if step_out.data:
            print("data keys:", list(step_out.data.keys()))
        print("--- Done ---")

        # 3) 若选中的是 surprise-me 且配有 API Key，生成实际惊喜产物（单页 HTML）
        if step_out.skill_name == "surprise-me" and step_out.text and os.environ.get("OPENROUTER_API_KEY"):
            out_dir = Path(__file__).resolve().parent / "surprise_me_output"
            print()
            print("Generating surprise artifact (LLM)...")
            artifact_path = produce_surprise_artifact(step_out.text, out_dir)
            if artifact_path:
                print("I made you something ✨")
                print("Artifact saved:", artifact_path.resolve())
                print("Open in browser:", f"file:///{artifact_path.resolve().as_posix()}")
            else:
                print("Artifact generation skipped or failed (check OPENROUTER_API_KEY and llm_openrouter).")
    except Exception as e:
        print("Invoke error:", e)
        raise


if __name__ == "__main__":
    main()
