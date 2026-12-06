"""Custom Blender two-boy town street still using town-story-engine (bounce + R6 avatars)."""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402
import act as A  # noqa: E402
import walk as W  # noqa: E402
import shots as C  # noqa: E402


def build():
    S = anim.Scene("boys_town_still", duration=1.5, set_name="school_front")
    red = S.actor("red", avatar="red", x=-1.9, y=0.6, yaw=-18)
    ben = S.actor("ben", avatar="ben", x=1.9, y=0.3, yaw=18)
    kai = S.actor("kai", avatar="kai", x=-10.0, y=-2.5, yaw=-90)

    A.wave(red, 0.1, face="happy")
    A.pose(ben, 0.1, "hips", face="grin")
    A.look(ben, 0.15, turn=14)
    W.walk(kai, 0.0, 4.0, -2.5, scene=S)

    C.shot(S, 0.0, [red, ben], size="group", fov=34, az=8, move="push", amount=0.06, pose_t=0.5)
    return S
