#!/usr/bin/env python3
"""Evaluate the cyclic loading example (tension first, then compression).

  1. elements/: single elements, opened by different amounts, closed and
     compressed, for two values of ahard.
  2. cyclic*/ and compression*/: the same for a specimen, with and without
     closure, compared with compression without previous cracking.

Writes summary.txt (through run.sh) and cyclic.png/.pdf. Tension is positive.
"""
import re

import numpy as np

OPENING = (0, 3, 10, 27, 80)             # openings in elements/oofem.in [microns]
AHARD = {'1.e-4': '', '1.e-3': '-ahard1e-3'}
LE = 2.e-3                               # length of the single elements [m]
AREA, L = 0.02 * 0.02, 0.04              # section [m2] and length [m] of the specimen


def elements():
    """{element: (stress [MPa], damage)}, one value per step."""
    stress, damage, e = {}, {}, None
    with open('elements/oofem.out') as f:
        for line in f:
            m = re.match(r'^element\s+(\d+)\s+\(', line)
            if m:
                e = int(m.group(1))
            m = re.search(r'\slatticestress\s+(\S+)', line)
            if m:
                stress.setdefault(e, []).append(float(m.group(1)) * 1e-6)
            m = re.search(r'\sdamage (\S+),', line)
            if m:
                damage.setdefault(e, []).append(float(m.group(1)))
    return {k: (np.array(stress[k]), np.array(damage[k])) for k in stress}


def specimen(case):
    """Displacement [microns] and mean stress [MPa]."""
    d = np.loadtxt(f'{case}/ld.dat')
    return d[:, 0] * 1e6, d[:, 1] / AREA * 1e-6


def slope(u, s, b):
    """Secant slope of s(u) from u = 0 to u = b < 0 in the final 120 compression steps."""
    u, s = u[-120:], s[-120:]
    j = np.argmin(abs(u - b))
    return (s[j] - s[0]) / (u[j] - u[0])


def main():
    el = elements()
    step = np.arange(400)                # step 1 is at t = 0
    curves = {}
    print('1. single elements (length 2 mm)')
    print('   ahard   opening   damage   stress closed   stress at -2 um   stiffness ratio')
    for i, a in enumerate(AHARD):
        for j, w in enumerate(OPENING):
            s, om = el[5 * i + j + 1]
            assert len(s) == len(om) == 400
            u = np.interp(step, (0, 100, 200, 400), (0, w, 0, -6))
            curves[a, w] = u, s
            k0, k1, k2 = 200, np.argmin(abs(u[200:] + 0.5)) + 200, np.argmin(abs(u[200:] + 2.)) + 200
            if j == 0:
                ref = (s[k1] - s[k0]) / (u[k1] - u[k0])
            ratio = (s[k1] - s[k0]) / (u[k1] - u[k0]) / ref
            print(f'   {a}  {w:4d} um   {om[-1]:.4f}   {s[k0]:8.2f} MPa    {s[k2]:8.2f} MPa   {100 * ratio:9.2f} %')
            assert abs(om[-1] - om[100]) < 1e-6 or w == 0   # damage does not grow in compression

    print('2. specimen 20 x 40 mm')
    print('   ahard   closure   E [GPa]   ft [MPa]   closed   at -36 um   not cracked   stiffness ratio')
    spec = {}
    for a, suffix in AHARD.items():
        uc, sc = specimen('compression' + suffix)
        E = slope(uc, sc, -3.) * L * 1e3
        for closure, end in (('yes', ''), ('no', '-noclosure')):
            u, s = specimen('cyclic' + suffix + end)
            spec[a, closure] = u, s
            ratio = slope(u, s, -6.) / slope(uc, sc, -6.)
            print(f'   {a}   {closure:7s}  {E:6.2f}    {s.max():6.2f}   {s[200]:7.2f}   {s[-1]:8.2f}    {sc[-1]:9.2f}   {100 * ratio:12.1f} %')
        spec[a, 'compression'] = uc, sc

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 2, figsize=(11, 12))
    ax = ax.ravel()
    for n, a in enumerate(AHARD):
        for j, w in enumerate(OPENING):
            u, s = curves[a, w]
            ax[n].plot(u, s, color='k' if w == 0 else f'C{j - 1}', ls='--' if w == 0 else '-',
                       label='not cracked' if w == 0 else rf'opened by {w} $\mu$m')
        ax[n].set(xlim=(-6., 12.), ylim=(-32., 4.), xlabel=r'elongation [$\mu$m]', ylabel='stress [MPa]',
                  title=f'({"ab"[n]}) Single element, ahard {a}')
        ax[n].legend(fontsize=8, loc='lower right')
    for n, a in enumerate(AHARD):
        for m in (2 + n, 4 + n):
            for key, c, ls, label in (('yes', 'C0', '-', 'cracked first, with closure'),
                                      ('no', 'C3', '-', 'cracked first, without closure'),
                                      ('compression', 'k', '--', 'compression only, with closure')):
                if m < 4 or key != 'compression':
                    ax[m].plot(*spec[a, key], color=c, ls=ls, label=label)
            ax[m].set(xlabel=r'elongation of the specimen [$\mu$m]', ylabel='mean stress [MPa]')
            ax[m].legend(fontsize=8, loc='lower right')
        ax[2 + n].set(title=f'({"cd"[n]}) Specimen, ahard {a}', ylim=(-25., 3.))
        ax[4 + n].set(title=f'({"ef"[n]}) Specimen, tension and crack closure, ahard {a}', xlim=(-10., 21.), ylim=(-5., 2.))
    for x in ax:
        x.axhline(0., color='0.5', lw=0.8)
        x.axvline(0., color='0.5', lw=0.8)
        x.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig('cyclic.png', dpi=150)
    fig.savefig('cyclic.pdf')


if __name__ == '__main__':
    main()
