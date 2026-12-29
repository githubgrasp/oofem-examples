#!/bin/bash
# Reproduce: calibration of a 3D lattice for elasticity and basic creep in
# direct tension, checked against the B3 compliance function.
# Pipeline per specimen case: generator -> qvoronoi -> converter -> oofem
# Run time: less than one minute.
set -e
cd "$(dirname "$0")"

echo "Single lattice element with creep, loaded at 28 and 535 days..."
for t0 in 28 535; do
  (cd single-t$t0 && oofem -f oofem.in > std.out)
done

for case in elastic creep-t28 creep-t535; do
  echo "Specimen '$case': generating lattice nodes, Voronoi tessellation, oofem.in..."
  (
    cd "$case"
    generator mesh.in > stdMeshGenerator.out
    qvoronoi p Fv < nodes.dat > voronoi.dat
    converter control.in nodes.dat voronoi.dat > stdMeshConverter.out
  )
done

echo "3D specimen, elastic..."
(cd elastic && oofem -f oofem.in > std.out)

for t0 in 28 535; do
  echo "3D specimen, creep, loaded at $t0 days..."
  (cd creep-t$t0 && oofem -f oofem.in > std.out)
done

echo "Comparing with B3..."
python3 elastic_props.py elastic
python3 compare.py

echo "Done. See effective_modulus.png (or .pdf) and effective_modulus.dat."
