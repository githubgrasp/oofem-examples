#!/bin/bash
# Three-point bending of a notched beam (plane stress, CDPM2), meshed with Gmsh.
# Gmsh version of cdpm2-bending/Coarse: same geometry, material and control,
# mesh generated from beam.geo and converted with gmsh2oofem.py.
#
# Needs: gmsh, python3, oofem, extractor.py, gnuplot.
# gmsh2oofem.py lives in the OOFEM source tree (tools/unv2oofem/). Set
# OOFEM_SRC if your clone is not in ~/oofem. Set GMSH if gmsh is not on PATH
# (macOS: GMSH=/Applications/Gmsh.app/Contents/MacOS/gmsh).
#
# Outputs (this folder):
#   oofem.in   generated OOFEM input (mesh + beam.ctrl records)
#   std.out    OOFEM stdout
#   oofem.out  OOFEM output (+ per-step .vtu / .pvd)
#   ld.dat     cols: loadlevel[N]  u_x(node3)  u_x(node4)  u_y(node17)  [m]
#   ld.pdf     load-CMOD curve
set -e
cd "$(dirname "$0")"

OOFEM_SRC=${OOFEM_SRC:-$HOME/oofem}
GMSH=${GMSH:-gmsh}
GMSH2OOFEM="$OOFEM_SRC/tools/unv2oofem/gmsh2oofem.py"

# 1. Mesh: beam.geo -> Gmsh -> UNV -> oofem.in (records and sets from beam.ctrl)
if [ -f "$GMSH2OOFEM" ] && command -v "$GMSH" >/dev/null 2>&1; then
  echo "Generating mesh with Gmsh..."
  python3 "$GMSH2OOFEM" --gmsh "$GMSH" --dim 2 beam.geo beam.ctrl oofem.in > mesh.log
  tail -2 mesh.log
  # extractor block: load level, x-displacements of the notch tips, load-point deflection
  cat >> oofem.in <<'CHECK'

#%BEGIN_CHECK%
#LOADLEVEL
#DOFMAN  number 3 dof 1 type d
#DOFMAN  number 4 dof 1 type d
#DOFMAN  number 17 dof 2 type d
#%END_CHECK%
CHECK
elif [ -f oofem.in ]; then
  echo "Gmsh or gmsh2oofem.py not found, using existing oofem.in."
else
  echo "ERROR: need gmsh and $GMSH2OOFEM (set GMSH / OOFEM_SRC)." >&2
  exit 1
fi

# 2. Analysis
echo "Running OOFEM (about 7 minutes)..."
oofem -f oofem.in > std.out

# 3. Load-CMOD data and plot
extractor.py -f oofem.in > ld.dat
gnuplot <<GP
set terminal pdf size 12cm,9cm
set output 'ld.pdf'
set xlabel 'CMOD [mm]'
set ylabel 'Load [kN]'
set title 'Three-point bending (plane stress, CDPM2) - Gmsh mesh'
set grid
set key off
plot 'ld.dat' using ((\$3-\$2)*1000):(-\$1/1000) with lines lw 2 lc rgb '#1f77b4'
GP

echo "Done. Outputs in $(pwd)"
