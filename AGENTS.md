# Repository Guidelines

## Overview
sgbust is a C++23 command-line SameGame solver that uses multithreaded beam search.

## Project Structure & Module Organization
- `src/core/*`: solver, grid, scoring, utilities (C++ sources). The entry point is in `src/main.cpp`.
- `src/cli/*`: CLI commands, argument parsing, helpers.
- `include/core/*` and `include/cli/*`: headers mirroring `src` layout.
- `grids/`: sample `.bgf` puzzle files for experimentation and benchmarks.
- `scripts/`: Python scripts for invoking sgbust and performing batch evaluations.
- `.github/workflows/`: GitHub Actions CI workflows.

## Build, Test, and Development Commands
- Supported compilers and platforms: MSVC on Windows, GCC/Clang on Linux. Compilers need to support C++23.
- Visual Studio solution and project: `sgbust.slnx`, `sgbust.vcxproj`
- CMake: `CMakeLists.txt`
- Uses vcpkg for dependencies (see `vcpkg.json`).

- Configure (CMake):
  - PowerShell: `cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE=$env:VCPKG_ROOT\scripts\buildsystems\vcpkg.cmake -DCMAKE_BUILD_TYPE=Release`
  - Bash: `cmake -S . -B build -DCMAKE_TOOLCHAIN_FILE=$VCPKG_ROOT/scripts/buildsystems/vcpkg.cmake -DCMAKE_BUILD_TYPE=Release`
- Build (CMake): `cmake --build build --config Release -j`
- Run locally: `./build/Release/sgbust --help` (MSVC) or `./build/sgbust --help` (single-config generators).

Update `CMakeLists.txt` and the Visual Studio project and filters when adding source files or headers.

## Terminology
- "Grid": a SameGame board (see struct `Grid` in `src/core/Grid.h`).
- "Block": a single colored square in the grid (see enum `Block` in `src/core/Grid.h`).
- "Group": a contiguous set of blocks of the same color (see type alias `Group` in `src/core/Grid.h`).
- "Minimum group size": the minimum number of adjacent blocks of the same color to form a group.
- "Scoring": the process of calculating a score for a grid based on the number of blocks removed and the number of blocks remaining (see `src/core/Scoring.h`).
- "Clearing a grid": removing all blocks from the grid
- "Beam trimming": the process of discarding the worst grids from the beam before advancing to the next search depth, in order to reduce memory usage (see `Solver::TrimBeam` in `src/core/Solver.cpp`).
  Only active when a max beam size is set.
- "Trimming safety factor": a multiplier applied to the fraction of the beam to keep during trimming (see `Solver::TrimBeam` in `src/core/Solver.cpp`).
  A higher safety factor keeps more grids in the beam, which reduces the chance of too agressive trimming at the cost of increased memory usage.

## Coding Style & Naming Conventions
- 4-space indentation, UTF-8, use spaces instead of tabs.
- Namespaces: `sgbust`. CLI-specific code in `sgbust::cli`.
- Types and methods: `PascalCase` (e.g., `Solver`, `PrintStats`).
- Variables and data members: `lowerCamelCase` (e.g., `beamSize`, `minGroupSize`).
- Headers use `#pragma once`; keep headers in `include/*` matching source paths in `src/*`.
- Keep includes sorted. Use `#include <...>` for system headers, `#include "..."` for project and vcpkg dependency headers.
  In .cpp files, include the corresponding header first, then other project/system headers.
- Prefer modern C++ 23 (e.g. ranges, span, mdspan, `std::print`).
- Both exceptions and error return values (e.g. `bool`, `std::optional`, `std::expected`) are acceptable for error handling; use whatever fits best.
- In general, match the coding style and conventions of the existing codebase.

## Testing and Benchmarking Guidelines
- No unit tests exist today.
- For a solver smoke test, you may use `./build/sgbust solve grids/fruuc.bgf --scoring-group-score n^2-4n+4 --max-beam-size 10000` (adapt as needed).
- Large searches can quickly exhaust memory; when in doubt, pass `--max-beam-size` with a conservative value (e.g. <= 1000000) and increase as needed.
- Passing `--json` to the `solve` command makes sgbust output a JSON object with the solution and stats to stdout. This is useful for automated testing and benchmarking. E.g.:
  ```json
  {
      "bestSolution": {
          "blocks": 15,
          "score": -425,
          "solution": "KNIJJDADBBBCAAA",
          "steps": 15
      },
      "elapsedMs": 91,
      "peakMemoryMB": 11
  }
  ```
- Use the `benchmark` command to run inbuilt benchmarks on randomly generated grids.
  Use a fixed `--seed` when generating grids for reproducible checks.
  E.g.:
  ```powershell
  ./build/sgbust benchmark --width 10 --height 10 --num-colors 4 --min-group-size 3 --max-beam-size 100000 --scoring potential --scoring-group-score n^2-4n+4 --seed 0 --num-grids 10
  ```
  Sample output:
  ```
  Press Ctrl+C to cancel.
  Elapsed: 00:00:26.692
  Peak memory: 110MB
  Grids solved: 10
  Grids cleared: 0 (0.00%)
  Average score: -556.60
  Average number of blocks remaining: 18.00
  Speed: 0.37 grids/second (2.67 seconds/grid)
  ```
- `scripts/sgbust.py` provides a Python wrapper for invoking sgbust and parsing the output.
- `scripts/batch_eval.py` is a Python script for running batch evaluations of sgbust on multiple grids, computing statistics and exporting them as CSV or plotting them.

## Commit & Pull Request Guidelines
- Commits: concise, imperative mood (e.g., "Print incremental progress"). Group related changes.
- PRs: include a clear description, linked issues, CLI examples, and (when relevant) before/after performance or memory notes (beam size, timing).
- CI: GitHub Actions builds on Windows and Ubuntu; ensure green checks.
