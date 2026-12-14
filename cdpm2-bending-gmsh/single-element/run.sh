#!/bin/bash
# Single tetrahedron in uniaxial tension with the CDPM2 parameters of the
# notched beam: checks the material response before the structural analysis.
#
# Outputs (this folder):
#   std.out    OOFEM stdout
#   oofem.out  OOFEM output
#   ld.dat     cols: strain_xx [-]  stress_xx [Pa]  (Gauss point of element 1)
#   ld.pdf     stress-strain curve
set -e
cd "$(dirname "$0")"

echo "Running OOFEM..."
oofem -f oofem.in > std.out

echo "Extracting stress-strain data..."
extractor.py -f oofem.in > ld.dat

gnuplot <<'GP'
set terminal pdf size 12cm,9cm
set output 'ld.pdf'
set xlabel 'Strain [mm/m]'
set ylabel 'Stress [MPa]'
set title 'CDPM2 single tetrahedron - uniaxial tension'
set grid
set key off
plot 'ld.dat' using ($1*1000):($2/1.e6) with linespoints lw 2 pt 7 ps 0.3
GP

echo "Done. See ld.pdf."
