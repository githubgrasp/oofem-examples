#!/bin/bash
# Remove generated artefacts. Explicit allow-list: never `git clean -fdx`,
# which would also wipe the maintainer-only local/ folder and any sibling
# untracked work. single-t*/oofem.in are hand-written and committed; the
# oofem.in files of elastic/ and creep-t*/ are written by the converter.
# effective_modulus.dat/.png/.pdf are kept as precomputed results.
set -e
cd "$(dirname "$0")"

for d in single-t28 single-t535 elastic creep-t28 creep-t535; do
  rm -f "$d"/oofem.out "$d"/oofem.out.* "$d"/std.out "$d"/*.vtu "$d"/*.pvd "$d"/*.log
done
for d in elastic creep-t28 creep-t535; do
  rm -f "$d"/nodes.dat "$d"/voronoi.dat "$d"/oofem.in
  rm -f "$d"/stdMeshGenerator.out "$d"/stdMeshConverter.out
done
rm -rf __pycache__
rm -f *~ */*~ .\#* \#*\#

echo "Cleaned $(pwd)"
