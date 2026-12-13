# /// script
# requires-python = ">=3.15"
# dependencies = [
#     "matplotlib>=3.11.2",
#     "openpyxl>=3.1.5",
# ]
# ///
from __future__ import annotations

import argparse
import csv
import importlib.util
import re
from dataclasses import dataclass
from glob import glob
from itertools import product
from pathlib import Path
import traceback
from typing import Iterable, Iterator, List, Optional, Sequence, Tuple

lazy import matplotlib.pyplot as plt
lazy from openpyxl import Workbook
lazy from openpyxl.worksheet.table import Table, TableStyleInfo

from sgbust import SolveResult, run_sgbust_solve


@dataclass(frozen=True)
class ParameterSet:
    label: str
    name_format: str
    args: Tuple[object, ...]
    sweep_args: dict[str, Sequence[int]]
    connect_by: str


@dataclass(frozen=True)
class ParameterCombination:
    name: str
    args: Tuple[object, ...]
    parameter_set: ParameterSet
    sweep_indices: Tuple[int, ...]


@dataclass
class AggregatedMetrics:
    combination: ParameterCombination
    avg_elapsed_seconds: float
    avg_best_score: float
    avg_best_blocks: float
    avg_peak_memory_mb: Optional[float]
    runs: int


def generate_parameter_combinations(
    parameter_sets: Iterable[ParameterSet]
) -> Iterator[ParameterCombination]:
    for parameter_set in parameter_sets:
        sweep_args = parameter_set.sweep_args
        if parameter_set.connect_by not in sweep_args:
            raise ValueError(f"Unknown connection dimension for {parameter_set.label}: {parameter_set.connect_by}")

        for indices in product(*(range(len(values)) for values in sweep_args.values())):
            values = {key: choices[index] for (key, choices), index in zip(sweep_args.items(), indices)}
            sweep_args_values = tuple(arg for key, value in values.items() for arg in (f"--{key}", value))
            yield ParameterCombination(
                name=parameter_set.name_format.format_map(values),
                args=(*sweep_args_values, *parameter_set.args),               
                parameter_set=parameter_set,
                sweep_indices=indices,
            )


def load_module(path: Path):
    resolved_path = path.resolve()

    spec = importlib.util.spec_from_file_location("params", resolved_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load parameter file: {resolved_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def group_plot_lines(
    results: Sequence[AggregatedMetrics],
) -> dict[str, dict[Tuple[int, ...], List[Tuple[int, AggregatedMetrics]]]]:
    groups: dict[str, dict[Tuple[int, ...], List[Tuple[int, AggregatedMetrics]]]] = {}
    for metrics in results:
        combination = metrics.combination
        parameter_set = combination.parameter_set
        dimension = tuple(parameter_set.sweep_args).index(parameter_set.connect_by)
        indices = combination.sweep_indices
        fixed_indices = indices[:dimension] + indices[dimension + 1:]
        lines = groups.setdefault(parameter_set.label, {})
        lines.setdefault(fixed_indices, []).append((indices[dimension], metrics))
    return groups


def natural_sort_key(path: str) -> Tuple[List[str | int], str]:
    parts = re.split(r"([0-9]+)", path)
    # Compare text and numbers in their original order.
    return [int(part) if index % 2 else part for index, part in enumerate(parts)], path


def collect_grids(paths_or_patterns: Sequence[str]) -> List[Path]:
    grids: List[Path] = []
    for path_or_pattern in paths_or_patterns:
        path = Path(path_or_pattern)
        if path.is_file():
            grids.append(path.resolve())
        else:
            matches = [Path(match) for match in sorted(glob(path_or_pattern, recursive=True), key=natural_sort_key)]
            files = [match.resolve() for match in matches if match.is_file()]
            grids.extend(files)
    return grids


def run_solver(
    sgbust_path: Path,
    grid_path: Path,
    combination: ParameterCombination,
) -> SolveResult:
    print(f"Running {combination.name} on {grid_path.name}...")
    return run_sgbust_solve(sgbust_path, grid_path, combination.args)


def aggregate_metrics(
    run_metrics: Iterable[SolveResult], 
    combination: ParameterCombination
) -> AggregatedMetrics:
    elapsed_values = [metrics.elapsed.total_seconds() for metrics in run_metrics]
    if not elapsed_values:
        raise ValueError(f"No elapsed time values recorded for {combination.name}")

    score_values = [metrics.best_solution.score for metrics in run_metrics if metrics.best_solution is not None]
    if not score_values:
        raise ValueError(f"No solution scores recorded for {combination.name}")

    blocks_values = [metrics.best_solution.blocks for metrics in run_metrics if metrics.best_solution is not None]
    if not blocks_values:
        raise ValueError(f"No solution block counts recorded for {combination.name}")

    memory_values = [
        metrics.peak_memory_mb for metrics in run_metrics if metrics.peak_memory_mb is not None
    ]

    avg_elapsed = sum(elapsed_values) / len(elapsed_values)
    avg_score = sum(score_values) / len(score_values)
    avg_blocks = sum(blocks_values) / len(blocks_values)
    avg_memory = (
        sum(memory_values) / len(memory_values) if memory_values else None
    )

    return AggregatedMetrics(
        combination=combination,
        avg_elapsed_seconds=avg_elapsed,
        avg_best_score=avg_score,
        avg_best_blocks=avg_blocks,
        avg_peak_memory_mb=avg_memory,
        runs=len(elapsed_values),
    )


RESULT_COLUMNS = (
    "series",
    "args",
    "avg_elapsed_seconds",
    "avg_best_score",
    "avg_best_blocks",
    "avg_peak_memory_mb",
    "runs",
)


def result_row(metrics: AggregatedMetrics) -> dict[str, str | float | int | None]:
    return {
        "series": metrics.combination.name,
        "args": ' '.join(str(arg) for arg in metrics.combination.args),
        "avg_elapsed_seconds": metrics.avg_elapsed_seconds,
        "avg_best_score": metrics.avg_best_score,
        "avg_best_blocks": metrics.avg_best_blocks,
        "avg_peak_memory_mb": metrics.avg_peak_memory_mb,
        "runs": metrics.runs,
    }


def write_results_csv(results: Sequence[AggregatedMetrics], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    with destination.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=RESULT_COLUMNS)
        writer.writeheader()
        for metrics in results:
            writer.writerow(result_row(metrics)) # pyright: ignore[reportArgumentType]


def write_results_xlsx(results: Sequence[AggregatedMetrics], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    workbook = Workbook()
    worksheet = workbook.active
    assert worksheet is not None
    worksheet.title = "sgbust batch evaluation"
    worksheet.append(RESULT_COLUMNS)
    for metrics in results:
        row = result_row(metrics)
        worksheet.append([row[column] for column in RESULT_COLUMNS])
        # Preserve series names and arguments as text even if they start with '='.
        for cell in worksheet[worksheet.max_row][:2]:
            cell.data_type = "s"

    table = Table(displayName="ResultsTable", ref=f"A1:G{worksheet.max_row}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    worksheet.add_table(table)
    workbook.save(destination)


def plot_results(
    results: Sequence[AggregatedMetrics],
    figure_path: Optional[Path],
    show_plot: bool,
) -> None:
    if not results:
        print("No results to plot.")
        return

    fig, axes = plt.subplots(2, 2, figsize=(16, 8))
    ((ax_time_score, ax_memory_score), (ax_time_blocks, ax_memory_blocks)) = axes

    colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
    line_styles = ("-", "--", "-.", ":")
    for set_index, (label, lines) in enumerate(group_plot_lines(results).items()):
        color = colors[set_index % len(colors)]
        for line_index, points in enumerate(lines.values()):
            points.sort(key=lambda point: point[0])
            times = []
            memory = []
            scores = []
            blocks = []
            previous_index = points[0][0] - 1
            for index, metrics in points:
                if index > previous_index + 1:
                    # Leave a gap when an intermediate sweep result is absent.
                    times.append(float("nan"))
                    memory.append(float("nan"))
                    scores.append(float("nan"))
                    blocks.append(float("nan"))
                times.append(max(metrics.avg_elapsed_seconds, 1e-6))
                memory.append(metrics.avg_peak_memory_mb)
                scores.append(metrics.avg_best_score)
                blocks.append(metrics.avg_best_blocks)
                previous_index = index

            style = dict(color=color, marker="o", linestyle=line_styles[line_index % len(line_styles)])
            ax_time_score.plot(times, scores, label=label if line_index == 0 else None, **style)
            ax_memory_score.plot(memory, scores, **style)
            ax_time_blocks.plot(times, blocks, label=label if line_index == 0 else None, **style)
            ax_memory_blocks.plot(memory, blocks, **style)

    ax_time_score.set_xscale("log")
    ax_time_score.set_xlabel("Elapsed time (seconds, log scale)")
    ax_time_score.set_ylabel("Best solution score")
    ax_time_score.grid(True, which="both", linestyle="--", linewidth=0.5)

    ax_memory_score.set_xscale("log")
    ax_memory_score.set_xlabel("Peak memory (MB, log scale)")
    ax_memory_score.set_ylabel("Best solution score")
    ax_memory_score.grid(True, linestyle="--", linewidth=0.5)

    ax_time_blocks.set_xscale("log")
    ax_time_blocks.set_xlabel("Elapsed time (seconds, log scale)")
    ax_time_blocks.set_ylabel("Best solution remaining blocks")
    ax_time_blocks.grid(True, which="both", linestyle="--", linewidth=0.5)

    ax_memory_blocks.set_xscale("log")
    ax_memory_blocks.set_xlabel("Peak memory (MB, log scale)")
    ax_memory_blocks.set_ylabel("Best solution remaining blocks")
    ax_memory_blocks.grid(True, linestyle="--", linewidth=0.5)

    handles, labels = ax_time_score.get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="upper center", ncol=4)

    fig.tight_layout(rect=(0, 0, 1, 0.95))

    if figure_path is not None:
        figure_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(str(figure_path), dpi=200)
        print(f"Saved plot to {figure_path}.")

    if show_plot:
        plt.show()
    else:
        plt.close(fig)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run sgbust parameter/score evaluations on a set of grids."
    )
    parser.add_argument(
        "--sgbust-path",
        type=Path,
        required=True,
        help="Path to the sgbust executable.",
    )
    parser.add_argument(
        "--grids",
        nargs="+",
        required=True,
        metavar="PATH_OR_GLOB",
        help="Grid file paths or glob patterns.",
    )
    parser.add_argument(
        "--params",
        type=Path,
        metavar="PATH",
        default="batch_eval.params.py",
        help="Python script with parameter set definition",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        help="Number of repetitions per grid and parameter set.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        help="Path to write aggregated results as CSV.",
    )
    parser.add_argument(
        "--output-xlsx",
        type=Path,
        help="Path to write aggregated results as an Excel workbook.",
    )
    parser.add_argument(
        "--save-plot",
        type=Path,
        help="Path to save the plot as image.",
    )
    parser.add_argument(
        "--show-plot",
        action="store_true",
        help="Show the plot in an interactive window.",
    )
    args = parser.parse_args()

    if not args.sgbust_path.exists():
        parser.error(f"path to sgbust executable does not exists: {args.sgbust_path}")
    if not args.params.exists():
        parser.error(f"path to parameter definition file does not exists: {args.params}")
    if args.repeat < 1:
        parser.error("--repeat must be at least 1.")
    if not any([args.output_csv, args.output_xlsx, args.save_plot, args.show_plot]):
        parser.error("at least one of --output-csv, --output-xlsx, --save-plot, or --show-plot is required")

    return args


def main():
    args = parse_args()

    grids = collect_grids(args.grids)

    params = load_module(args.params)
    if hasattr(params, "PARAMETER_SETS"):
        combinations = list(generate_parameter_combinations(params.PARAMETER_SETS))
    elif hasattr(params, "PARAMETER_COMBINATIONS"):
        combinations = list(params.PARAMETER_COMBINATIONS)
    else:
        raise RuntimeError(
            f"Parameter definition file {args.params} must either contain PARAMETER_SETS or PARAMETER_COMBINATIONS"
        )

    print(f"Evaluating {len(combinations)} parameter combinations on {len(grids)} grid(s).")

    aggregated_results: List[AggregatedMetrics] = []

    for combination in combinations:
        try:
            runs: List[SolveResult] = []

            for grid in grids:
                for repeat_index in range(args.repeat):
                    if args.repeat > 1:
                        print(f"Repeat {repeat_index + 1} of {args.repeat}.")
                    run = run_solver(args.sgbust_path, grid, combination)
                    runs.append(run)

            aggregated = aggregate_metrics(runs, combination)
            aggregated_results.append(aggregated)

            avg_time = aggregated.avg_elapsed_seconds
            avg_score = aggregated.avg_best_score
            avg_blocks = aggregated.avg_best_blocks
            memory_mb = aggregated.avg_peak_memory_mb
            memory_info = f"{memory_mb:.2f} MB" if memory_mb is not None else "n/a"
            print(
                f"{combination.name}: time={avg_time:.3f}s, "
                f"score={avg_score:.2f}, blocks={avg_blocks:.2f}, peak memory={memory_info}"
            )
        except:
            print(f"{combination.name} skipped due to exception:\n{traceback.format_exc()}")

    if args.output_csv is not None:
        write_results_csv(aggregated_results, args.output_csv)
        print(f"Wrote CSV results to {args.output_csv}.")

    if args.output_xlsx is not None:
        write_results_xlsx(aggregated_results, args.output_xlsx)
        print(f"Wrote Excel results to {args.output_xlsx}.")

    if args.save_plot is not None or args.show_plot:
        plot_results(aggregated_results, args.save_plot, args.show_plot)


if __name__ == "__main__":
    main()
