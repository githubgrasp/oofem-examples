# 2D lattice: cracking in tension followed by compression

> ⚠️ **Work in progress.** The strength parameters are those of the 3D shrinkage
> example and are not calibrated for 2D.

Shows how the plasticity-damage model for lattices (`latticeplastdam`, class
`LatticePlasticityDamage`) deals with damage introduced in tension when the load is
reversed to compression. Mechanical analysis only, without creep and transport.

**Main result:** with the parameter `closure`, a cracked specimen recovers about 90 % of its
stiffness in compression. Without it, damage from tension also reduces the response in
compression, and only 9 % (`ahard` 1.e-4) or 29 % (`ahard` 1.e-3) is left. In tension, both
give the same response.

## Model

    stress = (1 - omega) * D * (strain - plastic strain)

- The plasticity part uses the undamaged stress, with hardening exp(kappa_p / `ahard`).
- `omega` grows only if the normal plastic strain increases (crack opening). It never decreases.
- `ahard` controls how the crack opening is split. With a small value, most of it is damage
  (the crack closes on unloading). With a large value, most of it is plastic (permanent).
- With `closure`, `omega` does not act on normal compression. The normal stiffness changes
  smoothly from (1 - omega) E to E while the undamaged normal stress goes from 0 to -`closure`.
- The shear stress is always reduced by (1 - omega), so that closed cracks have almost no
  friction. The strength in compression after cracking is therefore probably underestimated.
- `flow` controls the dilation. The flow potential has the same centre as the yield surface, so
  that the plastic flow is pure shear where the main ellipse and the cap meet.

| Case | Purpose |
|---|---|
| `elements` | 10 single elements of 2 mm: 5 openings (0 to 80 microns) and 2 values of `ahard`. Opened, closed, then compressed by 6 microns |
| `cyclic` | Specimen: extended by 20 microns, back to 0, then compressed by 36 microns |
| `cyclic-noclosure` | As `cyclic`, but without `closure` |
| `compression` | As `cyclic`, but compressed directly, without cracking first |
| `cyclic-ahard1e-3`, `cyclic-ahard1e-3-noclosure`, `compression-ahard1e-3` | The same with `ahard` 1.e-3 instead of 1.e-4 |

The specimen is 20 x 40 mm, 20 mm thick, with a minimum node distance of 2 mm. The end faces stay
plane, but can move laterally without friction.

## Parameters

`latticeplastdam` with `e` 38.5 GPa, `a1` 0.296, `a2` 1.e-12, `ft` 1.49 MPa, `fc` 29.9 MPa,
`wf` 27 microns, `angle1` 0.5, `flow` 0.25, `closure` 1.49 MPa (= `ft`, not in the
`-noclosure` cases). The modulus is the one of
[`lattice-drying-shrinkage-2d`](../lattice-drying-shrinkage-2d/).

## Run

`./run.sh` needs `generator`, `qvoronoi`, `converter`, `oofem` (with DSS), `extractor.py` and
Python with numpy and matplotlib. OOFEM has to be a version with the parameter `closure`
(end of December 2026 or later). The six specimen cases run at the same time and take about one
minute. `compare.py` writes `summary.txt` and the figure. `ld.dat` in each
folder contains displacement [m] and force [N].

## Results

![Results](cyclic.png)

Tension is positive.

### Single elements

Stress when back at the original length, and at 2 microns of compression:

| Earlier opening | Damage, `ahard` 1.e-4 | Closed | At 2 microns | Damage, `ahard` 1.e-3 | Closed | At 2 microns |
|---|---|---|---|---|---|---|
| none | 0 | 0 | -37.8 MPa | 0 | 0 | -33.9 MPa |
| 3 microns | 0.970 | -12.4 MPa | -51.1 MPa | 0.768 | -51.4 MPa | -90.1 MPa |
| 10 microns | 0.994 | -17.6 MPa | -56.3 MPa | 0.981 | -138 MPa | -176 MPa |
| 27 microns | 0.999 | -21.6 MPa | -60.3 MPa | 0.998 | -205 MPa | -244 MPa |

- The stiffness in compression is that of the element which was not cracked, for all openings.
- The crack closes before the element is back to its original length, because part of the
  opening is plastic. This part is larger for `ahard` 1.e-3.
- The normal stress is not limited in compression. This is intended: the lattice fails in
  compression by shear and tension of its elements.

### Specimen

Cracked first, with and without `closure`:

| | `ahard` 1.e-4, with | without | `ahard` 1.e-3, with | without |
|---|---|---|---|---|
| Tensile strength | 1.59 MPa | 1.59 MPa | 1.62 MPa | 1.62 MPa |
| Stress when back at the original length | -2.28 MPa | -0.22 MPa | -10.1 MPa | -3.33 MPa |
| Stress at 36 microns | -16.8 MPa | -2.53 MPa | -20.7 MPa | -11.0 MPa |
| Stiffness in compression, cracked first / not cracked | 94 % | 9 % | 85 % | 29 % |

Compressed directly (with `closure`), the stress at 36 microns is -22.7 MPa (`ahard` 1.e-4) and
-23.4 MPa (`ahard` 1.e-3). Young's modulus is 30.4 GPa.

- The curves are the same until the first cracks close during unloading.
- With `closure`, the stiffness increases gradually, because the cracks do not all close at the
  same time. Without it, the specimen keeps the reduced stiffness of the open cracks.
- With `closure`, the cracked specimens reach a peak before 36 microns (-20.0 and -22.8 MPa) and
  then lose load. Without it, the response in compression stays almost linear and no peak is
  reached. The specimens which were not cracked do not reach a peak either.

Two other random meshes (seeds -2 and -3) give -14.5 and -16.7 MPa for `cyclic`, and -16.1 and
-19.2 MPa for `cyclic-ahard1e-3`, at 36 microns (with `closure`).

## Input notes

- `rtolv 1.e-4`: without `closure`, 1.e-3 was not accurate enough and 1.e-5 changed the results
  by about 0.1 %.
- `manrmsteps 1` is needed with `closure`: the stiffness matrix has to be updated in every
  iteration, because closing cracks become stiffer within a step. With `manrmsteps 5`, the
  iterations of `cyclic` with seed -2 diverged when the cracks closed.
- If the plasticity return of an element fails, the analysis stops with an error. The parameter
  `deldamage` (not used here) allows to delete such elements if they are already almost fully
  damaged, for example if parts of a large mesh detach.
- Compression stops at 36 microns, before the peak of the specimens which were not cracked.

## Referenced by

- (no posts yet)
