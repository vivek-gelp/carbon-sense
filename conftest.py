"""Shared synthetic grids with answers that can be worked out by hand."""
import numpy as np
import pytest

from shared.method import GridState


def make_state(zones, fuels, gen, load, flows, charge=None, discharge=None):
    gen = np.asarray(gen, dtype=float)
    T = gen.shape[2]
    z = np.zeros((len(zones), T))
    return GridState(zones=list(zones), hours=3600 * np.arange(T), fuels=list(fuels), gen=gen,
                     load=np.asarray(load, dtype=float), charge=z.copy() if charge is None else np.asarray(charge, dtype=float),
                     discharge=z.copy() if discharge is None else np.asarray(discharge, dtype=float),
                     flows={k: np.asarray(v, dtype=float) for k, v in flows.items()})


@pytest.fixture
def two_zones():
    """Coal zone A (100 MW coal, 60 MW load) exports 40 MW to wind zone B (60 MW wind, 100 MW load). One hour."""
    return make_state(["A", "B"], ["Fossil hard coal", "Wind onshore"],
                      gen=[[[100.0], [0.0]], [[0.0], [60.0]]], load=[[60.0], [100.0]],
                      flows={("A", "B"): [-40.0], ("B", "A"): [40.0]})
