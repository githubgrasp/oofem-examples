# Lattice: drying shrinkage, swelling and creep under drying (3D)

> ⚠️ **Work in progress.** The material parameters are literature values, not a
> calibration. Needs `oofem` and `converter` built from OOFEM commit
> `bb64ace16` (29 December 2026) or later.

A 20 x 30 x 10 mm lattice specimen dries over its thickness of 10 mm from two
opposite faces (relative humidity 0.98 to 0.6), and is rewetted after 100 days.
Element size (2 mm) and creep parameters are those of
[`lattice-creep-calibration-3d`](../lattice-creep-calibration-3d/).

## Model

- **Transport** (`latticetransmat`, Voronoi edges): liquid water only, van Genuchten
  retention and Mualem permeability, the unknown is the suction *s*. Humidity from
  Kelvin's equation, h = exp(-s / 135.29 MPa). These are the equations of the
  simplified model of Mainguy et al. (2001), Eq. 24.
- **Mechanics** (`latticeplasticitydamageviscoelastic` with `mps`, Delaunay
  edges): shrinkage and swelling k_sh dh, drying creep from the
  microprestress-solidification theory, cracking.
- **Coupling**: `StaggeredProblem`, one way (transport to mechanics) through
  `couplingnumber`, written by the converter with `#@couplingflag`.

| Case | Purpose |
|---|---|
| `uniform` | High permeability, no load. Strain must be k_sh (h - h0) |
| `drying` | Drying and rewetting, no load |
| `drying-ahard1e-3` | As `drying`, with cracks that hardly close (`ahard` 1.e-3) |
| `drying-loaded` | As `drying`, with 0.3 MPa sustained tension along y |
| `unloading` | 16 single elements, opened and unloaded: 4 values of `ahard`, 4 crack openings |

## Parameters

| Parameter | Value | Source |
|---|---|---|
| k_sh, k3 | 1.9e-3, 25 | Horák and Havlásek (2021), [doi:10.14311/APP.2021.30.0024](https://doi.org/10.14311/APP.2021.30.0024), w/c 0.47 |
| Permeability | 3e-21 m² | Baroghel-Bouny et al. (1999), Table 6, concrete BO (w/c 0.48), fitted to weight loss |
| van Genuchten a, m | 18.6237 MPa, 0.4396 | Same, Table 5, concrete BO (m = 1/b, b = 2.2748), first desorption |
| Water content θs | 0.0924 | Wittmann et al. (2008), as cited in the thesis of C. Fahy (2014). The porosity of BO is 0.122 |

k_sh and k3 are not scaled to the lattice modulus, unlike q1 to q4.

`ahard` controls how much of a crack opening is plastic (permanent) and how much
is damage (closes on unloading). It is 1.e-4 here and 1.e-3 in
`lattice-creep-calibration-3d`. The creep results there are the same with both
values, so they do not determine it. 1.e-4 is an assumption; unloading data from
cyclic tension tests are needed to calibrate it.

## Run

`./run.sh` needs `generator`, `qvoronoi`, `converter`, `oofem` (with DSS) and
Python with numpy, scipy and matplotlib. The four specimen cases run at the same
time and take about 5 minutes. `compare.py` writes `summary.txt`,
`strain.dat` and the figure.

## Results

![Results](shrinkage.png)

- **Uniform humidity:** -722.0 microstrain, equal to k_sh (h - h0).
- **Humidity profiles:** the lattice dries more slowly than the 1D solution
  (`drying1d.py`), by up to 0.019 in mean humidity during drying and 0.037 during rewetting. Part of this comes from the
  time steps: at day 0.5 the difference drops from 0.006 to 0.003 with 12 times
  smaller steps.
- **Shrinkage:** -705 microstrain after 100 days, -722 without cracks and creep.
- **Rewetting:** the unloaded specimen ends 38 microstrain *longer* than it
  started, and 199 longer with `ahard` 1.e-3. The extra length comes from cracks
  that open during drying and do not close fully.
- **Load:** the strain due to 0.3 MPa is 36 microstrain after 100 days, against
  16 for basic creep, and 86 at day 105, after rewetting. This includes
  additional cracking, not only drying creep.

### Crack closure

Permanent share of the opening of a single 2 mm element at zero stress:

| Opening | `ahard` 1.e-2 | 1.e-3 | **1.e-4** | 1.e-5 |
|---|---|---|---|---|
| 1 µm | 93 % | 90 % | **44 %** | 5 % |
| 3 µm | 98 % | 92 % | **24 %** | 3 % |
| 10 µm | 99 % | 74 % | **10 %** | 1 % |
| 30 µm | 99 % | 38 % | **4 %** | 0 % |

The softening curves are practically the same (figure, d). Monotonic tension
does not show the split between plasticity and damage, rewetting does.

### Time steps during rewetting

Strain at day 200 [microstrain]:

| Steps in total | 49 | **60 (used here)** | 86 | 138 |
|---|---|---|---|---|
| `ahard` 1.e-4 | 44 | **38** | 38 | 39 |
| `ahard` 1.e-3 | 163 | **199** | 211 | 217 |

## Limitations

- No vapour diffusion. Mainguy et al. (2001) fitted the weight loss of a cement
  paste, dried from a humidity of 0.87 to 0.5, with liquid transport only. Vapour
  diffusion at constant gas pressure made drying much too fast. This is for first
  drying of uncracked material. Rewetting and cracked concrete are not covered.
- No sorption hysteresis. The van Genuchten parameters are for desorption, but are
  also used for rewetting. The measured hysteresis is considerable.
- Constant temperature, no heat of hydration, no self-desiccation. The example is
  for mature, ordinary concrete.
- `latticetransmat` does not conserve water exactly over large time steps. This
  affects the speed of rewetting, not the final state.
- Cracks do not change the permeability (one-way coupling).
- The specimen still expands slightly over a drying cycle. Concrete usually keeps
  part of its shrinkage, which the model does not include.
- One mesh, small specimen and uniform strength: the scatter is not known. With
  50 x 75 x 10 mm the strain at day 200 was 43 instead of 38 microstrain.

## References

- Baroghel-Bouny, Mainguy, Lassabatere and Coussy (1999), Cement and Concrete Research 29, 1225-1238.
- Mainguy, Coussy and Baroghel-Bouny (2001), Journal of Engineering Mechanics 127(6), 582-592.

## Input notes

- `manrmsteps 1` in the transport problem is essential: with the default the
  matrix is not updated within a step and rewetting diverges.
- `d` is 1.e9 instead of 1.e3 so that the relative convergence check is active in
  SI units. It does not affect the suction.
