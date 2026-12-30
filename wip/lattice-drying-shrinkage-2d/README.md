# 2D lattice: drying shrinkage, swelling and drying creep

> ⚠️ **Work in progress.** The material parameters are literature values, not a
> calibration. Needs `oofem` and `converter` built from OOFEM commit
> `a8e3a619d` (30 December 2026) or later.

2D version of [`lattice-drying-shrinkage-3d`](../lattice-drying-shrinkage-3d/), which
runs in seconds instead of minutes. A 10 x 30 mm lattice specimen, 20 mm thick, dries
from its two long sides (relative humidity 0.98 to 0.6), and is rewetted after 100 days.
It is the plane through the 3D specimen spanned by the drying direction (here x)
and the loading direction (y). Element size (2 mm), load, humidity history and time
steps are the same as in 3D.

## Model

See the 3D example for the transport and mechanical models and the sources of the
parameters. Coupling is one way, from transport (`latticemt2D`, Voronoi edges) to
mechanics (`lattice2D`, Delaunay edges).

| Case | Purpose |
|---|---|
| `elastic` | 1 MPa tension along y. Checks the calibration of the lattice modulus |
| `uniform` | High permeability, no load. Strain must be k_sh (h - h0) |
| `drying` | Drying and rewetting, no load |
| `drying-ahard1e-3` | As `drying`, with cracks that hardly close (`ahard` 1.e-3) |
| `drying-loaded` | As `drying`, with 0.3 MPa sustained tension along y |

The single element study (`unloading`) of the 3D example is not repeated, as it does
not depend on the dimension.

## What differs from 3D

| Parameter | 3D | 2D | Reason |
|---|---|---|---|
| Lattice modulus `e` | 47.427 GPa | 38.5 GPa | Specimen modulus of 31.0 GPa in both |
| `a1` | 0.296 | 0.296 | Gives a Poisson's ratio of 0.2 in 2D as well |
| `q1` to `q4` | | 3D values x 47.427/38.5 | Same creep of the specimen |
| `maxiter` (mechanics) | 200 | 5000 | See input notes |

Over eight random meshes, the specimen modulus is 0.805 of the lattice modulus
(standard deviation 0.015) and Poisson's ratio 0.20 (0.03). Both depend on the element
size: with 1 mm they are 0.781 and 0.235, so `e` and `a1` have to be recalibrated if `#@diam`
is changed. The strength parameters `ft`, `fc` and `wf` are those of the 3D example and were
not recalibrated for 2D.

## Run

`./run.sh` needs `generator`, `qvoronoi`, `converter`, `oofem` (with DSS) and Python
with numpy, scipy and matplotlib. It takes about 20 seconds. `compare.py` writes
`summary.txt`, `strain.dat` and the figure.

## Results

![Results](shrinkage.png)

- **Elastic specimen:** E = 31.26 GPa, Poisson's ratio 0.188 for the mesh used here.
- **Uniform humidity:** -722.0 microstrain, equal to k_sh (h - h0).
- **Humidity profiles:** the lattice dries more slowly than the 1D solution
  (`drying1d.py`), by up to 0.030 in mean humidity during drying and 0.036 during
  rewetting. With 1 mm elements this drops to 0.015 and 0.007.

Axial strain in microstrain:

| Day | `ahard` 1.e-4, 2D | 3D | `ahard` 1.e-3, 2D | 3D | Due to 0.3 MPa, 2D | 3D |
|---|---|---|---|---|---|---|
| 5 | -394 | -407 | -379 | -403 | 21 | 20 |
| 100 | -700 | -705 | -652 | -690 | 39 | 36 |
| 101 | -376 | -294 | -185 | -230 | 80 | 70 |
| 105 | 35 | 33 | 227 | 192 | 88 | 85 |
| 200 | 38 | 38 | 228 | 194 | 95 | 92 |

2D and 3D agree well at the end of drying and after rewetting with `ahard` 1.e-4. With
`ahard` 1.e-3, the 2D specimen shrinks less and keeps more of its crack opening. The largest
differences are on day 101, while the specimen is being rewetted and the strain changes quickly.

### Scatter and element size

Six random meshes (seeds -1 to -6), mean and standard deviation in microstrain:

| Day | `ahard` 1.e-4 | `ahard` 1.e-3 |
|---|---|---|
| 100 | -701 ± 1 | -654 ± 2 |
| 101 | -366 ± 6 | -184 ± 7 |
| 200 | 37 ± 4 | 226 ± 13 |

The 3D results for `ahard` 1.e-3 lie outside this scatter, but are from a single mesh.
With 1 mm elements (`ahard` 1.e-4, `e` and `a1` unchanged) the strain is -707 on day 100, -241 on
day 101 and 38 on day 200. The strains on day 101 therefore depend on the element size.
The scatter of `drying-loaded` was not determined.

## Limitations

- Those of the 3D model: no vapour diffusion, no sorption hysteresis, constant
  temperature, and cracks do not change the permeability.
- Nothing varies over the thickness of 20 mm. Cracks run through the thickness, and drying
  cracks in the plane normal to the loading direction are represented only as lines.
- With 2 mm elements there are only about five nodes over the drying width.

## Input notes

- `maxiter 5000`: `latticeplasticitydamageviscoelastic` has no 2D version of the secant
  stiffness, so that the 2D analysis iterates with the elastic stiffness. With 200 iterations
  several steps do not converge, and `StaggeredProblem` continues with only a warning.
  Check that `std.out` reports 0 warnings. Tightening `rtolv` from 1.e-4 to 1.e-5 does not change
  the strains.
- The converter is run twice. The coupling numbers are written only by `#@grid 2dSMTM`, but
  there `#@nodebc` would also be applied to the mechanical nodes on the drying faces. The
  transport input is therefore written again with `#@grid 2dTM`. The numbering of the two is identical.
- `manrmsteps 1` and `d` 1.e9 in the transport problem: see the 3D example.

## Referenced by

- (no posts yet)
