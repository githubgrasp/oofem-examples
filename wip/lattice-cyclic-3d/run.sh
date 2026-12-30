#!/bin/bash
# Cracking in tension followed by compression, 3D lattice, plasticity-damage model.
# Pipeline: generator -> qvoronoi -> converter -> oofem -> extractor.py
set -e
cd "$(dirname "$0")"

echo "Generating lattice nodes and Voronoi tessellation..."
generator mesh.in > stdMeshGenerator.out
qvoronoi p Fv < nodes.dat > voronoi.dat

# The two cases are independent and run at the same time.
pids=()
for case in cyclic cyclic-noclosure; do
  echo "Case '$case': assembling and running..."
  (
    cd "$case"
    converter control.in ../nodes.dat ../voronoi.dat > stdConverter.out
    oofem -f oofem.in > std.out
    extractor.py -f oofem.in > ld.dat
  ) &
  pids+=($!)
done
for pid in "${pids[@]}"; do
  wait "$pid"   # stops the script if a case has failed
done

python3 compare.py | tee summary.txt
echo "Done. See summary.txt and cyclic.png."
