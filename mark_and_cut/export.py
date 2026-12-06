"""导出的计划与执行。`plan` 是纯函数，`run` 只碰 media。"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

from .markers import Kind, Marker
from .media import Media, MediaError
from .naming import Naming
from .recordings import Recording, find


@dataclass(frozen=True)
class Job:
    """一次导出：从哪个视频的哪一段，写到哪个文件。"""

    marker: Marker
    source: Recording
    begin: float
    end: float
    target: Path


@dataclass(frozen=True)
class Plan:
    """一次导出要做的事。"""

    jobs: tuple[Job, ...]
    already_done: tuple[Marker, ...]
    unmatched: tuple[Marker, ...]
    malformed: tuple[str, ...]


@dataclass(frozen=True)
class Result:
    """执行结果。"""

    done: tuple[str, ...]
    failed: tuple[tuple[Job, str], ...]

    def failures(self) -> int:
        return len(self.failed)


def plan(
    markers: Sequence[Marker],
    malformed: Sequence[str],
    recordings: Sequence[Recording],
    naming: Naming,
    existing: Collection[str],
    album: Path,
    clip_seconds: float,
) -> Plan:
    """算出要导出什么。不读盘、不打印。"""
    taken = set(existing)
    jobs: list[Job] = []
    done: list[Marker] = []
    unmatched: list[Marker] = []

    for marker in markers:
        name = marker.file_name(naming)
        if name in taken:
            done.append(marker)
            continue

        source = find(recordings, marker.at)
        if source is None:
            unmatched.append(marker)
            continue

        offset = (marker.at - source.start).total_seconds()
        jobs.append(
            Job(
                marker=marker,
                source=source,
                begin=max(offset - clip_seconds, 0.0),
                end=offset,
                target=album / name,
            )
        )
        taken.add(name)

    return Plan(tuple(jobs), tuple(done), tuple(unmatched), tuple(malformed))


def run(job_plan: Plan, media: Media) -> Result:
    """执行计划。单个失败不影响其他。"""
    done: list[str] = []
    failed: list[tuple[Job, str]] = []

    for job in job_plan.jobs:
        try:
            if job.marker.kind is Kind.PIC:
                media.frame_at(job.source.path, job.end, job.target)
            else:
                media.clip(job.source.path, job.begin, job.end, job.target)
        except MediaError as error:
            job.target.unlink(missing_ok=True)
            failed.append((job, str(error)))
            continue
        done.append(job.target.name)

    return Result(tuple(done), tuple(failed))


def leftovers(job_plan: Plan, result: Result) -> list[Marker]:
    """导出后还要留在标记文件里的条目：找不到源视频的，和失败的。"""
    kept = [job.marker for job, _reason in result.failed]
    kept.extend(job_plan.unmatched)
    kept.sort(key=lambda marker: marker.at)
    return kept
