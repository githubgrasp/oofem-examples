#!/bin/bash
# Cracking in tension followed by compression, 2D lattice, plasticity-damage model.
# Pipeline: generator -> qvoronoi -> converter -> oofem -> extractor.py
set -e
cd "$(dirname "$0")"

echo "Single elements..."
(cd elements && oofem -f oofem.in > std.out)

echo "Generating lattice nodes and Voronoi tessellation..."
generator mesh.in > stdMeshGenerator.out
qvoronoi p Fv < nodes.dat > voronoi.dat

# The cases are independent and run at the same time.
pids=()
for case in cyclic cyclic-noclosure compression cyclic-ahard1e-3 cyclic-ahard1e-3-noclosure compression-ahard1e-3; do
  echo "Case '$case': assembling and running..."
  (
    cd "$case"
    converter control.in ../nodes.dat ../voronoi.dat > stdConverter.out
    # the analysis stops by itself if a plasticity return fails (deldamage is not used)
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
