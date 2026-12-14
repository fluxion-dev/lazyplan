"""Tree loading, filtering, folding, and selection restoration."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from textual.widgets import Static, Tree
from textual.widgets.tree import TreeNode

from .... import services
from ....core.entities import Milestone, Plan, PlanDraft, Task
from ....core.policies.planning import progress_counts
from ....services.stats import attention_reasons
from ..size import classes_for
from ..views.rows import RowSpec, draft_spec, row_text
from .expansion import ExpansionMixin
from .filtering import TreeFilter
from .lazy_branches import LazyBranchMixin
from .poll import PollMixin
from .reconcile import ReconcileMixin

if TYPE_CHECKING:
    from ..app import LazyplanApp
    from ..widgets.plan_tree import FoldTree


class TreeController(ExpansionMixin, LazyBranchMixin, ReconcileMixin, PollMixin):
    """Owns the plan tree model and the row cache."""

    def __init__(self, app: LazyplanApp) -> None:
        self.app = app
        self.filters = TreeFilter(app)
        self.rebuilds = 0
        self._reflow_pending = False
        self._poll_worker: Any = None
        self._flush_timer: Any = None
        self._pending_structural = False
        self._pending_note = ""
        self._last_sweep = 0.0
        self._by_plan: dict[int, list[tuple[Milestone, list[Task]]]] = {}
        self._tasks_by_milestone: dict[int, list[Task]] = {}
        self._milestone_plan: dict[int, int] = {}
        self._task_milestone: dict[int, int] = {}
        self._loaded: set[tuple[str, int]] = set()
        self._model_keys: set[tuple[str, int]] = set()
        self._visible_keys: set[tuple[str, int]] = set()
        self._progress: dict[tuple[str, int], tuple[int, int]] = {}
        self._source_stats: dict[tuple[str, int], tuple[int, int, int, int]] = {}
        self._drift_map: dict = {}
        self._attention: set[tuple[str, int]] = set()
        self._loading = False

    @staticmethod
    def node_key(node: TreeNode) -> tuple[str, int] | None:
        data = getattr(node, "data", None)
        if isinstance(data, dict) and "kind" in data and "id" in data:
            return (str(data["kind"]), int(data["id"]))
        return None

    def trees(self) -> tuple[Tree, Tree]:
        """The active and finished tree widgets, in reading order."""
        return (
            self.app.query_one("#tree", Tree),
            self.app.query_one("#tree-finished", Tree),
        )

    def drafts_tree(self) -> Tree:
        """The plan-drafts tree widget."""
        return self.app.query_one("#tree-drafts", Tree)

    def track(self, node: TreeNode) -> None:
        data = getattr(node, "data", None)
        if isinstance(data, dict) and "kind" in data and "id" in data:
            self.app.selected = (data["kind"], int(data["id"]))
            self.app.update_preview()
            self.app.metrics_controller.refresh()

    def fold_all(self) -> None:
        """Collapse every loaded row, or load and open every branch."""
        expandable = [key for key in self._visible_keys if self.has_model_children(key)]
        loaded = [key for key, node in self.app._row_nodes.items() if node.allow_expand]
        if not loaded and not expandable:
            self.app.notify("nothing to fold")
            return
        if expandable and all(key in self.app._expanded for key in expandable):
            for key in loaded:
                self.app._row_nodes[key].collapse()
            self.app._expanded.clear()
            self.app._collapsed.update(loaded)
            return
        self.expand_all()

    def fold_one(self) -> None:
        """Toggle the selected plan or milestone (z)."""
        if self.app.selected is None:
            self.app.notify("select a row first (z folds it)")
            return
        key = self.app.selected
        if not self.has_model_children(key):
            self.app.notify("nothing to fold here")
            return
        if key not in self.app._row_nodes:
            self.materialize_path(key)
        node = self.app._row_nodes.get(key)
        if node is None:
            return
        if key in self.app._expanded:
            node.collapse()
            self.app._expanded.discard(key)
            self.app._collapsed.add(key)
            return
        self.load_branch(node, key)
        node.expand()
        self.app._expanded.add(key)
        self.app._collapsed.discard(key)

    @staticmethod
    def progress_map(
        base: list[tuple[Plan, list[tuple[Milestone, list[Task]]]]],
    ) -> dict[tuple[str, int], tuple[int, int]]:
        """Task progress per plan and milestone from one unfiltered snapshot."""
        out: dict[tuple[str, int], tuple[int, int]] = {}
        for plan, milestones in base:
            all_tasks = [task for _, tasks in milestones for task in tasks]
            out[("plan", plan.id)] = progress_counts(all_tasks)
            for milestone, tasks in milestones:
                out[("milestone", milestone.id)] = progress_counts(tasks)
        return out

    def row_width(self, tree: Tree, depth: int) -> int:
        """Usable label width for a row at `depth`, excluding tree guides."""
        app = self.app
        base = tree.size.width or (
            max(20, app.size.width // 2)
            if not classes_for(app.size.width).narrow
            else max(20, app.size.width)
        )
        return max(10, base - 5 - depth)

    def request_reflow(self) -> None:
        """Schedule one reflow after the next layout pass."""
        if self._reflow_pending:
            return
        self._reflow_pending = True
        self.app.call_after_refresh(lambda: self.app.call_after_refresh(self._run_reflow))

    def _run_reflow(self) -> None:
        self._reflow_pending = False
        if self.app._mounted:
            self.reflow()

    def reflow(self) -> None:
        """Rewrite existing rows at the current tree width without reloading."""
        app = self.app
        trees = self.trees()
        tree = trees[0]
        drafts = self.drafts_tree()
        if not app._row_specs:
            return
        for key, spec in app._row_specs.items():
            target = drafts if key[0] == "draft" else tree
            text = self.render_row(key, spec, target)
            node = app._row_nodes.get(key)
            if node is not None:
                node.set_label(row_text(text))
        for widget in trees:
            cast("FoldTree", widget).reflow()
        cast("FoldTree", drafts).reflow()

    def refresh_drafts(self) -> None:
        """Reconcile the draft panel with the database."""
        app = self.app
        drafts = [
            draft for draft in services.drafts.list_drafts(app.store) if draft.status != "promoted"
        ]
        counts = services.drafts.annotation_counts_map(app.store)
        tree = self.drafts_tree()
        self.reconcile_children(tree.root, tree, self.desired_drafts(drafts, counts))
        if not tree.root.is_expanded:
            tree.root.expand()
        tree.display = bool(drafts)
        app.query_one("#tree-drafts-empty", Static).display = not drafts

    def desired_drafts(
        self,
        drafts: list[PlanDraft],
        counts: dict[int, tuple[int, int]],
    ) -> list[tuple[tuple[str, int], RowSpec, bool]]:
        """Row specs for the draft panel, in creation order."""
        return [
            (
                ("draft", draft.id),
                draft_spec(draft, *counts.get(draft.id, (0, 0))),
                False,
            )
            for draft in drafts
        ]

    def show_empty(self, active_empty: bool, finished_empty: bool) -> None:
        """Hide a panel with no rows; keep the plan queue's empty state."""
        active_tree, finished_tree = self.trees()
        app = self.app
        active_tree.display = not active_empty
        finished_tree.display = not finished_empty
        app.query_one("#tree-empty", Static).display = active_empty
        app.query_one("#tree-finished-empty", Static).display = finished_empty
        flipped = active_tree.display or finished_tree.display
        if not flipped:
            drafts = self.drafts_tree()
            if drafts.display and not drafts.has_focus:
                drafts.focus()
            return
        if len(app.screen_stack) > 1:
            return
        if not any(tree.has_focus for tree in (active_tree, finished_tree)):
            target = finished_tree if active_empty else active_tree
            if target.display:
                target.focus()

    def _attention_keys(
        self,
        base: list[tuple[Plan, list[tuple[Milestone, list[Task]]]]],
        reasons: dict[int, list[str]],
        questions: dict | None = None,
    ) -> set[tuple[str, int]]:
        """Task attention, including blocked, rolled up to milestones and plans."""
        keys: set[tuple[str, int]] = {
            ("task", task_id) for task_id, found in reasons.items() if found
        }
        if questions is None:
            questions = self.app.store.questions_map()
        for plan, milestones in base:
            plan_hot = self._drift_map.get(plan.id, 0) > 0
            if any(question.status == "open" for question in questions.get(plan.id, [])):
                plan_hot = True
            for milestone, tasks in milestones:
                hot = any(task.id in reasons for task in tasks)
                if self._source_stats.get(("milestone", milestone.id), (0, 0, 0, 0))[2]:
                    hot = True
                if hot:
                    keys.add(("milestone", milestone.id))
                    plan_hot = True
            if self._source_stats.get(("plan", plan.id), (0, 0, 0, 0))[2]:
                plan_hot = True
            if plan_hot:
                keys.add(("plan", plan.id))
        for key, stats in self._source_stats.items():
            if stats[2]:
                keys.add(key)
        return keys

    def refresh_all(self, note: str = "") -> None:
        app = self.app
        self.rebuilds += 1
        active_tree, finished_tree = self.trees()
        app._refreshing = True
        try:
            prev_selected = app.selected
            view = self.capture_view()
            store = app.store
            with store.transaction():
                source = services.activity_source(store)
                base = services.tree(
                    store,
                    status=None,
                    finished="show",
                    archived="hide",
                    plan_mode="all",
                    source=source,
                )
                active, finished = self.filters.panels(base)
                visible = active + finished
                forge = store.forge_links_map()
                forge_counts = {
                    key: (len(items), sum(1 for item in items if item.stale))
                    for key, items in forge.items()
                }
                self._source_stats = self.filters.source_stats(
                    visible, store.vcs_counts_map(), forge_counts, store.repos_map()
                )
                self._drift_map = store.drift_counts()
                questions = store.questions_map()
                task_rows = [
                    task for _, milestones in base for _, tasks in milestones for task in tasks
                ]
                reasons = attention_reasons(
                    store,
                    tasks=task_rows,
                    claims=store.claims_map(),
                    forge=forge,
                    open_criteria=store.open_task_criteria_ids(),
                    events=source.events,
                )
            self._prepare_model(base)
            self._visible_keys = set()
            for plan, milestones in visible:
                self._visible_keys.add(("plan", plan.id))
                for milestone, tasks in milestones:
                    self._visible_keys.add(("milestone", milestone.id))
                    self._visible_keys.update(("task", task.id) for task in tasks)
            self._attention = self._attention_keys(base, reasons, questions)
            changed = self.reconcile_children(
                active_tree.root, active_tree, self.desired_plans(active)
            )
            changed |= self.reconcile_children(
                finished_tree.root, finished_tree, self.desired_plans(finished, review=True)
            )
            self.refresh_drafts()
            filtering = bool(app.filter_text.strip())
            if filtering:
                self.build_all_children()
            changed |= self.reconcile_branches()
            if not active_tree.root.is_expanded:
                active_tree.root.expand()
            if not finished_tree.root.is_expanded:
                finished_tree.root.expand()
            self.sync_filter_snapshot(filtering)
            self.apply_expansion(self.reveal_keys() if filtering else None)
            self.show_empty(not active, not finished)
            app.health_controller.refresh_hints()
            self.restore_view(view, prev_selected)
            app.metrics_controller.refresh()
            selected = app.selected
            force = selected != prev_selected or (selected is not None and selected in changed)
            app.update_preview(force=force)
        finally:
            app._refreshing = False

    def _prepare_model(self, base: list[tuple[Plan, list[tuple[Milestone, list[Task]]]]]) -> None:
        """Index the model once so expansion never re-reads the database."""
        self._by_plan = {plan.id: milestones for plan, milestones in base}
        self._tasks_by_milestone = {
            milestone.id: tasks for _, milestones in base for milestone, tasks in milestones
        }
        self._milestone_plan = {
            milestone.id: plan.id for plan, milestones in base for milestone, _tasks in milestones
        }
        self._task_milestone = {
            task.id: milestone.id
            for _, milestones in base
            for milestone, tasks in milestones
            for task in tasks
        }
        self._progress = self.progress_map(base)
        self._model_keys = set()
        for plan, milestones in base:
            self._model_keys.add(("plan", plan.id))
            for milestone, tasks in milestones:
                self._model_keys.add(("milestone", milestone.id))
                self._model_keys.update(("task", task.id) for task in tasks)

    def render_row(self, key: tuple[str, int], spec: RowSpec, tree: Tree) -> str:
        """Render and cache one row at the current tree width."""
        text = spec.markup(self.row_width(tree, spec.depth))
        self.app._row_labels[key] = text
        return text
