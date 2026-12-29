#!/usr/bin/env python3
"""Specimen Young's modulus and Poisson's ratio from a 3D lattice tension run.

Usage: python3 elastic_props.py <dir> [stress_Pa] [step]

Reads node coordinates from <dir>/oofem.in and nodal displacements of time
step <step> (default: last) from <dir>/oofem.out. The axial strain eps_y is
taken from control vertex 2 (end face y = L follows it in y). The lateral
strains eps_x and eps_z are least-squares slopes of u_x(x) and u_z(z) over
the nodes of the middle third of the specimen (y in [L/3, 2L/3]), so the end
faces do not influence them.

Prints E = sigma / eps_y and nu = -(eps_x + eps_z) / (2 eps_y).
"""
import re
import sys

import numpy as np

L = 0.030  # specimen length along y [m]


def read_coords(path):
    coords = {}
    with open(path) as f:
        for line in f:
            m = re.match(r'^(?:node|rigidarmnode)\s+(\d+)\s+coords\s+3\s+(\S+)\s+(\S+)\s+(\S+)', line)
            if m:
                coords[int(m.group(1))] = tuple(float(m.group(i)) for i in (2, 3, 4))
    return coords


def read_displacements(path, step=None):
    """Return {step: {node: [ux, uy, uz]}} for the requested step (or last)."""
    steps = {}
    cur = None
    node = None
    with open(path) as f:
        for line in f:
            m = re.match(r'^Output for time\s+(\S+)', line)
            if m:
                cur = {}
                steps[len(steps) + 1] = cur
                node = None
                continue
            m = re.match(r'^Node\s+(\d+)\s+\(', line)
            if m and cur is not None:
                node = int(m.group(1))
                cur[node] = [0.0, 0.0, 0.0]
                continue
            m = re.match(r'^\s+dof\s+([123])\s+d\s+(\S+)', line)
            if m and node is not None:
                cur[node][int(m.group(1)) - 1] = float(m.group(2))
    if not steps:
        sys.exit(f'no output steps found in {path}')
    return steps[step if step else max(steps)]


def props(d, stress, step=None):
    coords = read_coords(f'{d}/oofem.in')
    disp = read_displacements(f'{d}/oofem.out', step)
    eps_y = disp[2][1] / L
    mid = [n for n, c in coords.items() if L / 3 <= c[1] <= 2 * L / 3 and n in disp]
    x = np.array([coords[n][0] for n in mid])
    z = np.array([coords[n][2] for n in mid])
    ux = np.array([disp[n][0] for n in mid])
    uz = np.array([disp[n][2] for n in mid])
    eps_x = np.polyfit(x, ux, 1)[0]
    eps_z = np.polyfit(z, uz, 1)[0]
    E = stress / eps_y
    nu = -(eps_x + eps_z) / (2 * eps_y)
    return E, nu, eps_x, eps_y, eps_z, len(mid)


if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else '.'
    stress = float(sys.argv[2]) if len(sys.argv) > 2 else 1.e6
    step = int(sys.argv[3]) if len(sys.argv) > 3 else None
    E, nu, ex, ey, ez, n = props(d, stress, step)
    print(f'nodes in middle third: {n}')
    print(f'eps_x = {ex:.4e}  eps_y = {ey:.4e}  eps_z = {ez:.4e}')
    print(f'E  = {E / 1e9:.2f} GPa')
    print(f'nu = {nu:.3f}  (x: {-ex / ey:.3f}, z: {-ez / ey:.3f})')
