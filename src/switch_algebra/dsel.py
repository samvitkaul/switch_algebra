"""Public DSEL namespace for immutable architecture expressions."""

from . import dsel_experiments as _experiments
from .elaborate import elaborate  # noqa: F401
from .ir import *

MatchedRun = _experiments.MatchedRun
RunMetrics = _experiments.RunMetrics
replay_matched = _experiments.replay_matched
run_matched = _experiments.run_matched
summarize = _experiments.summarize

