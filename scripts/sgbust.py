import json
import subprocess
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True, kw_only=True)
class SolutionResult:
    blocks: int
    score: int
    solution: str
    steps: int


@dataclass(frozen=True, kw_only=True)
class SolveResult:
    elapsed: timedelta
    peak_memory_mb: int
    best_solution: SolutionResult | None


def run_sgbust_solve(sgbust_path: Path, grid_path: Path, args: Iterable[Any]) -> SolveResult:
    command = [str(sgbust_path), "solve", str(grid_path), "--json", *(str(arg) for arg in args)]

    process = subprocess.run(command, capture_output=True, text=True)

    if process.returncode != 0:
        raise RuntimeError(
            f"sgbust exited with exit code {process.returncode}. Command: {' '.join(command)}\n"
            f"STDOUT:\n{process.stdout}\nSTDERR:\n{process.stderr}"
        )

    try:
        result = json.loads(process.stdout)
        elapsed = timedelta(milliseconds=result["elapsedMs"])
        peak_memory_mb = result["peakMemoryMB"]
        if result["bestSolution"] is not None:
            best_solution = SolutionResult(
                blocks=result["bestSolution"]["blocks"],
                score=result["bestSolution"]["score"],
                solution=result["bestSolution"]["solution"],
                steps=result["bestSolution"]["steps"]
            )
        else:
            best_solution = None
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(
            f"Could not parse sgbust JSON output. Command: {' '.join(command)}\n"
            f"STDOUT:\n{process.stdout}\nSTDERR:\n{process.stderr}"
        ) from exc

    return SolveResult(
        elapsed=elapsed,
        peak_memory_mb=peak_memory_mb,
        best_solution=best_solution
    )
