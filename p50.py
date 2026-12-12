"""Two P50 calculations for one knockdown. Run with NumPy for a synthetic check."""

import numpy as np


def composition(values):
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("Expected a finite, nonnegative gene vector")
    if not np.isclose(values.sum(), 1, rtol=1e-9):
        raise ValueError("Gene fractions must sum to one")
    return values


def deflate(bulk, control, axes):
    """Remove control directions in log space. All inputs share the same gene order."""
    bulk, control = composition(bulk), composition(control)
    axes = np.asarray(axes, dtype=float)
    if bulk.shape != control.shape or axes.ndim != 2 or axes.shape[1] != bulk.size:
        raise ValueError("Gene dimensions differ")
    if not np.allclose(axes @ axes.T, np.eye(len(axes)), atol=1e-8, rtol=0):
        raise ValueError("Control axes must be orthonormal rows")

    base = np.log1p(50_000 * control)
    delta = np.log1p(50_000 * bulk) - base
    residual = delta - (delta @ axes.T) @ axes
    updated = np.maximum(np.expm1(base + residual), 0)
    if updated.sum() == 0:
        raise ValueError("Projection removed all mass")
    return composition(updated / updated.sum())


def depth_profiles(mean, bulk, depths):
    """Return low- and high-depth profiles before count sampling."""
    mean, bulk = composition(mean), composition(bulk)
    if mean.shape != bulk.shape:
        raise ValueError("Gene dimensions differ")
    depths = np.asarray(depths, dtype=float)
    if depths.ndim != 1 or not depths.size or depths.size % 2:
        raise ValueError("Expected an even number of depths")
    if not np.isfinite(depths).all() or (depths <= 0).any():
        raise ValueError("Depths must be finite and positive")

    low = np.argsort(depths, kind="stable")[:depths.size // 2]
    share = depths[low].sum() / depths.sum()
    if 0.5 - share <= 1e-9:
        return bulk.copy(), bulk.copy()

    offset = (mean - bulk) / (1 - 2 * share)
    profiles = np.maximum([mean + offset, mean - offset], 0)
    profiles /= profiles.sum(axis=1, keepdims=True)
    return profiles[0], profiles[1]


if __name__ == "__main__":
    mean = np.array([0.4, 0.6])
    bulk = np.array([0.3, 0.7])
    low, high = depth_profiles(mean, bulk, [30, 10, 10, 30])
    np.testing.assert_allclose((low + high) / 2, mean)
    np.testing.assert_allclose(0.25 * low + 0.75 * high, bulk)
    np.testing.assert_allclose(depth_profiles(mean, bulk, [10, 10]), [bulk, bulk])
    clipped, other = depth_profiles(mean, bulk, [10, 11])
    np.testing.assert_allclose([clipped, other], [[1, 0], [0, 1]])
    np.testing.assert_allclose(deflate(bulk, mean, np.eye(2)), mean)
    np.testing.assert_allclose(deflate(bulk, mean, [[1, 0]]), [4 / 11, 7 / 11])
    print("Projection and depth checks passed.")
