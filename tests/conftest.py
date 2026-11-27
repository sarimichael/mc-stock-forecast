import numpy as np
import pandas as pd
import pytest


def make_prices(n=400, start="2025-02-24", s0=50.0, mu=0.0005, sigma=0.03, seed=0, name="SNDK"):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=n)
    logp = np.log(s0) + np.cumsum(mu + sigma * rng.standard_normal(n))
    return pd.Series(np.exp(logp), index=idx, name=name)


@pytest.fixture
def prices():
    return make_prices()


@pytest.fixture
def fake_download(monkeypatch):
    """Replace the network download with a deterministic series; count calls."""
    calls = []

    def _fake(ticker):
        calls.append(ticker)
        return make_prices(name=ticker, start="2024-01-02", n=500)

    monkeypatch.setattr("mcf.data._download", _fake)
    return calls
