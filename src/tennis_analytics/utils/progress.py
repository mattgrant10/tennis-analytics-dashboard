from __future__ import annotations

from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)


class PipelineProgress:
    def __init__(self, total: int, description: str, enabled: bool = True) -> None:
        self.total = total
        self.description = description
        self.enabled = enabled
        self.current = 0
        self._progress: Progress | None = None
        self._task_id: int | None = None

    def __enter__(self) -> "PipelineProgress":
        if self.enabled:
            self._progress = Progress(
                SpinnerColumn(),
                TextColumn("[bold blue]{task.description}"),
                BarColumn(bar_width=None),
                TextColumn("{task.completed}/{task.total}"),
                TimeElapsedColumn(),
                TimeRemainingColumn(),
                transient=False,
            )
            self._progress.__enter__()
            self._task_id = self._progress.add_task(self.description, total=self.total)
        return self

    def step(self, description: str) -> None:
        self.current += 1
        if self.enabled and self._progress is not None and self._task_id is not None:
            self._progress.update(self._task_id, description=description, advance=1)

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.enabled and self._progress is not None:
            if self._task_id is not None and self.current < self.total:
                self._progress.update(self._task_id, completed=self.total)
            self._progress.__exit__(exc_type, exc_val, exc_tb)