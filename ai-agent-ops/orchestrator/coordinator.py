from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from agents.base import AgentResult

from .registry import Registry


class Coordinator:
    """Run a workflow of steps.

    A step is one of:

    1. SEQUENTIAL:
        { agent: <name>, task: <template>, context?: <template>, as?: <key> }

    2. PARALLEL (map-reduce):
        { parallel: [<step>, <step>, ...], as?: <key> }
        Each inner step runs concurrently; outputs are joined with ``---`` as
        separator and stored under ``as``.

    3. CONDITIONAL:
        { if: <python expression over context vars>, then: <step>, else?: <step> }
        The expression evaluates against the current context store.
    """

    def __init__(self, registry: Registry, max_workers: int = 4):
        self.registry = registry
        self.max_workers = max_workers

    def run_workflow(self, name: str, inputs: dict[str, str] | None = None) -> list[AgentResult]:
        workflow = self.registry.get_workflow(name)
        context_store: dict[str, str] = dict(inputs or {})
        results: list[AgentResult] = []

        for step in workflow.get("steps", []):
            self._run_step(step, context_store, results)

        return results

    def run_agent(self, name: str, task: str, context: str | None = None) -> AgentResult:
        agent = self.registry.get_agent(name)
        return agent.run(task, context=context)

    # ------------------------------------------------------------------ step

    def _run_step(self, step: dict, ctx: dict[str, str], results: list[AgentResult]) -> None:
        if "if" in step:
            self._run_conditional(step, ctx, results)
            return
        if "parallel" in step:
            self._run_parallel(step, ctx, results)
            return
        self._run_sequential(step, ctx, results)

    def _run_sequential(self, step: dict, ctx: dict[str, str], results: list[AgentResult]) -> None:
        agent = self.registry.get_agent(step["agent"])
        task = step["task"].format(**ctx)
        context = step.get("context")
        if context:
            context = context.format(**ctx)
        result = agent.run(task, context=context)
        results.append(result)
        if step.get("as"):
            ctx[step["as"]] = result.output

    def _run_parallel(self, step: dict, ctx: dict[str, str], results: list[AgentResult]) -> None:
        inner_steps = step["parallel"]
        outputs: dict[int, AgentResult] = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as ex:
            futures = {ex.submit(self._execute_one, s, ctx): i for i, s in enumerate(inner_steps)}
            for fut in as_completed(futures):
                idx = futures[fut]
                outputs[idx] = fut.result()

        joined_parts: list[str] = []
        for i in sorted(outputs):
            r = outputs[i]
            results.append(r)
            joined_parts.append(f"[{r.agent_name}]\n{r.output}")

        if step.get("as"):
            ctx[step["as"]] = "\n\n---\n\n".join(joined_parts)

    def _run_conditional(self, step: dict, ctx: dict[str, str], results: list[AgentResult]) -> None:
        expr = step["if"]
        try:
            truthy = bool(eval(expr, {"__builtins__": {}}, dict(ctx)))
        except Exception:
            truthy = False
        branch = step.get("then") if truthy else step.get("else")
        if branch:
            self._run_step(branch, ctx, results)

    def _execute_one(self, step: dict, ctx: dict[str, str]) -> AgentResult:
        """Execute a single step (sequential only) — for use inside parallel."""
        agent = self.registry.get_agent(step["agent"])
        task = step["task"].format(**ctx)
        context = step.get("context")
        if context:
            context = context.format(**ctx)
        return agent.run(task, context=context)
