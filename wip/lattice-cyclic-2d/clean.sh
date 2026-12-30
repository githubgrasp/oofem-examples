#!/bin/bash
# Remove generated files (explicit list). control.in is hand-written;
# summary.txt, cyclic.png/.pdf and ld.dat are kept as results.
set -e
cd "$(dirname "$0")"
rm -f nodes.dat voronoi.dat stdMeshGenerator.out
for d in cyclic cyclic-noclosure; do
  rm -f "$d"/oofem.in "$d"/oofem.out "$d"/oofem.out.* "$d"/stdConverter.out "$d"/std.out
done
rm -rf __pycache__
echo "Cleaned $(pwd)"
