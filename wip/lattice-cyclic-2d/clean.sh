#!/bin/bash
# Remove generated files (explicit list). control.in and elements/oofem.in are
# hand-written; summary.txt, cyclic.png/.pdf and ld.dat are kept as results.
set -e
cd "$(dirname "$0")"
rm -f nodes.dat voronoi.dat stdMeshGenerator.out
rm -f elements/oofem.out elements/std.out
for d in cyclic cyclic-noclosure compression cyclic-ahard1e-3 cyclic-ahard1e-3-noclosure compression-ahard1e-3; do
  rm -f "$d"/oofem.in "$d"/oofem.out "$d"/oofem.out.* "$d"/stdConverter.out "$d"/std.out
done
rm -rf __pycache__
echo "Cleaned $(pwd)"
