# -*- coding: mbcs -*-

from abaqus import *
from abaqusConstants import *
import regionToolset
import mesh

# =========================================================
# PARAMETERS
# =========================================================

# geometry
L = 1.5          # plate length (m)
W = 0.6          # plate width  (m)

t = 0.008        # shell thickness (m)

rib_h = 0.05     # rib height (m)

# rib positions
rib_positions = [0.1, 0.2, 0.3, 0.4, 0.5]

# load
# 10 N/mm = 10000 N/m
q = 10000.0

mesh_size = 0.03

model_name = 'StiffenedPlateBuckling'

# =========================================================
# CREATE MODEL
# =========================================================

mdb.Model(name=model_name)

model = mdb.models[model_name]

# =========================================================
# CREATE CROSS SECTION SKETCH
# =========================================================

s = model.ConstrainedSketch(
    name='CrossSection',
    sheetSize=5.0
)

# ---------------------------------------------------------
# top plate midline
# ---------------------------------------------------------

s.Line(
    point1=(0.0, 0.0),
    point2=(W, 0.0)
)

# ---------------------------------------------------------
# ribs
# ---------------------------------------------------------

for x in rib_positions:

    s.Line(
        point1=(x, 0.0),
        point2=(x, -rib_h)
    )

# =========================================================
# CREATE SHELL PART
# extrude along bridge direction
# =========================================================

part = model.Part(
    name='StiffenedPlate',
    dimensionality=THREE_D,
    type=DEFORMABLE_BODY
)

part.BaseShellExtrude(
    sketch=s,
    depth=L
)

# =========================================================
# MATERIAL
# =========================================================

material = model.Material(name='Steel')

material.Elastic(
    table=((2.1E11, 0.3), )
)

# =========================================================
# SECTION
# =========================================================

model.HomogeneousShellSection(
    name='ShellSection',
    material='Steel',
    thickness=t
)

# =========================================================
# SECTION ASSIGNMENT
# =========================================================

region = regionToolset.Region(
    faces=part.faces
)

part.SectionAssignment(
    region=region,
    sectionName='ShellSection'
)

# =========================================================
# ASSEMBLY
# =========================================================

assembly = model.rootAssembly

assembly.DatumCsysByDefault(CARTESIAN)

assembly.Instance(
    name='Plate-1',
    part=part,
    dependent=ON
)

instance = assembly.instances['Plate-1']

# =========================================================
# STEP 1
# STATIC PRELOAD
# =========================================================

model.StaticStep(
    name='Preload',
    previous='Initial'
)

# =========================================================
# STEP 2
# BUCKLING
# =========================================================

model.BuckleStep(
    name='Buckle',
    previous='Preload',
    numEigen=10
)

# =========================================================
# LEFT EDGE FIXED
# =========================================================

left_edges = instance.edges.getByBoundingBox(
    zMin=-1e-6,
    zMax=1e-6
)

region = regionToolset.Region(
    edges=left_edges
)

model.DisplacementBC(
    name='BC-Left',
    createStepName='Initial',
    region=region,
    u1=0.0,
    u2=0.0,
    u3=0.0
)

# =========================================================
# RIGHT EDGE COMPRESSIVE LOAD
# =========================================================

right_edges = instance.edges.getByBoundingBox(
    zMin=L-1e-6,
    zMax=L+1e-6
)

region = regionToolset.Region(
    side1Edges=right_edges
)

model.ShellEdgeLoad(
    name='CompressionLoad',
    createStepName='Preload',
    region=region,
    magnitude=q,
    traction=GENERAL,
    directionVector=((0.0,0.0,0.0),
                     (0.0,0.0,-1.0))
)

# =========================================================
# MESH
# =========================================================

part.seedPart(
    size=mesh_size,
    deviationFactor=0.1,
    minSizeFactor=0.1
)

elemType1 = mesh.ElemType(
    elemCode=S4R,
    elemLibrary=STANDARD
)

faces = part.faces

pickedRegions =(faces, )

part.setElementType(
    regions=pickedRegions,
    elemTypes=(elemType1,)
)

part.generateMesh()

# =========================================================
# JOB
# =========================================================

job_name = 'StiffenedPlateBucklingJob'

mdb.Job(
    name=job_name,
    model=model_name,
    type=ANALYSIS
)

mdb.jobs[job_name].submit()

mdb.jobs[job_name].waitForCompletion()

print '===================================='
print 'Buckling analysis completed'
print '===================================='