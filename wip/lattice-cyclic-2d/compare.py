#!/usr/bin/env python3
"""Evaluate the 2D cyclic loading example (tension first, then compression),
with and without the parameter closure.

Writes summary.txt (through run.sh) and cyclic.png/.pdf. Tension is positive.
"""
import numpy as np

AREA, L = 0.02 * 0.02, 0.04              # section [m2] and length [m] of the specimen
CASES = {'cyclic': 'with closure', 'cyclic-noclosure': 'without closure'}


def specimen(case):
    """Displacement [microns] and mean stress [MPa], one value per step."""
    d = np.loadtxt(f'{case}/ld.dat')
    assert len(d) == 320, f'{case}: analysis is not complete'
    return d[:, 0] * 1e6, d[:, 1] / AREA * 1e-6


def main():
    data = {c: specimen(c) for c in CASES}
    print('specimen 20 x 40 mm, 20 mm thick, stresses in MPa')
    print('                      E [GPa]   peak in tension   at +20 um   closed   at -36 um   lowest   stiffness ratio')
    for c, label in CASES.items():
        u, s = data[c]
        E = s[1] / u[1] * L * 1e3        # step 1 is at t = 0, step 2 is elastic
        # secant stiffness in compression between 0 and -6 microns, over the initial one
        u2, s2 = u[200:], s[200:]
        j = np.argmin(abs(u2 + 6.))
        ratio = (s2[j] - s2[0]) / (u2[j] - u2[0]) / (s[1] / u[1])
        print(f'   {label:16s}   {E:6.2f}   {s.max():15.2f}   {s[100]:9.2f}   {s[200]:6.2f}   {s[-1]:9.2f}   {s.min():6.2f}   {100 * ratio:13.1f} %')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.5))
    for a in ax:
        for (c, label), col in zip(CASES.items(), ('C0', 'C3')):
            a.plot(*data[c], color=col, label=label)
        a.axhline(0., color='0.5', lw=0.8)
        a.axvline(0., color='0.5', lw=0.8)
        a.set(xlabel=r'elongation of the specimen [$\mu$m]', ylabel='mean stress [MPa]')
        a.grid(alpha=0.3)
        a.legend(fontsize=9, loc='lower right')
    ax[0].set_title('(a) Complete loading history')
    ax[1].set(title='(b) Tension and crack closure', xlim=(-8., 21.), ylim=(-5., 2.))
    fig.tight_layout()
    fig.savefig('cyclic.png', dpi=150)
    fig.savefig('cyclic.pdf')


if __name__ == '__main__':
    main()
