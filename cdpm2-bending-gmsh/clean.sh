#!/bin/bash
# Remove generated artefacts. Explicit allow-list: never `git clean -fdx`,
# which would also wipe the maintainer-only local/ folder and any sibling
# untracked work.
set -e
cd "$(dirname "$0")"

rm -f mesh.log ld.pdf
rm -f oofem.out oofem.out.* std.out
rm -f *.vtu *.vtk *.pvd *.osf *.log
rm -f *~ .\#* \#*\#
rm -f single-element/oofem.out single-element/std.out single-element/ld.pdf

echo "Cleaned $(pwd)"
