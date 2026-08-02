import random
from dataclasses import dataclass
from typing import Optional


@dataclass
class SamplingConfig:
    sample_rate: float = 1.0  # 1.0 = 100%, 0.1 = 10%
    sample_errors_100pct: bool = True


class DynamicSampler:
    """
    Controls probabilistic and adaptive event sampling to reduce telemetry overhead.
    """

    def __init__(self, config: Optional[SamplingConfig] = None):
        self.config = config or SamplingConfig()

    def should_sample(self, is_error: bool = False) -> bool:
        if is_error and self.config.sample_errors_100pct:
            return True

        if self.config.sample_rate >= 1.0:
            return True

        if self.config.sample_rate <= 0.0:
            return False

        return random.random() < self.config.sample_rate
