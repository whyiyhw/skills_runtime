from pathlib import Path
from typing import TYPE_CHECKING

from skills_runtime.exceptions import AdapterError, InstallError, SkillParseError
from skills_runtime.models.skill import SkillRecord
from skills_runtime.models.execution import (
    ExecutionContext,
    ExecutionResult,
    RouteExplanation,
)
from skills_runtime.registry.catalog import SkillCatalog
from skills_runtime.routing.router import SkillRouter
from skills_runtime.runtime.context_builder import build_skill_context
from skills_runtime.runtime.event_logger import RuntimeEventLogger
from skills_runtime.runtime.loader import load_skill

if TYPE_CHECKING:
    from skills_runtime.adapters.base import SkillBundleAdapter
    from skills_runtime.adapters.host_base import HostAdapter
    from skills_runtime.adapters.registry import AdapterRegistry
    from skills_runtime.installer.registry_client import RegistryClient
    from skills_runtime.workflow.models import ChainResult, ChainStep, StepOutput


class SkillsRuntime:
    def __init__(
        self,
        workspace_root: Path,
        host_adapter: "HostAdapter | None" = None,
        bundle_adapters: "list[SkillBundleAdapter] | None" = None,
    ):
        self.workspace_root = Path(workspace_root)
        self.host_adapter = host_adapter

        if bundle_adapters is not None:
            from skills_runtime.adapters.registry import AdapterRegistry

            self._adapter_registry = AdapterRegistry(adapters=bundle_adapters)
        else:
            from skills_runtime.adapters.registry import AdapterRegistry

            self._adapter_registry = AdapterRegistry()

        from skills_runtime.registry.cache import SkillCache

        self._skill_cache = SkillCache()
        self.catalog = SkillCatalog(
            self.workspace_root / "skills",
            adapter_registry=self._adapter_registry,
            skill_cache=self._skill_cache,
        )
        self.router = SkillRouter()

    def refresh(self) -> None:
        self.catalog.refresh()

    def handle(self, user_input: str) -> ExecutionResult:
        event_logger = RuntimeEventLogger()

        skills = self.catalog.list()
        selected, explanation = self.router.route(user_input, skills)

        event_logger.log(
            "route",
            "info",
            "Routing complete",
            query=user_input,
            candidates_count=len(explanation.candidates),
            selected=explanation.selected,
            reason=explanation.reason,
        )

        if not selected:
            return ExecutionResult(
                skill_id="",
                success=True,
                output=None,
                logs=event_logger.events(),
                route_explanation=explanation,
            )

        try:
            adapter = self._adapter_registry.detect(selected.root_dir)
            if adapter is not None:
                loaded = adapter.load_skill(selected)
            else:
                loaded = load_skill(selected)
        except (SkillParseError, AdapterError) as e:
            event_logger.log("load", "error", "Failed to load skill", error=str(e))
            return ExecutionResult(
                skill_id=selected.id,
                success=False,
                error=str(e),
                logs=event_logger.events(),
                route_explanation=explanation,
                skill_name=selected.name,
            )
        except Exception as e:
            event_logger.log("load", "error", "Failed to load skill", error=str(e))
            return ExecutionResult(
                skill_id=selected.id,
                success=False,
                error=str(e),
                logs=event_logger.events(),
                route_explanation=explanation,
                skill_name=selected.name,
            )

        event_logger.log(
            "load",
            "info",
            "Skill loaded",
            skill_id=selected.id,
            skill_name=loaded.record.name,
        )

        host_context = {}
        if self.host_adapter is not None:
            host_context = self.host_adapter.get_runtime_context()

        exec_ctx = ExecutionContext(
            user_input=user_input,
            workspace_root=str(self.workspace_root),
            host_context=host_context,
        )

        context = build_skill_context(loaded, exec_ctx)

        return ExecutionResult(
            skill_id=selected.id,
            success=True,
            output=context,
            logs=event_logger.events(),
            route_explanation=explanation,
            skill_name=loaded.record.name,
        )

    def handle_chain(self, steps: list["ChainStep"]) -> "ChainResult":
        """Execute a sequence of steps; each step receives previous step outputs."""
        from skills_runtime.workflow.chain import ChainExecutor
        from skills_runtime.workflow.models import ChainResult, ChainStep

        executor = ChainExecutor(self)
        return executor.run(steps)

    def invoke(
        self,
        skill_id_or_query: str,
        input: str = "",
        *,
        depth: int = 0,
        max_depth: int = 5,
    ) -> "StepOutput":
        """Invoke a single skill by id or query; returns StepOutput. Enforces max_depth."""
        from skills_runtime.workflow.step_executor import invoke_sub_skill

        return invoke_sub_skill(
            self,
            skill_id_or_query,
            input_text=input,
            previous_outputs=None,
            event_logger=None,
            depth=depth,
            max_depth=max_depth,
        )

    def install(
        self,
        source: str,
        name: str | None = None,
        *,
        subpath: str | None = None,
    ) -> SkillRecord:
        """Install a skill from zip path/URL or git URL.
        For git, use subpath to install a subfolder (e.g. 'skills/public/ppt-generation').
        Returns the new SkillRecord."""
        from skills_runtime.installer import install_skill

        skills_root = self.workspace_root / "skills"
        skill_root = install_skill(source, skills_root, name=name, subpath=subpath)
        self.refresh()
        for record in self.catalog.list():
            if record.root_dir.resolve() == skill_root.resolve():
                return record
        raise InstallError("Installed skill was not found in catalog after refresh")

    def install_from_registry(
        self,
        name: str,
        version: str | None = None,
        registry: "RegistryClient | None" = None,
    ) -> SkillRecord:
        """Install a skill by name (and optional version) from a registry."""
        from skills_runtime.installer.registry_client import RegistryClient
        from skills_runtime.installer.http_registry import HttpRegistryClient

        if registry is None:
            registry = HttpRegistryClient("https://registry.example.com")
        entry = registry.get(name, version)
        if entry is None:
            raise InstallError(f"Skill not found in registry: {name}")
        return self.install(entry.install_url, name=entry.name)
