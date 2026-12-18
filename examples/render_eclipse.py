"""Render the original B2 eclipse background with no media, textures or private mesh."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VFX = ROOT / "production" / "Concorde-PathTrace" / "vnext" / "release-vnext04" / "vfx" / "src"
sys.path.insert(0, str(VFX))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frame", type=int, default=1565, help="Camera03 frame F1440 to F1661")
    p.add_argument("--width", type=int, default=960, help="Raster width, 160 to 5120")
    p.add_argument("--steps", type=int, default=48, help="Line-of-sight integration samples (8 to 320)")
    p.add_argument("--output", type=Path, default=Path("output/eclipse.png"))
    p.add_argument("--camera-only", action="store_true", help="Print physical camera values; no GPU or image is required")
    args = p.parse_args()
    if not 1440 <= args.frame <= 1661 or not 160 <= args.width <= 5120 or not 8 <= args.steps <= 320:
        p.error("Use --frame 1440..1661, --width 160..5120 and --steps 8..320")
    from camera import camera
    a = camera(args.frame - 1440)
    if args.camera_only:
        print(f"F{args.frame} focus={a['focusM']:.3f} m; f={a['fmm']:.3f} mm; f/{a['iris']:.1f}; moon focal-plane radius={a['radius']:.3f} px at 2560 wide")
        return
    if args.output.suffix.lower() != ".png":
        p.error("--output must be a .png path")
    if args.output.exists():
        p.error("Output already exists; choose a new PNG filename")
    from gpu import GPU, H, W, texarray, tone
    from PIL import Image
    w = args.width
    h = round(w * H / W)
    renderer = GPU((w, h), args.steps)
    try:
        # In the film, wake refraction belongs to visible aircraft exhaust. The
        # aircraft mesh is not distributed. Do not paint a ghost wake in this demo.
        renderer.heatScale = 0.0
        hdr = texarray(renderer.sunpass(a))[:, :, :3]
        rgb = tone(hdr)
        if rgb.max() <= rgb.min():
            raise RuntimeError("The GPU produced a flat frame")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(rgb).save(args.output)
    finally:
        renderer.release()
    print(f"{args.output} ({w}x{h}; procedural sun/background pass only)")
if __name__ == "__main__":
    main()
