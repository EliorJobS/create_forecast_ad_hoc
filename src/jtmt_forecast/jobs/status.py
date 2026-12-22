"""Job status values and typed execution errors."""

from __future__ import annotations


class ForecastError(Exception):
    """Base error for forecast job failures."""


class ConfigError(ForecastError):
    """Job configuration is missing or invalid."""


class InputValidationError(ForecastError):
    """A required input file or layer is missing or invalid."""


class StageError(ForecastError):
    """A named pipeline stage failed."""

    def __init__(self, stage: str, message: str):
        self.stage = stage
        super().__init__(f"{stage}: {message}")


class ValidationFailedError(ForecastError):
    """Required output checks failed; results must not be published as success."""


STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_VALIDATING = "validating"
STATUS_SUCCEEDED = "succeeded"
STATUS_FAILED = "failed"
