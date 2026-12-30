#!/bin/bash
# Drying shrinkage, swelling and drying creep of a 2D lattice specimen.
# Pipeline: generator -> qvoronoi -> converter (sm and tm) -> oofem (staggered)
set -e
cd "$(dirname "$0")"

echo "Generating lattice nodes and Voronoi tessellation..."
generator mesh.in > stdMeshGenerator.out
qvoronoi p Fv < nodes.dat > voronoi.dat

echo "Elastic specimen (calibration check)..."
(cd elastic && converter control.in ../nodes.dat ../voronoi.dat > stdConverter.out && oofem -f oofem.in > std.out)

# The four cases are independent and run at the same time.
pids=()
for case in uniform drying drying-ahard1e-3 drying-loaded; do
  echo "Case '$case': assembling and running..."
  (
    cd "$case"
    # Mechanics with coupling numbers (the oofem.tm.in written here is replaced below).
    converter control.sm.in ../nodes.dat ../voronoi.dat > stdConverter.sm.out
    # Transport, same numbering, with the boundary condition on the drying faces.
    converter control.tm.in ../nodes.dat ../voronoi.dat > stdConverter.tm.out
    mv -f oofem.in oofem.tm.in
    oofem -f oofem.smtm.in > std.out
  ) &
  pids+=($!)
done
for pid in "${pids[@]}"; do
  wait "$pid"   # stops the script if a case has failed
done

python3 compare.py | tee summary.txt
echo "Done. See summary.txt and shrinkage.png."
