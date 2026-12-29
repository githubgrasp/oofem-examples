# 3D lattice: calibration for elasticity and basic creep in direct tension

Calibration of the 3D lattice model `latticeplasticitydamageviscoelastic`
(damage-plasticity in series with the MPS creep model) for elasticity and
basic creep, on a 30 x 20 x 10 mm direct tension specimen. This is a smaller
version of the 75 x 50 x 10 mm specimen used for this purpose in Aldellaa and
Grassl (2026) and Aldellaa et al. (2022), so that the example runs in less than
a minute. The concrete is mix `wc0p45` of Aldellaa and Grassl (2026).

The results are shown as the **effective modulus** E_eff(t, t0) = 1/J(t, t0):
the sustained stress divided by the total strain after the load has been held
from age t0 to age t. It is the stiffness that the concrete appears to have
under a long-term load. Two ages at loading are compared: 28 days, the
standard age, and 535 days, the age at which the corrosion tests on mix
`wc0p45` started in Aldellaa and Grassl (2026).

The example only covers the linear (uncracked) range. It doubles as a code
check, because the creep response has a known answer:

1. **MPS reproduces B3.** For a single lattice element under constant stress,
   the compliance must follow the B3 basic creep compliance function J(t, t0)
   evaluated with the lattice creep parameters q1 to q4.
2. **The lattice is linear viscoelastic.** Every element creeps with the same
   compliance function, and the shear-to-normal stiffness ratio `a1` does not
   change with time. The specimen compliance is then the element compliance
   scaled by the elastic stiffness ratio E/E_el, where E is the lattice input
   modulus and E_el the specimen modulus from the elastic run. Poisson's ratio
   stays constant during creep.

## Calibration steps

| step | what | where |
|------|------|-------|
| 1 | `E` and `a1` of the lattice so that the specimen has E_cm = 31.0 GPa (fib MC2010 for f_cm = 29.9 MPa) and nu = 0.2 | `elastic/` |
| 2 | q1 to q4 from the Bazant and Baweja formulae, then all four scaled by the same factor so that the lattice material has the modulus E of step 1 | `single-t28/`, `single-t535/` |
| 3 | 3D specimen with creep, load held from an age of 28 or 535 days | `creep-t28/`, `creep-t535/` |

The scaling in step 2 is the key idea: the lattice material is stiffer than
the specimen (E = 47.427 GPa vs E_cm = 31.0 GPa, a factor of 1.53), so the
compliance of the lattice material is scaled down by the same factor. The
specimen then returns the B3 compliance of the concrete.

## Reproduce

With the public Docker image (no compilation needed):

```bash
git clone https://github.com/githubgrasp/oofem-examples.git
cd oofem-examples/wip/lattice-creep-calibration-3d
docker run --rm -v "$PWD":/work ghcr.io/githubgrasp/oofem-public:latest bash run.sh
```

The run takes less than a minute; the two 3D creep analyses (690 nodes,
4068 elements, 30 time steps each) take most of it. `bash clean.sh` removes
everything generated.

`run.sh` runs:

```bash
(cd single-t28 && oofem -f oofem.in)                      # single element, creep
(cd single-t535 && oofem -f oofem.in)
generator mesh.in                                         # elastic/, creep-t28/,
qvoronoi p Fv < nodes.dat > voronoi.dat                   #   creep-t535/: same mesh
converter control.in nodes.dat voronoi.dat               #   (same seed) -> oofem.in
(cd elastic && oofem -f oofem.in)                         # 3D specimen, elastic
(cd creep-t28 && oofem -f oofem.in)                       # 3D specimen, creep
(cd creep-t535 && oofem -f oofem.in)
python3 elastic_props.py elastic                          # E and nu
python3 compare.py                                        # -> effective_modulus.dat/.pdf/.png
```

## Results

![Effective modulus under sustained tension](effective_modulus.png)

**Effective modulus of the concrete (panel a).** Effective modulus of the 3D
specimen [GPa] for the two ages at loading:

| loading duration [days] | 1e-6 | 0.01 | 1 | 100 | 10000 |
|---|---|---|---|---|---|
| loaded at 28 days | 41.4 | 31.2 | 26.4 | 19.3 | 12.8 |
| loaded at 535 days | 50.1 | 45.1 | 42.2 | 37.6 | 22.9 |

- The Young's modulus of concrete depends on how long the load acts. E_cm
  (31.0 GPa here) is, by the convention of the B3 model, the effective modulus
  for a loading duration of 0.01 days. For a very short load the concrete is
  about 30 % stiffer.
- Under a load held for about 30 years (10000 days), the concrete loaded at
  28 days behaves as if its modulus were 12.8 GPa, about 40 % of E_cm.
- Concrete loaded at 535 days is stiffer (aging) and creeps less: after 100
  days of loading it still has 83 % of its 0.01-day modulus, against 62 % for
  concrete loaded at 28 days.

**Calibration (panel b).** The lattice material (single element) follows B3
with the lattice parameters q1 to q4; the 3D specimen is softer by the
constant factor E/E_el = 1.52 at all loading durations. This is why scaling
q1 to q4 by the same factor as the elastic modulus is enough to calibrate
creep: the factor between lattice material and concrete found in the elastic
step carries over unchanged to creep.

**Elasticity (step 1).** With the calibrated parameters of Aldellaa and Grassl
(2026), E = 47.427 GPa and a1 = 0.296, the specimen gives:

| | E [GPa] | nu (mean) | nu across width (20 mm) | nu through thickness (10 mm) |
|---|---|---|---|---|
| this mesh (seed -1) | 31.21 | 0.172 | 0.185 | 0.159 |
| six meshes (seeds -1 to -6), mean | 30.82 | 0.177 | 0.194 | 0.160 |
| target | 31.0 | 0.2 | 0.2 | 0.2 |

The mean E is within 0.6 % of the target. Single meshes give 30.3 to 31.2 GPa, as
the specimen is small. Poisson's ratio across the width is close to
0.2, but the lateral contraction through the 10 mm thickness is smaller, so
the mean is 0.177. With a minimum node distance of 2 mm the thickness is only
about five nodes deep, and the lattice is stiffer laterally near free
surfaces. Lowering `a1` raises nu (a1 = 0.22 gives a mean nu of 0.199 for seed -1), but
also lowers E, so `E` would have to be recalibrated with it.

**Code check.** Error of the OOFEM effective modulus relative to its target
(B3 for the single element, B3 divided by E/E_el for the 3D specimen):

| loading duration [days] | 0.001 | 1 | 100 | 10000 |
|---|---|---|---|---|
| loaded at 28 days | -0.1 % | -0.2 % | 0.0 % | +1.0 % |
| loaded at 535 days | 0.0 % | 0.0 % | -0.1 % | +0.6 % |

- The single element and the 3D specimen have the same error at every time,
  so the specimen is exactly E/E_el = 1.520 times softer than the lattice
  material throughout, as expected for a linear lattice.
- The remaining error, up to 1 % at long times, comes from approximating the
  B3 compliance by a Kelvin chain in MPS. At the load step itself (1e-6
  days) the error is +2.1 % for loading at 28 days and +0.7 % at 535 days.
- Poisson's ratio of the specimen does not change during creep, for both
  ages (0.172 mean, 0.185 across the width, 0.159 through the thickness).
- Since E_el (31.21 GPa) is close to E_cm (31.0 GPa), the specimen is also
  within 0.7 % of the B3 effective modulus of the concrete (scaling factor
  1.530 in the paper).

## Inputs you can edit

| file | knobs to play with |
|------|--------------------|
| `elastic/control.in` | lattice `e`, `a1` (step 1) |
| `elastic/mesh.in`, `creep-t*/mesh.in` | minimum node distance (`#@diam`, also in `control.in`), seed (`#@ranint`); keep all three identical so the cases share the mesh |
| `single-t*/oofem.in`, `creep-t*/control.in` | creep parameters `q1` to `q4`, age at loading (`relMatAge`), stress (`NodalLoad`), time steps (`PiecewiseLinFunction 3`) |
| `compare.py` | ages at loading `AGES`, lattice modulus `E_LAT` and target `E_CM`; `Q_LATTICE` is set in `b3.py` |

## Notes on the input files

These are easy to get wrong when setting up creep analyses with
`NonLinearStatic`:

- **`refloadmode 1`.** With the default (`rlm_total`), `NonLinearStatic`
  applies the total load vector as the load increment in every step, so a
  constant `NodalLoad` grows with each step. For creep under a sustained
  load, `refloadmode 1` (incremental) is needed, and the load-time function
  must then jump from 0 to 1 within the first step
  (`PiecewiseLinFunction 2`).
- **`finalt`.** With `deltatfunction`, the analysis stops at
  t = `nsteps` x `deltat` (default `deltat` = 1), not after `nsteps` steps.
  `finalt 1.e4` makes it run to 10000 days.
- **`a3` on the MPS line.** The lattice material sets `a3` (torsion) to `a2`
  by default, while MPS defaults to `a3 = 1`. The two must match, so `mps`
  gets `a3 1.e-12` explicitly. Inputs written before `a3` existed fail
  with "a3 must be set to the same value in both master and viscoelastic
  slave materials".
- **`a2` of the elastic run.** The elastic calibration must use the same
  `a2` (and `a3`) as the creep material, here 1e-12. With the default
  `a2 = 1` the specimen is 3.5 % stiffer.

## Material parameters

Mix `wc0p45` of Aldellaa and Grassl (2026), units N, m, Pa, days:

| parameter | value |
|-----------|-------|
| lattice modulus `e` | 47.427e9 Pa |
| `a1`, `a2`, `a3` | 0.296, 1e-12, 1e-12 |
| `q1`, `q2`, `q3`, `q4` (lattice) | 12.112, 91.063, 1.083, 3.705 (x 1e-12 1/Pa) |
| `ft`, `fc`, `wf` | 1.49e6 Pa, 29.9e6 Pa, 27e-6 m (not reached here) |
| strength aging | `timedepfracturing fcm28 29.9 fib_s 0.38` |
| age at loading | 28 or 535 days (`relMatAge`) |
| stress | 0.1 MPa (single element), 0.3 MPa (3D specimen) |

## References

- I. Aldellaa, P. Grassl. *Rate dependence of corrosion-induced surface
  cracking in concrete: Lattice modelling and experiments*. Frontiers in
  Materials, 2026.
  [doi:10.3389/fmats.2026.1802361](https://doi.org/10.3389/fmats.2026.1802361)
- I. Aldellaa, P. Havlásek, M. Jirásek, P. Grassl. *Effect of Creep on
  Corrosion-Induced Cracking*. Engineering Fracture Mechanics, vol. 264,
  108310, 2022.
  [doi:10.1016/j.engfracmech.2022.108310](https://doi.org/10.1016/j.engfracmech.2022.108310)

- Z. P. Bažant, M. Jirásek. *Creep and Hygrothermal Effects in Concrete
  Structures*. Springer, 2018.
  [doi:10.1007/978-94-024-1138-6](https://doi.org/10.1007/978-94-024-1138-6)

The B3 compliance in `b3.py` is evaluated in closed form with Eqs. (C.1) to
(C.5) in Appendix C of Bažant and Jirásek (2018).

## Referenced by

- (no posts yet)

## Citing

This example is part of the oofem-examples repository, archived on Zenodo.
To cite it, use the DOI
[10.5281/zenodo.23473097](https://doi.org/10.5281/zenodo.23473097), which
always resolves to the latest release. See the
[top-level README](../../README.md#citing) for version-specific DOIs.
