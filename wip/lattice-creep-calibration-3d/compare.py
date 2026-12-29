#!/usr/bin/env python3
"""Effective modulus of the lattice under sustained tension, compared with B3.

The effective modulus is E_eff(t, t0) = 1 / J(t, t0): the stress divided by
the total strain after the load has been held from age t0 to age t. It is the
stiffness the concrete appears to have under a sustained load.

Reads, for each age at loading t0 = 28 and 535 days,
  single-t<t0>/oofem.out   single lattice element, 0.1 MPa
  creep-t<t0>/oofem.out    3D specimen, 0.3 MPa
and the elastic run elastic/oofem.out (E_el of the specimen).

Checks
  1. single element (lattice material): E_eff = 1 / J_B3(t, t0; q_lattice)
  2. 3D specimen: E_eff = (E_el / E) / J_B3(t, t0; q_lattice), with
     E = lattice modulus and E_el = elastic specimen modulus. This holds
     exactly for a linear lattice in which every element creeps with the same
     compliance function.
  3. 3D specimen: Poisson's ratio stays at its elastic value.

Writes effective_modulus.dat, effective_modulus.pdf and effective_modulus.png.
"""
import re

import numpy as np

from b3 import J_B3, Q_LATTICE
from elastic_props import L, props

AGES = (28., 535.)   # age at loading t0 [days]
E_LAT = 47.427e9     # lattice modulus [Pa]
E_CM = 31.0e9        # target specimen modulus, wc0p45, fib MC2010 [Pa]
SIG_SINGLE = 0.1e6   # stress in the single element [Pa], length 0.1 m
SIG_SPEC = 0.3e6     # mean stress in the 3D specimen [Pa]


def node_history(path, node, dof):
    """[(time, displacement)] of one node dof for all output steps."""
    rows, t, cur = [], None, None
    with open(path) as f:
        for line in f:
            m = re.match(r'^Output for time\s+(\S+),', line)
            if m:
                t = float(m.group(1))
                cur = None
                continue
            m = re.match(r'^Node\s+(\d+)\s+\(', line)
            if m:
                cur = int(m.group(1))
                continue
            m = re.match(r'^\s+dof\s+(\d+)\s+d\s+(\S+)', line)
            if m and cur == node and int(m.group(1)) == dof:
                rows.append((t, float(m.group(2))))
    return rows


def main():
    E_el, nu_el, ex, ey, ez, _ = props('elastic', 1.e6)
    ratio = E_LAT / E_el
    print(f'elastic specimen: E_el = {E_el / 1e9:.2f} GPa, nu = {nu_el:.3f} '
          f'(width {-ex / ey:.3f}, thickness {-ez / ey:.3f}), '
          f'E/E_el = {ratio:.3f} (paper: E/E_cm = {E_LAT / E_CM:.3f})')

    out = open('effective_modulus.dat', 'w')
    out.write('# t0[d] t-t0[d] Eeff_single[GPa] Eeff_single_B3[GPa] '
              'Eeff_3D[GPa] Eeff_3D_expected[GPa] nu_3D nu_width nu_thickness\n')
    data = {}
    for t0 in AGES:
        tag = f't{t0:.0f}'
        single = node_history(f'single-{tag}/oofem.out', 2, 1)
        spec = node_history(f'creep-{tag}/oofem.out', 2, 2)
        rows = []
        print(f'\nloaded at t0 = {t0:.0f} days')
        print(f'{"t-t0 [d]":>10} {"single":>8} {"err":>7} {"3D":>8} {"err":>7} {"nu":>6}  [E_eff in GPa]')
        for step, ((t, us), (_, u3)) in enumerate(zip(single, spec), start=1):
            dt = max(t, 1.e-6)
            Jb = J_B3(t0 + dt, t0, *Q_LATTICE)
            Es = SIG_SINGLE / (us / 0.1)
            E3 = SIG_SPEC / (u3 / L)
            Es_b3 = 1. / Jb
            E3_exp = 1. / (ratio * Jb)
            _, nu3, ex, ey, ez, _ = props(f'creep-{tag}', SIG_SPEC, step)
            rows.append((dt, Es / 1e9, Es_b3 / 1e9, E3 / 1e9, E3_exp / 1e9, nu3, -ex / ey, -ez / ey))
            out.write(f'{t0:.0f} ' + ' '.join(f'{v:.6e}' for v in rows[-1]) + '\n')
            print(f'{dt:10.3e} {Es / 1e9:8.2f} {(Es / Es_b3 - 1) * 100:+6.1f}% '
                  f'{E3 / 1e9:8.2f} {(E3 / E3_exp - 1) * 100:+6.1f}% {nu3:6.3f}')
        data[t0] = np.array(rows)
    out.close()

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    colours = {28.: 'C0', 535.: 'C1'}
    tt = np.logspace(-6, 4, 200)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))

    # (a) concrete: effective modulus of the 3D specimen for both ages
    for t0, d in data.items():
        c = colours[t0]
        Jb = J_B3(t0 + tt, t0, *Q_LATTICE)
        ax1.semilogx(tt, 1. / (ratio * Jb) / 1e9, '-', color=c, lw=1.5,
                     label=f'B3, loaded at {t0:.0f} days')
        ax1.semilogx(d[:, 0], d[:, 3], 's', color=c, ms=5, mfc='none',
                     label=f'3D lattice, loaded at {t0:.0f} days')
    ax1.axvline(0.01, color='gray', lw=0.8, ls=':')
    ax1.text(0.012, 3, 'E_cm is defined\nfor 0.01 days', fontsize=7, color='gray')
    ax1.set_ylim(0, 60)
    ax1.set_xlabel('loading duration t - t0 [days]')
    ax1.set_ylabel('effective modulus E_eff = 1/J [GPa]')
    ax1.set_title('(a) Concrete under sustained tension')
    ax1.legend(fontsize=7, loc='lower left')
    ax1.grid(True, which='major', alpha=0.3)

    # (b) calibration idea: lattice material is stiffer than the concrete by a
    # constant factor, at all loading durations
    d = data[28.]
    Jb = J_B3(28. + tt, 28., *Q_LATTICE)
    ax2.semilogx(tt, 1. / Jb / 1e9, 'k-', lw=1, label='B3 with lattice q1..q4')
    ax2.semilogx(d[:, 0], d[:, 1], 'o', color='C2', ms=4.5, mfc='none',
                 label='lattice material (single element)')
    ax2.semilogx(tt, 1. / (ratio * Jb) / 1e9, 'k--', lw=1, label=f'B3 with lattice q1..q4 x {ratio:.2f}')
    ax2.semilogx(d[:, 0], d[:, 3], 's', color='C0', ms=5, mfc='none',
                 label='concrete (3D lattice specimen)')
    ax2.set_ylim(0, 70)
    ax2.set_xlabel('loading duration t - t0 [days]')
    ax2.set_ylabel('effective modulus E_eff = 1/J [GPa]')
    ax2.set_title(f'(b) Lattice material vs concrete, loaded at 28 days')
    ax2.legend(fontsize=7, loc='lower left')
    ax2.grid(True, which='major', alpha=0.3)
    fig.tight_layout()
    fig.savefig('effective_modulus.pdf')
    fig.savefig('effective_modulus.png', dpi=150)


if __name__ == '__main__':
    main()
