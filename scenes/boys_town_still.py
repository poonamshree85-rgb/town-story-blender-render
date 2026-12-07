"""Dynamic 1-picture Beta Test still with custom cast + timed faces2.zip emotion swaps."""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402
import act as A  # noqa: E402
import shots as C  # noqa: E402


def build():
    set_name = os.environ.get("STILL_SET", "school_front") or "school_front"
    c_left = os.environ.get("STILL_CHAR_LEFT", "kip_c") or "kip_c"
    c_right = os.environ.get("STILL_CHAR_RIGHT", "mia") or "mia"
    f_left = os.environ.get("STILL_FACE_LEFT", "shock") or "shock"
    f_right = os.environ.get("STILL_FACE_RIGHT", "love") or "love"

    S = anim.Scene("boy_girl_faces_test", duration=1.5, set_name=set_name)
    left = S.actor("char_l", avatar=c_left, x=-2.0, y=0.4, yaw=-14)
    right = S.actor("char_r", avatar=c_right, x=2.0, y=0.4, yaw=14)

    # Timed emotion swaps using faces2.zip decals
    left.face(0.0, "neutral")
    A.pose(left, 0.1, "shrug", face="sad")
    left.face(0.6, f_left)

    right.face(0.0, "neutral")
    A.wave(right, 0.1, face="happy")
    right.face(0.6, f_right)

    C.shot(S, 0.0, [left, right], size="group", fov=34, az=0, world_az=True, move="push", amount=0.05, pose_t=0.7)
    return S
