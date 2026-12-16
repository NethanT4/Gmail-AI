from dataclasses import dataclass
import logging
import sys
import time

from pydantic_ai import (
    ModelConnectionError,
    ModelRequestTimeout,
    ModelServerError,
    ModelUnavailableError,
)
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext

from app.ai.decide import decide
from app.ai.schemas import Decision
from evals.golden_emails import GOLDEN_EMAILS

logger = logging.getLogger(__name__)
TRANSIENT_MODEL_ERRORS = (
    ModelConnectionError,
    ModelRequestTimeout,
    ModelServerError,
    ModelUnavailableError,
)
MAX_PIPELINE_ATTEMPTS = 2


@dataclass
class SectionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.section == ctx.expected_output["section"]


@dataclass
class ActionMatches(Evaluator):
    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output.action == ctx.expected_output["action"]


def run_pipeline(email: str) -> Decision:
    for attempt in range(MAX_PIPELINE_ATTEMPTS):
        try:
            return decide(email)
        except TRANSIENT_MODEL_ERRORS as error:
            if attempt == MAX_PIPELINE_ATTEMPTS - 1:
                raise
            delay = 2**attempt
            phase = error.phase if isinstance(error, ModelConnectionError) else "request"
            cause_type = type(error.__cause__).__name__ if error.__cause__ else "unknown"
            logger.warning(
                "Transient model API error from %s (phase=%s, cause=%s); "
                "retrying pipeline in %s second(s)",
                error.model_name,
                phase,
                cause_type,
                delay,
            )
            time.sleep(delay)
    raise RuntimeError("Evaluation pipeline exhausted its retry attempts")


dataset = Dataset(
    name="golden-emails",
    cases=[
        Case(
            name=case["name"],
            inputs=case["email"],
            expected_output={"section": case["section"], "action": case["action"]},
        )
        for case in GOLDEN_EMAILS
    ],
    evaluators=[SectionMatches(), ActionMatches()],
)

if __name__ == "__main__":
    report = dataset.evaluate_sync(run_pipeline, max_concurrency=2)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    report.print(include_input=False, include_output=True, include_durations=False)