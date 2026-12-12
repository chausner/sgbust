"""
Sample parameter definition file for batch_eval.py.

Parameter definition files must either define a PARAMETER_SETS: Iterable[ParameterSet] for grid search evaluations,
or PARAMETER_COMBINATIONS: Iterable[ParameterCombination] for custom parameter combinations.
"""

from batch_eval import ParameterSet

SCORING_GROUP_SCORE = "n^2-4n+4"
BEAM_SIZES = (10_000, 100_000, 1_000_000)

PARAMETER_SETS = (
    ParameterSet(
        label="Greedy",
        name_format="greedy-{max-beam-size}",
        args=("--scoring", "greedy", "--scoring-group-score", SCORING_GROUP_SCORE),
        sweep_args={"max-beam-size": BEAM_SIZES},
        connect_by="max-beam-size",
    ),
    ParameterSet(
        label="Potential",
        name_format="potential-{max-beam-size}",
        args=("--scoring", "potential", "--scoring-group-score", SCORING_GROUP_SCORE),
        sweep_args={"max-beam-size": BEAM_SIZES},
        connect_by="max-beam-size",
    ),
)
