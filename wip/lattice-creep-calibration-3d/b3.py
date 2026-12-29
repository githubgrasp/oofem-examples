#!/usr/bin/env python3
"""B3 basic creep compliance in closed form, Eqs. (C.1) to (C.5) in Appendix C
of Bazant and Jirasek (2018), Creep and Hygrothermal Effects in Concrete
Structures, Springer.

J(t, t') = q1 + q2 Q(t, t') + q3 ln[1 + (t - t')^n] + q4 ln(t / t')

t and t' in days, q1..q4 in 1/Pa (or any consistent unit), J in the same unit.
"""
import numpy as np

M = 0.5
N = 0.1


def J_B3(t, t1, q1, q2, q3, q4):
    t = np.asarray(t, dtype=float)
    r = 1.7 * t1 ** 0.12 + 8.   # Eq. (C.3)
    Z = t1 ** (-M) * np.log(1. + (t - t1) ** N)
    Qf = 1. / (0.086 * t1 ** (2. / 9.) + 1.21 * t1 ** (4. / 9.))
    with np.errstate(divide='ignore'):
        Q = Qf * (1. + (Qf / Z) ** r) ** (-1. / r)
    return q1 + q2 * Q + q3 * np.log(1. + (t - t1) ** N) + q4 * np.log(t / t1)


# Mix wc0p45 (aldgra26), scaled to the lattice modulus E = 47.427 GPa [1/Pa]
Q_LATTICE = (1.2112077142656e-11, 9.1063257035889e-11, 1.0829071783101e-12, 3.7050443204172e-12)

if __name__ == '__main__':
    t1 = 28.
    for dt in (1e-6, 1e-3, 1e-2, 1e-1, 1., 10., 100., 1000., 1e4):
        J = J_B3(t1 + dt, t1, *Q_LATTICE)
        print(f'dt = {dt:8.0e} d   J = {J:.4e} 1/Pa   1/J = {1 / J / 1e9:6.2f} GPa')
