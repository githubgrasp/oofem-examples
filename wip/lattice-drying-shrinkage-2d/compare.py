#!/usr/bin/env python3
"""Evaluate the 2D drying shrinkage example.

Checks
  0. elastic/: Young's modulus and Poisson's ratio of the specimen.
  1. uniform/: strain of the specimen = ksh * (h - h0), exact for a lattice in
     which every element has the same free strain.
  2. drying/: humidity profiles over the thickness = independent 1D solution.
Results
  3. drying/ and drying-loaded/: axial strain history, compared with the
     strain ksh * (mean h - h0) of a specimen without cracks and creep, and the
     strain due to the load compared with basic creep (B3).
  4. drying-ahard1e-3/: as drying/, with ahard 1.e-3 instead of 1.e-4.
The results of ../lattice-drying-shrinkage-3d (strain.dat) are plotted for comparison.

Writes strain.dat and shrinkage.png/.pdf.
"""
import os
import re

import numpy as np

import drying1d as d1

L, THICK = 0.030, 0.010          # specimen length (y) and thickness in the drying direction (x) [m]
KSH, H0, H1 = 1.9e-3, 0.98, 0.60
SIG, E_LAT = 0.3e6, 38.5e9       # load [Pa], lattice modulus [Pa]
Q = (1.4920506043e-11, 1.1217810627e-10, 1.3340010064e-12, 4.5641334282e-12)
AGE = 28.
REF3D = '../lattice-drying-shrinkage-3d/strain.dat'


def J_B3(dt, t1=AGE):
    """B3 basic creep compliance of the lattice material [1/Pa]."""
    t = t1 + dt
    r = 1.7 * t1 ** 0.12 + 8.
    Z = t1 ** -0.5 * np.log(1. + dt ** 0.1)
    Qf = 1. / (0.086 * t1 ** (2. / 9.) + 1.21 * t1 ** (4. / 9.))
    return Q[0] + Q[1] * Qf * (1. + (Qf / Z) ** r) ** (-1. / r) + Q[2] * np.log(1. + dt ** 0.1) + Q[3] * np.log(t / t1)


def step_times(case):
    """Times of all steps. The output files round them to 4 digits."""
    with open(f'{case}/oofem.smtm.in') as f:
        return [float(x) for x in re.search(r'prescribedtimes \d+ (.*)', f.read()).group(1).split()]


def output_steps(path):
    """Yield (time, {node: {dof: value}}) for every output step."""
    t, nodes, cur = None, None, None
    with open(path) as f:
        for line in f:
            m = re.match(r'^Output for time\s+([0-9.eE+-]+)', line)
            if m:
                if nodes:
                    yield t, nodes
                t, nodes, cur = float(m.group(1)), {}, None
                continue
            m = re.match(r'^(?:Node|RigidArmNode)\s+(\d+)\s+\(', line)
            if m:
                cur = nodes.setdefault(int(m.group(1)), {})
                continue
            m = re.match(r'^\s+dof\s+(\d+)\s+d\s+(\S+)', line)
            if m and cur is not None:
                cur[int(m.group(1))] = float(m.group(2))
    if nodes:
        yield t, nodes


def strain(case):
    eps = [n[2][2] / L for _, n in output_steps(f'{case}/oofem.sm.out')]
    times = step_times(case)
    assert len(eps) == len(times)
    return np.c_[times, eps]


def coordinates(path):
    xy = {}
    with open(path) as f:
        for line in f:
            if line.startswith('node '):
                w = line.split()
                xy[int(w[1])] = float(w[4]), float(w[5])
    return xy


def elastic():
    """Young's modulus [Pa] and Poisson's ratio (middle third) for 1 MPa along y."""
    xy = coordinates('elastic/oofem.in')
    (_, u), = output_steps('elastic/oofem.out')
    eps_y = u[2][2] / L
    mid = [n for n, c in xy.items() if L / 3 <= c[1] <= 2 * L / 3]
    eps_x = np.polyfit([xy[n][0] for n in mid], [u[n][1] for n in mid], 1)[0]
    return 1.e6 / eps_y, -eps_x / eps_y


def main():
    # 0. elastic specimen
    e_el, nu = elastic()
    ratio = E_LAT / e_el
    print(f'0. elastic specimen: E = {e_el / 1e9:.2f} GPa, nu = {nu:.3f}, E_lattice/E = {ratio:.3f}')

    # 1. uniform humidity
    uni = strain('uniform')
    exact = KSH * (H1 - H0)
    print(f'1. uniform humidity: strain {uni[-1, 1]:.5e}, ksh*dh {exact:.5e}, '
          f'error {(uni[-1, 1] / exact - 1) * 100:+.3f} %')

    # 2. humidity profiles
    depth = {n: c[0] for n, c in coordinates('drying/oofem.tm.in').items()}
    prof = {}
    with open('drying/control.tm.in') as f:
        steps = re.search(r'tsteps_out \{([^}]*)\}', f.read()).group(1).split()
    times = step_times('drying')
    for k, (t_out, nodes) in zip(steps, output_steps('drying/oofem.tm.out'), strict=True):
        t = times[int(k) - 1]
        assert abs(t - t_out) < 0.06
        z = np.array([min(depth[n], THICK - depth[n]) for n in nodes])
        h = d1.humidity(np.array([v[11] for v in nodes.values()]))
        prof[t] = (z, h)
    z1, _, ref = d1.solve(prof)
    print('2. humidity over the depth, lattice against 1D solution')
    for t, (z, h) in prof.items():
        inside = z > 1.e-6
        err = h[inside] - np.interp(z[inside], z1, ref[t])
        print(f'   t = {t:6.2f} d: mean difference {err.mean():+.4f}, rms {np.sqrt((err ** 2).mean()):.4f}')

    # 3. strain histories
    dry, load, plast = strain('drying'), strain('drying-loaded'), strain('drying-ahard1e-3')
    times = dry[:, 0]
    zz, dz, hh = d1.solve(times)
    mean_h = np.array([np.sum(hh[t] * dz) / d1.H for t in times])
    free = KSH * (mean_h - H0)
    diff = load[:, 1] - dry[:, 1]
    basic = SIG * ratio * J_B3(times)
    np.savetxt('strain.dat', np.c_[times, mean_h, dry[:, 1], free, load[:, 1], diff, basic, plast[:, 1]], fmt='%.6e',
               header='t[d] mean_h strain_drying ksh*(mean_h-h0) strain_drying_loaded load_strain basic_creep_B3 strain_drying_ahard1e-3')
    print('3. strains in microstrain')
    print('   (4. = drying with ahard 1.e-3)')
    print('   t [d]   mean h   drying   ksh*dh   loaded-unloaded   basic creep       4.')
    for t in (1e-6, 1., 5., 20., 100., 101., 105., 200.):
        i = np.argmin(abs(times - t))
        print(f'   {times[i]:6.1f}  {mean_h[i]:6.3f}  {dry[i, 1] * 1e6:7.1f}  {free[i] * 1e6:7.1f}  '
              f'{diff[i] * 1e6:10.2f}  {basic[i] * 1e6:14.2f}  {plast[i, 1] * 1e6:7.1f}')

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(11, 8))
    ax = ax.ravel()
    for c, t in enumerate(t for t in prof if t <= 100.):
        z, h = prof[t]
        ax[0].plot(z * 1e3, h, '.', ms=3, color=f'C{c}', alpha=0.6, rasterized=True)
        ax[0].plot(z1 * 1e3, ref[t], '-', color=f'C{c}', label=f'{t:.0f} days')
    ax[0].set(xlabel='depth from drying face [mm]', ylabel='relative humidity [-]',
              title='(a) Drying: lattice (dots), 1D (lines)')
    ax[0].set_ylim(0.58, 0.95)
    ax[0].legend(fontsize=8, loc='upper center', ncol=4)
    ax[1].plot(times, dry[:, 1] * 1e6, 'o-', ms=3, label='2D lattice, ahard 1.e-4')
    ax[1].plot(times, plast[:, 1] * 1e6, 's-', ms=3, color='C3', label='2D lattice, ahard 1.e-3')
    ax[1].axhline(0., color='0.5', lw=0.8)
    ax[1].plot(times, free * 1e6, 'k--', lw=1, label=r'$k_{sh}(\bar{h}-h_0)$')
    ax[1].set(xlabel='drying time [days]', ylabel='axial strain [microstrain]', title='(b) Shrinkage and swelling')
    ax[1].legend(fontsize=8)
    ax[2].plot(times, diff * 1e6, 'o-', ms=3, color='C1', label='drying: loaded minus unloaded')
    ax[2].plot(times, basic * 1e6, 'k--', lw=1, label='basic creep (B3)')
    ax[2].set(xlabel='drying time [days]', ylabel='strain due to 0.3 MPa [microstrain]', title='(c) Creep under drying')
    ax[2].legend(fontsize=8, loc='center right')
    ax[3].plot(times, dry[:, 1] * 1e6, 'o-', ms=3, label='2D, ahard 1.e-4')
    ax[3].plot(times, plast[:, 1] * 1e6, 's-', ms=3, color='C3', label='2D, ahard 1.e-3')
    if os.path.exists(REF3D):
        ref3 = np.loadtxt(REF3D)
        ax[3].plot(ref3[:, 0], ref3[:, 2] * 1e6, '--', color='C0', label='3D, ahard 1.e-4')
        ax[3].plot(ref3[:, 0], ref3[:, 7] * 1e6, '--', color='C3', label='3D, ahard 1.e-3')
    ax[3].axhline(0., color='0.5', lw=0.8)
    ax[3].set(xlim=(98., 112.), xlabel='drying time [days]', ylabel='axial strain [microstrain]',
              title='(d) Rewetting, 2D and 3D')
    ax[3].legend(fontsize=8, loc='lower right')
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig('shrinkage.png', dpi=150)
    fig.savefig('shrinkage.pdf')


if __name__ == '__main__':
    main()
