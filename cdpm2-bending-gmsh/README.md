# OOFEM workflow with Gmsh: notched beam in three-point bending

A complete OOFEM workflow on Linux (Ubuntu under WSL2 on Windows):

1. Install OOFEM, Gmsh and the helper tools.
2. Test the material on a single element.
3. Set up the mesh in Gmsh.
4. Convert the mesh to an OOFEM input file.
5. Run the analysis.
6. Extract the load-displacement curve.
7. Look at the results in ParaView.

The example is the notched concrete beam of [`cdpm2-bending`](../cdpm2-bending/)
(plane stress, CDPM2 concrete model, CMOD control), meshed with Gmsh instead of
T3D. The mesh density is chosen close to the `Coarse` T3D mesh, so the two
load-CMOD curves can be compared.

## Referenced by

- (blog post to follow)

## Files

| file        | content                                                          |
|-------------|------------------------------------------------------------------|
| `beam.geo`  | Gmsh geometry: points, lines, surfaces, physical groups          |
| `beam.ctrl` | OOFEM records (analysis, materials, BCs) and group-to-set mapping |
| `oofem.in`  | OOFEM input generated from the two files above, committed so the analysis also runs without Gmsh; `run.sh` regenerates it when Gmsh is available |
| `ld.dat`    | precomputed load-displacement data (step 6)                      |
| `run.sh`    | steps 4 to 6 in one script                                       |
| `single-element/` | step 2: one tetrahedron in uniaxial tension              |
| `clean.sh`  | removes the generated files (keeps `oofem.in` and `ld.dat`)      |

Read this page on GitHub in your browser while you set things up: the
example itself is only cloned in step 1.4, once Ubuntu and `git` are
installed. Step 1.1 is done in Windows PowerShell; all other commands are
typed in the Ubuntu terminal.

## 1. Installation

### 1.1 WSL2 and Ubuntu (Windows side, once)

In PowerShell, started with "Run as administrator":

```
wsl --install -d Ubuntu-24.04
```

Reboot, then open "Ubuntu 24.04" from the Start menu and choose a Linux user
name and password. Details and troubleshooting:
https://learn.microsoft.com/windows/wsl/install

Work in the Linux home folder (`~`), not under `/mnt/c/...`: the Windows
drives are slow from inside WSL.

### 1.2 Packages

```bash
sudo apt update
sudo apt install -y build-essential cmake git python3 gmsh gnuplot
```

### 1.3 Build OOFEM

Clone your own fork of https://github.com/githubgrasp/oofem (replace the URL
with your fork):

```bash
git clone https://github.com/githubgrasp/oofem.git ~/oofem
cd ~/oofem
mkdir build
cd build
cmake .. -DCMAKE_BUILD_TYPE=Release
make -j4
```

The build takes 10 to 20 minutes. For developing material models later, add a
second folder `build-debug` with `-DCMAKE_BUILD_TYPE=Debug`.

Record where OOFEM is and put `oofem` and the tools on the `PATH` (once):

```bash
echo 'export OOFEM_SRC=$HOME/oofem' >> ~/.bashrc
echo 'export PATH=$OOFEM_SRC/build:$OOFEM_SRC/tools:$PATH' >> ~/.bashrc
source ~/.bashrc
```

If you cloned OOFEM somewhere other than `~/oofem`, change `$HOME/oofem` in
the first line. All later commands, and `run.sh`, find OOFEM through
`OOFEM_SRC`.

Check:

```bash
oofem -v
cd $OOFEM_SRC/tests/regression/sm
oofem -f Mises01.in
```

The last lines of the `Mises01.in` run should report `0 error(s)`.

### 1.4 This example

```bash
git clone https://github.com/githubgrasp/oofem-examples.git ~/oofem-examples
cd ~/oofem-examples/cdpm2-bending-gmsh
```

All further commands are run in this folder. `git pull` in
`~/oofem-examples` fetches later updates.

### 1.5 ParaView (Windows side)

Install ParaView for Windows from https://www.paraview.org/download/. It reads
the result files directly from the Linux home folder (section 7).

## 2. Testing the material on a single element

Before running a structure, check the material model where the answer is
known: one element, one integration point, a homogeneous stress state. The
folder `single-element/` does this for uniaxial tension with exactly the CDPM2
parameters of the beam. It runs in under a second.

The element is a linear tetrahedron (`ltrspace`) with one node at the origin
and one on each axis:

- node 1 is fixed;
- nodes 2, 3 and 4 can only move along their own axis, so the element can
  contract laterally (uniaxial stress, no shear);
- node 2 is pulled in x. The load is a reference load, and the arc-length
  solver (`calm`) scales it so that node 2 moves by `stepLength` in each step
  (`hpc 2 2 1`: node 2, dof 1). This indirect control follows the response
  through the peak and the whole softening branch, which a load-controlled
  analysis cannot do.

The check block asks `extractor.py` for the strain (`keyword 4`) and stress
(`keyword 1`), component xx, at the Gauss point of element 1:

```bash
cd single-element
bash run.sh
cd ..
```

`ld.dat` holds strain and stress, `ld.pdf` the curve. Two numbers to check:

- **Peak stress:** 4.99 MPa, the tensile strength `ft = 5 MPa`.
- **Fracture energy:** CDPM2 is a crack-band model, so the softening is
  scaled with the element size (0.015 m here, about the element size in the
  ligament of the beam). The area under the stress-strain curve times the
  element size is the energy per crack area: 60.6 J/m^2, against
  `G_f = 60 J/m^2` from the input.

The same element with other boundary conditions gives compression and shear;
see [`cdpm2-single-monotonic`](../cdpm2-single-monotonic/) for four load
cases. This is also the first test for a new material model: implement it,
then check it on a single element before anything else.

## 3. Setting up the mesh

`beam.geo` describes the geometry in Gmsh's own script language. The beam is
1188.5 x 500 mm (units in the file are metres) with a 150 mm deep notch, a
ligament strip above the notch and a small steel loading plate on top.

The file has four parts:

- **Points** with a target element size: `lc` (0.2 m) away from the notch and
  `lclig` (0.015 m) in the ligament, where the crack grows.
- **Lines** between the points.
- **Surfaces**, each bounded by a closed loop of lines: the left and right
  elastic parts, the ligament and the loading plate.
- **Physical groups**: named collections of surfaces or points. These names
  are the link to OOFEM: `Concrete`, `Elastic`, `Steel`, `SupportL`,
  `SupportR`, `Load`.

To look at the geometry and the mesh interactively:

```bash
gmsh beam.geo
```

(Gmsh opens as a window on Windows 11 through WSLg.) Mesh > 2D generates the
mesh. Gmsh for Windows works equally well for this step.

The point tags matter in one place: the analysis controls the opening between
nodes 3 and 4 (the notch tips) and writes out node 17 (the load point). Gmsh
numbers the nodes on geometry points first, in the order of the point tags, so
points 3, 4 and 17 in `beam.geo` become nodes 3, 4 and 17 in OOFEM. If you
change the geometry, keep these tags or update the node numbers in `beam.ctrl`.

## 4. Converting the mesh to an OOFEM input

`beam.ctrl` holds everything that is not mesh: the analysis type and solver
settings, the cross-sections, the materials, the boundary conditions and the
loads, written as OOFEM records that refer to **sets**. The section at the end
maps the Gmsh physical groups onto these sets:

```
group Concrete
elemprop set 1
etype[91] TrPlaneStress2D

group SupportL
nodeprop set 4
```

so the elements of `Concrete` become `TrPlaneStress2D` triangles in set 1
(material `con2dpm`), the node of `SupportL` goes into set 4 (fixed in x and
y), and so on.

`gmsh2oofem.py` runs Gmsh, exports the mesh in UNV format with the groups,
and converts it with `beam.ctrl` into a complete OOFEM input:

```bash
python3 $OOFEM_SRC/tools/unv2oofem/gmsh2oofem.py --dim 2 beam.geo beam.ctrl oofem.in
```

It reports the number of nodes and elements (about 440 nodes and 820
triangles). The element size can be changed without editing `beam.geo`:

```bash
python3 $OOFEM_SRC/tools/unv2oofem/gmsh2oofem.py --dim 2 --setnumber lclig 0.01 beam.geo beam.ctrl oofem.in
```

Open `oofem.in` in an editor: the records from `beam.ctrl` are at the top,
followed by the nodes, the elements and the sets.

## 5. Running the analysis

```bash
oofem -f oofem.in > std.out
```

This takes about 7 minutes on a laptop (300 steps). `std.out` shows the progress (load steps and
iterations). `oofem.out` contains the full text output, and one
`oofem.out.m0.<step>.vtu` file per step is written for ParaView.

## 6. Extracting the load-displacement curve

The block between `#%BEGIN_CHECK%` and `#%END_CHECK%` at the end of
`oofem.in` tells `extractor.py` what to collect from `oofem.out` in each step:

```
#LOADLEVEL
#DOFMAN  number 3 dof 1 type d
#DOFMAN  number 4 dof 1 type d
#DOFMAN  number 17 dof 2 type d
```

(`run.sh` appends this block after the conversion.) Then:

```bash
extractor.py -f oofem.in > ld.dat
```

`ld.dat` has four columns: load level [N], x-displacement of nodes 3 and 4,
y-displacement of node 17 [m]. The load is `-column 1`, the crack mouth
opening displacement (CMOD) is `column 3 - column 2`. A quick plot:

```bash
gnuplot -p -e "plot 'ld.dat' using ((\$3-\$2)*1000):(-\$1/1000) with lines title 'load [kN] vs CMOD [mm]'"
```

Steps 4 to 6 are combined in `run.sh`:

```bash
bash run.sh
```

which also writes the plot to `ld.pdf`. `bash clean.sh` removes all
generated files.

## 7. Results in ParaView

In ParaView on Windows, File > Open, and type in the address bar:

```
\\wsl.localhost\Ubuntu-24.04\home\<user>\
```

Go to the example folder and open `oofem.out.m0.pvd`, which collects all
steps. Click Apply.

- Colour by `IST_DamageTensor` (cell data, one value per element), component
  `XX`, to see the crack growing up from
  the notch. Only the ligament uses the damage model; the elastic parts stay
  at zero. Use the time controls at the top to step through the analysis.
  CDPM2 does not output a real tensor here, it packs scalars into the
  components: `XX` is the tensile damage, `YY` the compressive damage, `ZZ`
  the dissipated work.
- Filters > Warp By Vector with `DisplacementVector` and a scale factor of
  about 100 shows the deformed shape.

The output variables are chosen in the `vtkxml` record in `beam.ctrl`:
`primvars 1 1` writes the displacements, `cellvars 1 13` the damage tensor.
