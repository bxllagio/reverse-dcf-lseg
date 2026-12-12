"""
Kontrollerar att lösaren hittar en KÄND tillväxttakt.

Idé: räkna fram EV för ett påhittat bolag med g = 7 %, ge lösaren det EV:t och
kontrollera att den svarar 7 %. Fungerar det för många olika g, marginaler och
räntor vet vi att modell och lösare hänger ihop. Bra att nämna i metodavsnittet.

Kör:  python -m pytest tests/   eller   python tests/test_model.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdcf.model import ev_fcf_model, ev_revenue_model, solve_implied_growth  # noqa: E402

BASE = dict(R0=100_000, margin=0.12, tax=0.22, s2c=2.0, wacc=0.08,
            N=10, g_T=0.02, roic_T="wacc", tau=1.0)


def test_recovers_known_growth_revenue_model():
    for g_true in [-0.05, 0.0, 0.03, 0.07, 0.15, 0.30]:
        ev = ev_revenue_model(g_true, **BASE)
        g, status = solve_implied_growth(ev_revenue_model, ev, (-0.5, 1.0), **BASE)
        assert status == "ok", status
        assert abs(g - g_true) < 1e-8, (g, g_true)


def test_recovers_known_growth_fcf_model():
    p = dict(fcf0=5_000, wacc=0.08, N=10, g_T=0.02, tau=1.0)
    for g_true in [-0.02, 0.05, 0.12]:
        ev = ev_fcf_model(g_true, **p)
        g, status = solve_implied_growth(ev_fcf_model, ev, (-0.5, 1.0), **p)
        assert status == "ok" and abs(g - g_true) < 1e-8


def test_higher_price_means_higher_growth():
    g1, _ = solve_implied_growth(ev_revenue_model, 150_000, (-0.5, 1.0), **BASE)
    g2, _ = solve_implied_growth(ev_revenue_model, 250_000, (-0.5, 1.0), **BASE)
    assert g2 > g1


def test_flags_value_destroying_growth():
    # avkastning på ny investering = 0.03 * 0.78 * 1.0 = 2.3 % < WACC 8 %
    p = {**BASE, "margin": 0.03, "s2c": 1.0}
    ev = ev_revenue_model(0.05, **p)
    _, status = solve_implied_growth(ev_revenue_model, ev, (-0.5, 1.0), **p)
    assert status == "growth_destroys_value"


def test_flags_price_above_model_range():
    _, status = solve_implied_growth(ev_revenue_model, 1e12, (-0.5, 1.0), **BASE)
    assert status == "ev_above_model_max"


def test_terminal_value_matches_closed_form_when_no_growth():
    # g = 0, g_T = 0 och tau = 0: EV = NOPAT/WACC exakt (ingen tillväxt, ingen investering)
    p = {**BASE, "tau": 0.0, "g_T": 0.0}
    nopat = p["R0"] * p["margin"] * (1 - p["tax"])
    assert np.isclose(ev_revenue_model(0.0, **p), nopat / p["wacc"])


def test_analyst_anchored_recovers_growth_after_horizon():
    # Analytikerbana för år 1-3, sedan g_true: lösaren ska hitta g_true.
    early = [104_000, 110_000, 115_000]
    for g_true in [-0.02, 0.03, 0.08]:
        ev = ev_revenue_model(g_true, early_revenues=early, **BASE)
        g, status = solve_implied_growth(ev_revenue_model, ev, (-0.5, 1.0),
                                         early_revenues=early, **BASE)
        assert status == "ok" and abs(g - g_true) < 1e-8, (g, g_true, status)


def test_tax_path_equals_scalar_when_constant():
    p = dict(g=0.05, R0=1000, margin=0.1, s2c=2.0, wacc=0.08, N=10, g_T=0.02, roic_T="wacc", tau=1.0)
    assert np.isclose(ev_revenue_model(tax=0.22, **p), ev_revenue_model(tax=np.full(10, 0.22), **p))


def test_parts_sum_to_ev():
    p = dict(g=0.05, R0=1000, margin=0.1, tax=0.22, s2c=2.0, wacc=0.08, N=10, g_T=0.02, roic_T="wacc", tau=1.0)
    parts = ev_revenue_model(return_parts=True, **p)
    assert np.isclose(parts["pv_explicit"] + parts["pv_terminal"], ev_revenue_model(**p))


def test_terminal_growth_barely_matters_when_roic_equals_wacc():
    """Med ROIC = WACC är TV = NOPAT(N+1)/WACC: g_T påverkar bara faktorn (1 + g_T)."""
    p = dict(g=0.05, R0=1000, margin=0.1, tax=0.22, s2c=2.0, wacc=0.08, N=10, roic_T="wacc", tau=1.0)
    tv1 = ev_revenue_model(g_T=0.01, return_parts=True, **p)["tv"]
    tv3 = ev_revenue_model(g_T=0.03, return_parts=True, **p)["tv"]
    assert np.isclose(tv3 / tv1, 1.03 / 1.01)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK ", name)
