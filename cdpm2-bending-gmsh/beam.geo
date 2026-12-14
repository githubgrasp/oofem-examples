// Notched beam in three-point bending (plane stress), Gmsh version of
// cdpm2-bending (T3D mesh.in). Units: m.
// Point tags 3, 4 (notch tips, CMOD control) and 17 (load point) are chosen
// so that the OOFEM node numbers match the T3D input: Gmsh numbers the mesh
// nodes on geometry points first, in the order of the point tags.

DefineConstant[ lc = 0.2 ];       // default element size
DefineConstant[ lclig = 0.015 ];  // ligament element size (close to the T3D Coarse mesh)

Point(1)  = {0.0,     0.0,     0, lc};
Point(2)  = {0.59335, 0.0,     0, lclig};
Point(3)  = {0.59335, 0.15,    0, lclig};   // notch tip, left  (CMOD node 3)
Point(4)  = {0.59515, 0.15,    0, lclig};   // notch tip, right (CMOD node 4)
Point(5)  = {0.59515, 0.0,     0, lclig};
Point(6)  = {1.1885,  0.0,     0, lc};
Point(7)  = {1.1885,  0.5,     0, lc};
Point(8)  = {0.0,     0.5,     0, lc};
Point(9)  = {0.588,   0.15,    0, lclig};
Point(10) = {0.6005,  0.15,    0, lclig};
Point(11) = {0.588,   0.5,     0, lclig};
Point(12) = {0.6005,  0.5,     0, lclig};
Point(13) = {0.588,   0.50625, 0, lclig};
Point(14) = {0.6005,  0.50625, 0, lclig};
Point(15) = {0.05,    0.0,     0, lc};      // left support
Point(16) = {1.1385,  0.0,     0, lc};      // right support
Point(17) = {0.59425, 0.50625, 0, lclig};   // load point (node 17)

// outer boundary and notch
Line(1)  = {1, 15};
Line(2)  = {15, 2};
Line(3)  = {2, 3};
Line(4)  = {3, 4};
Line(5)  = {4, 5};
Line(6)  = {5, 16};
Line(7)  = {16, 6};
Line(8)  = {6, 7};
Line(9)  = {7, 12};
Line(10) = {12, 11};
Line(11) = {11, 8};
Line(12) = {8, 1};
// ligament strip above the notch
Line(13) = {3, 9};
Line(14) = {9, 11};
Line(15) = {4, 10};
Line(16) = {10, 12};
// steel loading plate
Line(17) = {11, 13};
Line(18) = {13, 17};
Line(19) = {17, 14};
Line(20) = {14, 12};

Curve Loop(1) = {1, 2, 3, 13, 14, 11, 12};        // left elastic part
Curve Loop(2) = {4, 15, 16, 10, -14, -13};        // ligament
Curve Loop(3) = {5, 6, 7, 8, 9, -16, -15};        // right elastic part
Curve Loop(4) = {-10, -20, -19, -18, -17};        // loading plate
Plane Surface(1) = {1};
Plane Surface(2) = {2};
Plane Surface(3) = {3};
Plane Surface(4) = {4};

// Physical groups -> OOFEM sets (see beam.ctrl)
Physical Surface("Concrete") = {2};
Physical Surface("Elastic")  = {1, 3};
Physical Surface("Steel")    = {4};
Physical Point("SupportL")   = {15};
Physical Point("SupportR")   = {16};
Physical Point("Load")       = {17};
