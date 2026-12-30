# 3D lattice: cracking in tension followed by compression

> ⚠️ **Work in progress.** The material parameters are literature values, not a
> calibration.

3D version of [`lattice-cyclic-2d`](../lattice-cyclic-2d/). Shows how the
plasticity-damage model for lattices (`latticeplastdam`) deals with damage introduced
in tension when the load is reversed to compression. Mechanical analysis only, without
creep and transport. The model is explained in the 2D example.

**Main result:** as in 2D, a cracked specimen recovers most of its stiffness in compression
(88 %) with the parameter `closure`, and only 5 % without it. In tension, both give the same
response.

| Case | Purpose |
|---|---|
| `cyclic` | With `closure`: extended by 20 microns, back to 0, then compressed by 27 microns |
| `cyclic-noclosure` | The same without `closure` |

The specimen is 20 x 30 x 10 mm (x, y, z), loaded along y, with a minimum node distance of 2 mm.
This is the size used in [`lattice-creep-calibration-3d`](../lattice-creep-calibration-3d/). The end
faces stay plane, but can move laterally without friction.

## What differs from 2D

| Parameter | 2D | 3D | Reason |
|---|---|---|---|
| Specimen | 20 x 40 mm, 20 mm thick | 20 x 30 x 10 mm | Shorter run time |
| Lattice modulus `e` | 38.5 GPa | 47.427 GPa | About the same modulus of the specimen |
| Final compression | 36 microns | 27 microns | Same mean strain (-0.0009) |

All other parameters are the same: `a1` 0.296, `a2` 1.e-12, `ft` 1.49 MPa, `fc` 29.9 MPa,
`wf` 27 microns, `ahard` 1.e-4, `angle1` 0.5, `flow` 0.25, `closure` 1.49 MPa (not in
`cyclic-noclosure`).

## Run

`./run.sh` needs `generator`, `qvoronoi`, `converter`, `oofem` (with DSS), `extractor.py` and
Python with numpy and matplotlib. OOFEM has to be a version with the parameter `closure`
(end of December 2026 or later). The two cases run at the same time and take about 9 minutes.
`compare.py` writes `summary.txt` and the figure. `ld.dat` in each folder contains
displacement [m] and force [N].

## Results

![Results](cyclic.png)

Tension is positive.

| | 3D, with `closure` | 3D, without | 2D, with | 2D, without |
|---|---|---|---|---|
| Young's modulus | 31.2 GPa | 31.2 GPa | 30.4 GPa | 30.4 GPa |
| Tensile strength | 1.70 MPa | 1.70 MPa | 1.59 MPa | 1.59 MPa |
| Stress at 20 microns of extension | 0.94 MPa | 0.94 MPa | 1.08 MPa | 1.08 MPa |
| Stress when back at the original length | -2.23 MPa | -0.12 MPa | -2.28 MPa | -0.22 MPa |
| Stress at a mean strain of -0.0009 | -14.2 MPa | -1.53 MPa | -16.8 MPa | -2.53 MPa |
| Stiffness in compression / initial stiffness | 88 % | 5 % | 93 % | 9 % |

The stiffness in compression is the secant between 0 and a mean strain of -0.00015. The
specimens differ in length and the strength parameters are not calibrated for 2D, so that the
values in 2D and 3D can only be compared approximately.

With `closure`, the specimen reaches its peak in compression, -14.3 MPa, at about 25 microns. Without
it, the response stays almost linear up to the end.

Only one random mesh was used, so the scatter is not known.

## Input notes

- `maxiter 5000`: up to 313 iterations are needed in a step when the crack forms.
  Check that `std.out` reports 0 warnings.
- `rtolv` and `manrmsteps`: see the 2D example.

## Referenced by

- (no posts yet)
