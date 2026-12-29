#!/bin/bash
# Drying shrinkage, swelling and drying creep of a 3D lattice specimen.
# Pipeline: generator -> qvoronoi -> converter (sm and tm) -> oofem (staggered)
set -e
cd "$(dirname "$0")"

echo "Single elements, opened and unloaded..."
(cd unloading && oofem -f oofem.in > std.out)

echo "Generating lattice nodes and Voronoi tessellation..."
generator mesh.in > stdMeshGenerator.out
qvoronoi p Fv < nodes.dat > voronoi.dat

# The four cases are independent and run at the same time.
pids=()
for case in uniform drying drying-ahard1e-3 drying-loaded; do
  echo "Case '$case': assembling and running..."
  (
    cd "$case"
    for part in sm tm; do
      rm -f oofem.in
      converter control.$part.in ../nodes.dat ../voronoi.dat > stdConverter.$part.out
      mv -f oofem.in oofem.$part.in
    done
    oofem -f oofem.smtm.in > std.out
  ) &
  pids+=($!)
done
for pid in "${pids[@]}"; do
  wait "$pid"   # stops the script if a case has failed
done

python3 compare.py | tee summary.txt
echo "Done. See summary.txt and shrinkage.png."
