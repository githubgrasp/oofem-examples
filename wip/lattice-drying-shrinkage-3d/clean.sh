#!/bin/bash
# Remove generated files (explicit list). control.*.in, oofem.smtm.in and
# unloading/oofem.in are
# hand-written; summary.txt, strain.dat and shrinkage.* are kept as results.
set -e
cd "$(dirname "$0")"
rm -f nodes.dat voronoi.dat stdMeshGenerator.out
rm -f unloading/oofem.out unloading/std.out
for d in uniform drying drying-ahard1e-3 drying-loaded; do
  rm -f "$d"/oofem.sm.in "$d"/oofem.tm.in "$d"/oofem.in "$d"/stdConverter.*.out "$d"/std.out
  rm -f "$d"/oofem.*.out "$d"/oofem.*.out.*
done
rm -rf __pycache__
echo "Cleaned $(pwd)"
