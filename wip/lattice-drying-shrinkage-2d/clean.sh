#!/bin/bash
# Remove generated files (explicit list). control*.in and oofem.smtm.in are
# hand-written; summary.txt, strain.dat and shrinkage.* are kept as results.
set -e
cd "$(dirname "$0")"
rm -f nodes.dat voronoi.dat stdMeshGenerator.out
rm -f elastic/oofem.in elastic/oofem.out elastic/stdConverter.out elastic/std.out
for d in uniform drying drying-ahard1e-3 drying-loaded; do
  rm -f "$d"/oofem.sm.in "$d"/oofem.tm.in "$d"/oofem.in "$d"/stdConverter.*.out "$d"/std.out
  rm -f "$d"/oofem.*.out "$d"/oofem.*.out.*
done
rm -rf __pycache__
echo "Cleaned $(pwd)"
