"""Identify an image and compare packaged runtime files with this checkout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from verify_container import docker

ROOT = Path(__file__).resolve().parent
RUNTIME = ("api.py", "detector.py", "detector.json")
INSIDE = """import hashlib, json
from pathlib import Path
names = ("api.py", "detector.py", "detector.json")
print(json.dumps({name: hashlib.sha256(Path(name).read_bytes()).hexdigest()
                  for name in names}))
"""

def report(tag, config_name="detector.json"):
    data = json.loads(docker("image", "inspect", tag))[0]
    image_id = data["Id"]
    if re.fullmatch(r"sha256:[0-9a-f]{64}", image_id) is None:
        raise ValueError("unexpected image ID")
    line = (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines()[0]
    base = re.fullmatch(r"FROM (\S+@sha256:[0-9a-f]{64})", line)
    if base is None:
        raise ValueError("Dockerfile base is not pinned")
    expected = {name: sha256((ROOT / (config_name if name == "detector.json" else name))
                             .read_bytes()).hexdigest() for name in RUNTIME}
    observed = json.loads(docker("run", "--pull=never", "--rm", "--network", "none",
                                 image_id, "python", "-c", INSIDE))
    if observed != expected:
        differing = sorted(name for name in set(observed) | set(expected)
                           if observed.get(name) != expected.get(name))
        raise ValueError(f"image files differ: {', '.join(differing)}")
    config = json.loads((ROOT / config_name).read_text(encoding="utf-8"))
    return {"image_id": image_id, "tag": tag, "platform": f"{data['Os']}/{data['Architecture']}",
            "base_in_dockerfile": base[1], "model": config["model"],
            "runtime_sha256": expected}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", default="visual-defect-course:local")
    parser.add_argument("--config", choices=("detector.json", "detector-candidate.json"),
                        default="detector.json", help="expected source configuration")
    parser.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    result = report(args.image, args.config)
    if args.summary:
        print("base: digest pinned in Dockerfile")
        print("image ID: sha256 recorded")
        print(f"runtime files match: {len(result['runtime_sha256'])}/3")
        print(f"model: {result['model']}")
    else:
        print(json.dumps(result, indent=2))
