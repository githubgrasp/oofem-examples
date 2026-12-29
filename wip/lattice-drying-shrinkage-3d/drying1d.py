#!/usr/bin/env python3
"""1D finite-volume solution of drying from two faces, as a check of the lattice.

Solves  phi dS/dt = d/dz( K kr(S) / mu * ds/dz )  for the suction s [Pa] with
the van Genuchten functions and boundary conditions of drying/control.tm.in
(half of the thickness, symmetry at mid-depth, fully implicit).
"""
import numpy as np
from scipy.linalg import solve_banded

PHI, M, A = 0.0924, 0.4396, 18.6237e6
K, MU, KELVIN = 3.e-21, 1.16e-8, 135.29e6   # m2, Pa day, Pa
H = 0.005                                   # half thickness [m]
H0, H1 = 0.98, 0.60


def suction(h):
    return -KELVIN * np.log(h)


def humidity(s):
    return np.exp(-np.maximum(s, 0.) / KELVIN)


def saturation(s):
    return (1. + (s / A) ** (1. / (1. - M))) ** (-M)


def conductivity(s):
    S = saturation(s)
    return K / MU * np.sqrt(S) * (1. - (1. - S ** (1. / M)) ** M) ** 2


def boundary(t):
    return np.interp(t, [0., 1., 100., 101., 1.e6],
                     [suction(H0), suction(H1), suction(H1), suction(H0), suction(H0)])


def solve(times, n=100, dt_max=0.25):
    """Humidity profiles at the given times: (z of the cells, {time: h})."""
    # cells refined towards the drying face z = 0
    edges = H * np.linspace(0., 1., n + 1) ** 1.5
    dz = np.diff(edges)
    z = 0.5 * (edges[1:] + edges[:-1])
    dist = np.diff(z)
    s = np.full(n, suction(H0))
    out, t = {}, 0.
    for target in sorted(times):
        while t < target - 1.e-12:
            since = t if t < 100. else t - 100.
            dt = min(max(1.e-3, 0.05 * since), dt_max, target - t)
            if t < 100. < t + dt:
                dt = 100. - t
            t += dt
            sb, S_old = boundary(t), saturation(s)
            for _ in range(100):
                eps = 1.
                cap = -(saturation(s + eps) - saturation(s - eps)) / (2. * eps) * PHI
                k = conductivity(s)
                g = 0.5 * (k[1:] + k[:-1]) / dist
                gb = conductivity(0.5 * (sb + s[0])) / z[0]
                store = cap * dz / dt
                # Picard step on the mass-conserving form
                rhs = store * s + PHI * (saturation(s) - S_old) * dz / dt
                diag = store.copy()
                diag[1:] += g
                diag[:-1] += g
                diag[0] += gb
                rhs[0] += gb * sb
                band = np.zeros((3, n))
                band[0, 1:] = -g
                band[1] = diag
                band[2, :-1] = -g
                new = solve_banded((1, 1), band, rhs)
                change = np.max(np.abs(new - s))
                s = new
                if change < 1.e2:
                    break
            else:
                raise RuntimeError(f'1D solution did not converge at t = {t}')
        out[target] = humidity(s)
    return z, dz, out


if __name__ == '__main__':
    z, dz, res = solve([1., 5., 20., 100., 105., 120., 200.])
    for t, h in res.items():
        print(f't = {t:6.1f} d  mean h = {np.sum(h * dz) / H:.4f}  mid-depth h = {h[-1]:.4f}')
