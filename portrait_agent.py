"""Portrait agent: downloads the current GitHub avatar and keeps a local copy."""
import io, json, pathlib, urllib.request
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent

def main():
    user = json.loads((ROOT / "profile.json").read_text(encoding="utf-8"))["user"]
    try:
        req = urllib.request.Request(f"https://github.com/{user}.png?size=460",
                                     headers={"User-Agent": "profile-panel"})
        with urllib.request.urlopen(req, timeout=30) as r:
            img = Image.open(io.BytesIO(r.read())).convert("RGBA")
        bg = Image.new("RGBA", img.size, "white")
        bg.alpha_composite(img)
        bg.convert("RGB").resize((460, 460), Image.LANCZOS).save(ROOT / "avatar.png")
        print("Avatar updated")
    except Exception as e:  # keep the last good avatar
        print(f"::warning::Avatar download failed: {e}")

if __name__ == "__main__":
    main()
