"""Build and bake every scene before starting expensive Blender matrix jobs."""
import os
from pathlib import Path
import sys


def main():
    clip = Path(sys.argv[1]).resolve()
    root = clip.parents[2]
    sys.path.insert(0, str(root / 'bounce' / 'tools'))
    os.chdir(root)
    import plan_story

    plan = plan_story.Plan(str(clip))
    errors = []
    for index, beat in enumerate(plan.p['beats']):
        try:
            scene = plan_story.build_beat(plan, index)
            data = scene.bake(plan_story.FPS)
            if not data['frames']:
                raise ValueError('Scene contains no frames')
            print(f"Scene {index}: built and baked {len(data['frames'])} frames OK", flush=True)
        except Exception as error:
            errors.append(f"Scene {index} ({beat['text'][:70]}): {type(error).__name__}: {error}")
    if errors:
        raise SystemExit('Animation preflight failed:\n' + '\n'.join(errors))
    print(f"Animation preflight passed: {len(plan.p['beats'])} scenes", flush=True)


if __name__ == '__main__':
    main()
