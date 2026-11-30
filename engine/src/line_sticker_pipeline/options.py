"""Application options independent of orchestration and presentation."""
from dataclasses import dataclass
import os


def default_workers(cpu_count: int | None = None) -> int:
    """Parallel sheets for a new batch project: up to 4, leaving one CPU free.

    Measured on 10 real 8-sticker sheets with 8 logical CPUs: 1 worker 38.6 s,
    2 workers 21.9 s, 4 workers 14.2 s, 6 workers 13.2 s (2026-11-30).
    """
    cpus = os.cpu_count() if cpu_count is None else cpu_count
    return max(1, min(4, (cpus or 2) - 1))


@dataclass
class PipelineOptions:
    workers: int = 2
    recursive: bool = False
    package_when_valid_count: bool = True
    require_visual_qa_pass_for_package: bool = True
