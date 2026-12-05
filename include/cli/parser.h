#pragma once

#include <expected>
#include <memory>
#include <optional>
#include <string>
#include <variant>

#include "core/Polynomial.h"
#include "core/Scoring.h"

namespace sgbust::cli
{
    enum class ScoringType
    {
        Greedy,
        Potential,
        NumBlocksNotInGroups
    };

    struct ScoringOptions
    {
        cli::ScoringType ScoringType = ScoringType::Potential;
        std::optional<sgbust::Polynomial> ScoringGroupScore;
        std::optional<int> ScoringClearanceBonus;
        std::optional<sgbust::Polynomial> ScoringLeftoverPenalty;
        std::unique_ptr<sgbust::Scoring> Scoring;
    };

    struct SolveCLIOptions
    {
        std::string GridFile;
        cli::ScoringOptions ScoringOptions;
        std::string SolutionPrefix;
        std::optional<unsigned int> MaxBeamSize = std::nullopt;
        std::optional<unsigned int> MaxDepth = std::nullopt;
        bool ClearingSolutionsOnly = false;
        bool TrimmingEnabled = true;
        double TrimmingSafetyFactor = 1.25;
        bool Quiet = false;
        bool Json = false;
    };

    struct GenerateCLIOptions
    {
        std::string GridFile;
        std::optional<unsigned long long> Seed;
        unsigned char Width;
        unsigned char Height;
        unsigned int NumColors;
        unsigned int MinGroupSize;
        bool Quiet = false;
    };

    struct ShowCLIOptions
    {
        std::string GridFile;
        std::string Solution;
    };

    struct BenchmarkCLIOptions
    {
        std::optional<unsigned long long> Seed;
        unsigned char Width;
        unsigned char Height;
        unsigned int NumColors;
        unsigned int MinGroupSize;
        std::optional<unsigned int> NumGrids = std::nullopt;
        cli::ScoringOptions ScoringOptions;
        std::optional<unsigned int> MaxBeamSize = std::nullopt;
    };

    using CLIOptions = std::variant<
        SolveCLIOptions,
        GenerateCLIOptions,
        ShowCLIOptions,
        BenchmarkCLIOptions
    >;

    std::expected<CLIOptions, int> ParseArgs(int argc, const char* argv[]);
}