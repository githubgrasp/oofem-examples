#!/usr/bin/env python3
"""Evaluate the drying shrinkage example.

Checks
  1. uniform/: strain of the specimen = ksh * (h - h0), exact for a lattice in
     which every element has the same free strain.
  2. drying/: humidity profiles over the thickness = independent 1D solution.
Results
  3. drying/ and drying-loaded/: axial strain history, compared with the
     strain ksh * (mean h - h0) of a specimen without cracks and creep, and the
     strain due to the load compared with basic creep (B3).
  4. drying-ahard1e-3/: as drying/, with ahard 1.e-3 instead of 1.e-4.
  5. unloading/: permanent share of a crack opening in single elements.

Writes strain.dat and shrinkage.png/.pdf.
"""
import re

import numpy as np

import drying1d as d1

L, THICK = 0.030, 0.010          # specimen length (y) and thickness (z) [m]
KSH, H0, H1 = 1.9e-3, 0.98, 0.60
SIG, RATIO = 0.3e6, 1.520        # load [Pa]; E/E_el from lattice-creep-calibration-3d
Q = (1.2112077142656e-11, 9.1063257035889e-11, 1.0829071783101e-12, 3.7050443204172e-12)
AGE = 28.
# unloading/: element length [m], ahard (materials) and crack openings [m]
L_ELEM = 2.e-3
AHARD = ('1.e-2', '1.e-3', '1.e-4', '1.e-5')
OPENING = (1.e-6, 3.e-6, 10.e-6, 30.e-6)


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


def unloading():
    """Print the permanent share of the opening, return the curves for 10 microns."""
    stress, plastic, e = {}, {}, None
    with open('unloading/oofem.out') as f:
        for line in f:
            m = re.match(r'^element\s+(\d+)\s+\(', line)
            if m:
                e = int(m.group(1))
            m = re.search(r'latticestress\s+(\S+)', line)
            if m:
                stress.setdefault(e, []).append(float(m.group(1)))
            m = re.search(r'plasticStrains\s+(\S+)', line)
            if m:
                plastic.setdefault(e, []).append(float(m.group(1)))
    curves = {}
    print('5. single element: permanent share of the opening [%], plastic share in brackets')
    print('   opening ' + ''.join(f'{"ahard " + a:>16}' for a in AHARD))
    for j, w in enumerate(OPENING):
        text = f'   {w * 1e6:4.0f} um '
        u = np.interp(np.arange(120), (0, 39, 119), (0., w, 0.))
        for i, a in enumerate(AHARD):
            s, p = np.array(stress[4 * i + j + 1]), plastic[4 * i + j + 1]
            assert len(s) == len(p) == 120
            k = next(k for k in range(40, 120) if s[k] <= 0.)
            res = u[k - 1] + (u[k] - u[k - 1]) * s[k - 1] / (s[k - 1] - s[k])
            text += f'{100 * res / w:9.0f} ({100 * p[39] * L_ELEM / w:3.0f}) '
            if j == 2:
                curves[a] = np.r_[u[:k], res], np.r_[s[:k], 0.]
        print(text)
    return curves


def node_depth(path):
    z = {}
    with open(path) as f:
        for line in f:
            if line.startswith('node '):
                w = line.split()
                z[int(w[1])] = float(w[6])
    return z


def main():
    # 1. uniform humidity
    uni = strain('uniform')
    exact = KSH * (H1 - H0)
    print(f'1. uniform humidity: strain {uni[-1, 1]:.5e}, ksh*dh {exact:.5e}, '
          f'error {(uni[-1, 1] / exact - 1) * 100:+.3f} %')

    # 2. humidity profiles
    depth = node_depth('drying/oofem.tm.in')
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
    basic = SIG * RATIO * J_B3(times)
    np.savetxt('strain.dat', np.c_[times, mean_h, dry[:, 1], free, load[:, 1], diff, basic, plast[:, 1]], fmt='%.6e',
               header='t[d] mean_h strain_drying ksh*(mean_h-h0) strain_drying_loaded load_strain basic_creep_B3 strain_drying_ahard1e-3')
    print('3. strains in microstrain')
    print('   (4. = drying with ahard 1.e-3)')
    print('   t [d]   mean h   drying   ksh*dh   loaded-unloaded   basic creep       4.')
    for t in (1e-6, 1., 5., 20., 100., 101., 105., 200.):
        i = np.argmin(abs(times - t))
        print(f'   {times[i]:6.1f}  {mean_h[i]:6.3f}  {dry[i, 1] * 1e6:7.1f}  {free[i] * 1e6:7.1f}  '
              f'{diff[i] * 1e6:10.2f}  {basic[i] * 1e6:14.2f}  {plast[i, 1] * 1e6:7.1f}')
    curves = unloading()

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(11, 8))
    ax = ax.ravel()
    for c, t in enumerate(t for t in prof if t <= 100.):
        z, h = prof[t]
        ax[0].plot(z * 1e3, h, '.', ms=1, color=f'C{c}', alpha=0.25, rasterized=True)
        ax[0].plot(z1 * 1e3, ref[t], '-', color=f'C{c}', label=f'{t:.0f} days')
    ax[0].set(xlabel='depth from drying face [mm]', ylabel='relative humidity [-]',
              title='(a) Drying: lattice (dots), 1D (lines)')
    ax[0].set_ylim(0.58, 0.95)
    ax[0].legend(fontsize=8, loc='upper center', ncol=4)
    ax[1].plot(times, dry[:, 1] * 1e6, 'o-', ms=3, label='3D lattice, ahard 1.e-4')
    ax[1].plot(times, plast[:, 1] * 1e6, 's-', ms=3, color='C3', label='3D lattice, ahard 1.e-3')
    ax[1].axhline(0., color='0.5', lw=0.8)
    ax[1].plot(times, free * 1e6, 'k--', lw=1, label=r'$k_{sh}(\bar{h}-h_0)$')
    ax[1].set(xlabel='drying time [days]', ylabel='axial strain [microstrain]', title='(b) Shrinkage and swelling')
    ax[1].legend(fontsize=8)
    ax[2].plot(times, diff * 1e6, 'o-', ms=3, color='C1', label='drying: loaded minus unloaded')
    ax[2].plot(times, basic * 1e6, 'k--', lw=1, label='basic creep (B3)')
    ax[2].set(xlabel='drying time [days]', ylabel='strain due to 0.3 MPa [microstrain]', title='(c) Creep under drying')
    ax[2].legend(fontsize=8, loc='center right')
    for a, (u, s) in curves.items():
        ax[3].plot(u * 1e6, s * 1e-6, label=f'ahard {a}')
    ax[3].set(xlabel=r'elongation [$\mu$m]', ylabel='stress [MPa]', title='(d) Single element, opened and unloaded')
    ax[3].legend(fontsize=8)
    for a in ax:
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig('shrinkage.png', dpi=150)
    fig.savefig('shrinkage.pdf')


if __name__ == '__main__':
    main()
