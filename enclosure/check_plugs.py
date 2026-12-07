import build123d as bd
from cad.build123d import leaves
from rack_mount import rack_panel, jetkvm_placed, box, rx, ry, rz, SIDE_FEATURE_YD, STEP_BUTTON_YD

TOP_Z = rz(21.0)


def plug(xd_c, yd_c, w_xd, w_yd, length=40.0):
    return box(rx(xd_c + w_xd / 2), rx(xd_c - w_xd / 2), ry(yd_c + w_yd / 2), ry(yd_c - w_yd / 2), TOP_Z + 0.05, TOP_Z + length)


def clash(movers, fixed):
    shared = (m & f for m in movers for f in fixed)
    return sum(s.volume for s in shared if s is not None)


panel = [rack_panel().shape]
device = leaves(jetkvm_placed().shape)
body = [p for p in device if p.label in ("Case", "Front cover", "Back cover")]
buttons = [bd.Pos(0, STEP_BUTTON_YD - SIDE_FEATURE_YD, 0) * p for p in device if p.label == "Button"]
assert len(body) == 3 and len(buttons) == 2, (len(body), len(buttons))
case = body + buttons
plugs = [plug(-14.32, 12.63, 7.5, 13.0), plug(-5.48, 12.63, 7.5, 13.0), plug(9.0, 11.47, 22.0, 12.0)]

assert clash([plug(9.0, 11.47, 22.0, 26.0)], panel) > 0, "check cannot see a clash"
print("plugs vs panel:", round(clash(plugs, panel), 4), "mm^3")


def lift_out(parts):
    return max(clash([bd.Pos(0, 0, i * 2.0) * p for p in parts], panel) for i in range(25))


step_buttons = [p for p in device if p.label == "Button"]
assert lift_out(step_buttons) > 0, "lift-out check cannot see a clash"
print("seated device vs panel:", round(clash(case, panel), 4), "mm^3")
print("lift-out 0..48 mm, device body + centred buttons + plugs, worst clash:", round(lift_out(case + plugs), 4), "mm^3")
