"""Recognize actual KiCad pad drills, including oblong plated slots."""
import pcbnew as p


def has_drilled_hole(pad):
    # KiCad 9 PAD.HasDrilledHole() omits oblong slots in this Python API.
    drill = pad.GetDrillSize()
    return (pad.GetAttribute() in (p.PAD_ATTRIB_PTH, p.PAD_ATTRIB_NPTH)
            and drill.x > 0 and drill.y > 0)
