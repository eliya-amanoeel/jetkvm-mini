"""1U 10" rack panel with a front-mounted JetKVM Mini W cradle on its right side.

Frame: X along the panel (0 = left edge seen from the front), Z up (0 = panel bottom),
Y into the rack (0 = panel front face; the cradle sits at negative Y).

The device drops into the cradle from the top, upright: display forward, USB-C and HDMI
up, buttons and LED to the right, microSD to the left.

Print standing on the panel's bottom edge, so every wall is vertical.
Check: cad model dfm "$ID" --process printing --technology fdm
"""

from pathlib import Path

import build123d as bd
from cad import model, step
from cad.build123d import leaves

HERE = Path(__file__).resolve().parent

PANEL_W = 254.0
PANEL_H = 43.66
RAIL_W = 16.0
HOLE_PITCH_X = 236.5
HOLE_PITCH_Z = 31.75
HEAD_CLEAR = 8.0

PANEL_T = model.param("panel_thickness", 3.0, min=2, max=5, unit="mm")
HOLE_D = model.param("hole_diameter", 6.5, min=4, max=8, unit="mm")
FIT = model.param("side_clearance", 0.3, min=0.1, max=0.8, unit="mm")
HOLE_LEN = model.param("hole_length", 10.0, min=6.5, max=14, unit="mm")
HEX = model.param("hex_size", 8.0, min=4, max=14, unit="mm")
HEX_WEB = model.param("hex_web", 1.6, min=1.0, max=4, unit="mm")

DEPTH_FIT = 0.2
FLOOR = 1.0
SIDE_WALL = 2.0
LIP_T = 2.0
LIP_OVER = 2.5
LIP_BOTTOM = 3.0
CORNER_R = 4.0
EDGE_R = 1.0
BOTTOM_R = 1.5
FIELD_X0 = 20.0
FIELD_EDGE = 3.5
FIELD_GAP = 3.0
FIELD_R = 3.0
MIN_CELL = 0.4

DEV_HALF = 21.0
DEV_FRONT_YD = 23.0
DEV_BACK_YD = 0.8
# The physical unit's buttons, LED and microSD slot sit at the middle of the case's depth;
# the vendor STEP draws them 2-3 mm toward the back.
SIDE_FEATURE_YD = 11.9
STEP_BUTTON_YD = 9.8

ZC = FLOOR + DEV_HALF
Y_SHIFT = -DEPTH_FIT + DEV_BACK_YD
XC = PANEL_W / 2 + HOLE_PITCH_X / 2 - HEAD_CLEAR - (DEV_HALF + 0.3 + SIDE_WALL) - 0.45


def rx(xd):
    return XC - xd


def ry(yd):
    return Y_SHIFT - yd


def rz(zd):
    return ZC + zd


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rbox(x0, x1, y0, y1, z0, z1, r, axis):
    b = box(x0, x1, y0, y1, z0, z1)
    return b.fillet(r, b.edges().filter_by(axis))


def y_extrude(sketch, y0, y1):
    solid = bd.extrude(bd.Plane.XZ * sketch, amount=y1 - y0)
    return bd.Pos(0, y0 - solid.bounding_box().min.Y, 0) * solid


def y_cyl(d, x, z, y0, y1):
    return bd.Pos(x, (y0 + y1) / 2, z) * (bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, y1 - y0))


CAV_X0, CAV_X1 = XC - DEV_HALF - FIT, XC + DEV_HALF + FIT
WALL_L, WALL_R = CAV_X0 - SIDE_WALL, CAV_X1 + SIDE_WALL
CAV_FRONT = ry(DEV_FRONT_YD) - DEPTH_FIT
CRADLE_FRONT = CAV_FRONT - LIP_T

def honeycomb():
    x0, x1 = FIELD_X0, WALL_L - FIELD_GAP - 1.0
    z0, z1 = FIELD_EDGE, PANEL_H - FIELD_EDGE
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    field = bd.Pos(cx, cz) * bd.RectangleRounded(x1 - x0, z1 - z0, FIELD_R)
    pitch_z = HEX + HEX_WEB
    pitch_x = pitch_z * 3 ** 0.5 / 2
    radius = HEX / 3 ** 0.5
    full = 3 * 3 ** 0.5 / 2 * radius**2
    cols = int((x1 - x0) / pitch_x / 2) + 2
    rows = int((z1 - z0) / pitch_z / 2) + 2
    hexes = None
    for i in range(-cols, cols + 1):
        for j in range(-rows, rows + 1):
            cell = field & (bd.Pos(cx + i * pitch_x, cz + (j + (i % 2) / 2) * pitch_z) * bd.RegularPolygon(radius, 6))
            if cell.area < MIN_CELL * full:
                continue
            hexes = cell if hexes is None else hexes + cell
    return y_extrude(hexes, -1, PANEL_T + 1)


def mount_hole(x, z):
    return y_extrude(bd.Pos(x, z) * bd.SlotCenterToCenter(HOLE_LEN - HOLE_D, HOLE_D), -1, PANEL_T + 1)


def panel_plate():
    plate = box(0, PANEL_W, 0, PANEL_T, 0, PANEL_H)
    plate = plate.fillet(CORNER_R, plate.edges().filter_by(bd.Axis.Y))
    plate = plate.fillet(EDGE_R, plate.edges().filter_by(lambda e: abs(e.center().Y) < 1e-6))
    for sx in (-1, 1):
        for sz in (-1, 1):
            plate -= mount_hole(PANEL_W / 2 + sx * HOLE_PITCH_X / 2, PANEL_H / 2 + sz * HOLE_PITCH_Z / 2)
    plate -= honeycomb()
    return plate


def cradle():
    y0, y1 = CRADLE_FRONT, 0.0
    top = PANEL_H
    body = box(WALL_L, WALL_R, y0, PANEL_T / 2, 0, top)
    body -= box(CAV_X0, CAV_X1, CAV_FRONT, y1, FLOOR, top + 1)
    body -= box(CAV_X0 + LIP_OVER, CAV_X1 - LIP_OVER, y0 - 1, CAV_FRONT + 0.01, LIP_BOTTOM, top + 1)
    body -= box(CAV_X1 - 0.01, WALL_R + 1, ry(SIDE_FEATURE_YD + 3.5), ry(SIDE_FEATURE_YD - 3.5), rz(-15.3), top + 1)
    body -= rbox(WALL_L - 1, CAV_X0 + 0.01, ry(SIDE_FEATURE_YD + 3.75), ry(SIDE_FEATURE_YD - 3.75), rz(-13.0), rz(2.5), 2.0, bd.Axis.X)
    body = body.fillet(BOTTOM_R, body.edges().filter_by(bd.Axis.Z).filter_by(lambda e: abs(e.center().Y - y0) < 1e-6))

    def outer_bottom(e):
        c = e.center()
        on_rim = c.Y < y0 + BOTTOM_R + 0.1 or c.X < WALL_L + BOTTOM_R + 0.1 or c.X > WALL_R - BOTTOM_R - 0.1
        return abs(c.Z) < 1e-6 and on_rim and c.Y < -0.5

    return body.fillet(BOTTOM_R - 0.01, body.edges().filter_by(outer_bottom))


@model
def rack_panel():
    holder = cradle()
    bb = holder.bounding_box()
    assert bb.max.X <= PANEL_W / 2 + HOLE_PITCH_X / 2 - HEAD_CLEAR + 1e-6, bb.max.X
    assert bb.max.Z <= PANEL_H + 1e-6, bb.max.Z
    part = panel_plate() + holder
    part.label = "rack_panel"
    part.color = "#2b2d31"
    return part


@model
def jetkvm_placed():
    parts = leaves(step.read(HERE / "jetkvm-mini-w-3d-model.step"))
    device = bd.Compound(children=parts, label="jetkvm_mini_w")
    seat = bd.Location(bd.Plane(origin=(XC, Y_SHIFT, ZC), x_dir=(-1, 0, 0), z_dir=(0, 0, 1)))
    return seat * device


@model
def rack_assembly():
    return bd.Compound(children=[rack_panel().shape, jetkvm_placed().shape], label="rack_assembly")


if __name__ == "__main__":
    rack_panel()
    jetkvm_placed()
    rack_assembly()
