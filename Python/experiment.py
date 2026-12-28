"""Two-group statistics used by the customer page."""
import math
from statistics import NormalDist

NORMAL = NormalDist()  # standard library, so the page does not wait for scipy


def two_proportion_test(success_a, n_a, success_b, n_b, confidence=0.95):
    """Difference b minus a, with a pooled z-test and an unpooled (Wald) interval."""
    if min(n_a, n_b) <= 0:
        raise ValueError("Both groups need at least one customer.")
    p_a, p_b = success_a / n_a, success_b / n_b
    pooled = (success_a + success_b) / (n_a + n_b)
    pooled_se = math.sqrt(pooled * (1 - pooled) * (1 / n_a + 1 / n_b))
    se = math.sqrt(p_a * (1 - p_a) / n_a + p_b * (1 - p_b) / n_b)
    diff = p_b - p_a
    z = diff / pooled_se if pooled_se > 0 else 0.0
    margin = NORMAL.inv_cdf(0.5 + confidence / 2) * se
    return {
        "rate_a": p_a, "rate_b": p_b, "diff": diff, "z": z,
        "p_value": 2 * NORMAL.cdf(-abs(z)), "ci_low": diff - margin, "ci_high": diff + margin,
    }


def required_sample_size(base_rate, new_rate, alpha=0.05, power=0.8):
    """Customers needed in each of two equal groups to detect base_rate moving to new_rate."""
    if base_rate == new_rate:
        raise ValueError("The two rates must differ.")
    if not (0 < base_rate < 1 and 0 <= new_rate <= 1):
        raise ValueError("Rates must be between 0 and 1.")
    z_alpha, z_power = NORMAL.inv_cdf(1 - alpha / 2), NORMAL.inv_cdf(power)
    mean = (base_rate + new_rate) / 2
    top = (
        z_alpha * math.sqrt(2 * mean * (1 - mean))
        + z_power * math.sqrt(base_rate * (1 - base_rate) + new_rate * (1 - new_rate))
    ) ** 2
    return math.ceil(top / (new_rate - base_rate) ** 2)


def minimum_detectable_effect(base_rate, n_a, n_b, alpha=0.05, power=0.8):
    """Smallest absolute difference these group sizes can reliably detect."""
    se = math.sqrt(base_rate * (1 - base_rate) * (1 / n_a + 1 / n_b))
    return float((NORMAL.inv_cdf(1 - alpha / 2) + NORMAL.inv_cdf(power)) * se)
