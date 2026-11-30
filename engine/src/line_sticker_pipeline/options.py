"""Application options independent of orchestration and presentation."""
from dataclasses import dataclass


@dataclass
class PipelineOptions:
    workers: int = 2
    recursive: bool = False
    package_when_valid_count: bool = True
    require_visual_qa_pass_for_package: bool = True
