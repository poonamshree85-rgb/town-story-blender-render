"""Boy (kip_c) + Girl (mia) in good clothes with timed faces2.zip emotion swaps."""
import os
import sys

B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim  # noqa: E402
import act as A  # noqa: E402
import shots as C  # noqa: E402


def build():
    S = anim.Scene("boy_girl_faces_test", duration=1.5, set_name="school_front")
    boy = S.actor("kip", avatar="kip_c", x=-2.0, y=0.4, yaw=-14)
    girl = S.actor("maya", avatar="mia", x=2.0, y=0.4, yaw=14)

    # Timed emotion swaps using faces2.zip decals
    boy.face(0.0, "neutral")
    A.pose(boy, 0.1, "shrug", face="sad")
    boy.face(0.6, "shock")

    girl.face(0.0, "neutral")
    A.wave(girl, 0.1, face="happy")
    girl.face(0.6, "love")

    C.shot(S, 0.0, [boy, girl], size="group", fov=34, az=0, world_az=True, move="push", amount=0.05, pose_t=0.7)
    return S
