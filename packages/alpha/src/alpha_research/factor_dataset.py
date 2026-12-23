"""Exploratory daily factor evaluation on caller-supplied point-in-time assets."""

from collections.abc import Callable
from hashlib import sha256

import numpy as np
import pandas as pd

from .factor_catalog import FactorSpec
from .factor_diagnostics_math import spearman
from .factor_expression import FactorExpression, evaluate_factors, parse_factor


class FactorDataset:
    """The reader supplies the selected universe before ranking and the exchange calendar."""

    def __init__(
        self,
        universe: str,
        frequency: str = "1d",
        *,
        reader: Callable[[str, str], tuple[pd.DataFrame, pd.DatetimeIndex]] | None = None,
    ):
        if frequency != "1d" or not universe.strip():
            raise ValueError("daily universe required")
        self.universe = universe
        self.frequency = frequency
        self.reader = reader
        self._features: dict[str, FactorExpression] = {}
        self._target = ""
        self._prepared: pd.DataFrame | None = None
        self.specs: dict[str, FactorSpec] = {}

    def add_feature(self, name: str, formula: str) -> None:
        if not name.strip() or name in self._features or name == "target":
            raise ValueError("feature names must be unique and distinct from target")
        self._features[name] = parse_factor(formula)
        self._prepared = None
        self.specs.clear()

    def set_target(self, target: str) -> None:
        if target != "next_open_to_following_open":
            raise ValueError("unsupported daily target")
        self._target = target

    def prepare(self, *, backend: str = "pandas") -> pd.DataFrame:
        self._prepared = None
        self.specs.clear()
        if not self._features or not self._target or self.reader is None:
            raise ValueError("features, target and published panel reader required")
        frame, calendar = self.reader(self.universe, self.frequency)
        if not calendar.is_unique or not calendar.is_monotonic_increasing or calendar.hasnans:
            raise ValueError("invalid exchange calendar")
        if set(frame.index.names) != {"date", "symbol"} or frame.index.nlevels != 2:
            raise ValueError("expected date and symbol")
        frame = frame.reorder_levels(["date", "symbol"])
        from .factor_expression import _validate_index

        _validate_index(frame)
        dates = frame.index.get_level_values("date")
        if not dates.isin(calendar).all():
            raise ValueError("date outside exchange calendar")
        features = evaluate_factors(frame, self._features, backend=backend)
        prices = frame["OPEN"].astype(float)
        prices = prices.where(np.isfinite(prices) & (prices > 0))

        def future_open(offset: int):
            sessions = pd.Series(calendar, index=calendar).shift(-offset)
            keys = pd.MultiIndex.from_arrays(
                [dates.map(sessions), frame.index.get_level_values("symbol")]
            )
            return prices.reindex(keys).to_numpy()

        features["target"] = future_open(2) / future_open(1) - 1
        self.specs = {
            key: FactorSpec(
                factor_id=key,
                version="daily-v1",
                owner="alpha_research",
                frequency=self.frequency,
                dependencies=f.required_columns(),
                pit_semantics="inputs available by session close, execution lag 1 session",
                universe_semantics=f"{self.universe} before ranking",
                implementation_sha256=sha256(
                    f"daily-v1/{backend}/{f.normalized()}".encode()
                ).hexdigest(),
                preprocessing=(backend, "complete windows", "average ties"),
                description=f.normalized(),
            )
            for key, f in self._features.items()
        }
        self._prepared = features
        return features.copy()

    def evaluate(self) -> pd.DataFrame:
        """Daily Rank IC only. No portfolio, promotion or sample selection."""
        if self._prepared is None:
            raise ValueError("prepare the dataset first")
        return pd.DataFrame.from_dict(
            {
                date: {k: spearman(day[k], day["target"]) for k in self._features}
                for date, day in self._prepared.groupby(level="date")
            },
            orient="index",
        ).rename_axis("date")
