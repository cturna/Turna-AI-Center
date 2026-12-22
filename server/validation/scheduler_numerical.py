"""Small deterministic engineering simulations with independent references."""

from decimal import Decimal, localcontext
import math


SUITE_ID = "engineering-rc-sagitta-v1"
RC_TIMES_TAU = (1e-6, 0.01, 0.1, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0)
RC_STEPS = 256
RC_MAX_ABS_ERROR = 2e-7
RADII = (1e-3, 5.0, 1e6)
HALF_CHORD_RATIOS = (2 ** -24, 0.6, 0.99)
SAGITTA_MAX_REL_ERROR = 1e-12


def rc_rk4(time_tau, steps):
    """Integrate dy/d(t/RC) = 1-y from zero charge, in volts per applied volt."""
    h = time_tau / steps
    state = 0.0
    for _ in range(steps):
        k1 = 1 - state
        k2 = 1 - (state + h * k1 / 2)
        k3 = 1 - (state + h * k2 / 2)
        k4 = 1 - (state + h * k3)
        state += h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
    return state


def sagitta_ratio(radius, half_chord):
    """Return circular sagitta/radius with no leading subtraction."""
    x = half_chord / radius
    return x * x / (1 + math.sqrt((1 - x) * (1 + x)))


def _sagitta_reference(radius, half_chord):
    # Evaluate the direct circle equation at higher precision to retain
    # the small difference between nearly equal lengths for shallow arcs.
    with localcontext() as ctx:
        ctx.prec = 70
        r = Decimal.from_float(radius)
        c = Decimal.from_float(half_chord)
        return float((r - (r * r - c * c).sqrt()) / r)


def run():
    """Compare two dimensionless observables with independent references."""
    checks = [
        (rc_rk4(t, RC_STEPS), -math.expm1(-t), RC_MAX_ABS_ERROR)
        for t in RC_TIMES_TAU
    ]
    for radius in RADII:
        for ratio in HALF_CHORD_RATIOS:
            half_chord = radius * ratio
            expected = _sagitta_reference(radius, half_chord)
            checks.append((sagitta_ratio(radius, half_chord), expected,
                           expected * SAGITTA_MAX_REL_ERROR))

    max_error = 0.0
    failed = 0
    nonfinite = 0
    for actual, expected, tolerance in checks:
        error = abs(actual - expected)
        if not math.isfinite(error):
            failed += 1
            nonfinite += 1
            continue
        max_error = max(max_error, error)
        if error > tolerance:
            failed += 1
    return {"suite": SUITE_ID, "state": "failed" if failed else "passed",
            "cases": len(checks), "failed": failed, "nonfinite": nonfinite,
            "max_error": max_error}
