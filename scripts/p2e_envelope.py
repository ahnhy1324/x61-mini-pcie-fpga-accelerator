"""Maximum DFN1006 envelope for clearance checks. See Nexperia BAV70M Fig. 7."""

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer


def write(root):
    w = STEPControl_Writer()
    shape = BRepPrimAPI_MakeBox(gp_Pnt(-0.51, -0.31, 0), 1.02, 0.62, 0.55).Shape()
    w.Transfer(shape, STEPControl_AsIs)
    assert w.Write(str(root / "review/3d/vendor/SOT883-envelope.step")) == IFSelect_RetDone
