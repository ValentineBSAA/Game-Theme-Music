#!/usr/bin/env python3
"""Build an experimental GTM 4.6.8 installer from the verified 4.6.7 release."""
import argparse
import copy
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile
import zipfile

BASE_SHA = "e287f1905c4981537e2756a0827b4bc3eb4364bc30db43d8f987690814ba166d"
HERE = pathlib.Path(__file__).resolve().parent

def apply_patches(source, pairs, name):
    for old, new in pairs:
        if source.count(old) != 1:
            raise ValueError(f"{name}: expected exactly one anchor: {old[:90]}")
        source = source.replace(old, new, 1)
    return source

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=pathlib.Path)
    p.add_argument("output", type=pathlib.Path)
    args = p.parse_args()
    if args.output.exists():
        raise SystemExit("Output exists; choose a new file.")
    if hashlib.sha256(args.baseline.read_bytes()).hexdigest() != BASE_SHA:
        raise SystemExit("Baseline checksum mismatch; use official named 4.6.7 installer.")
    patches = json.loads((HERE / "patches.json").read_text(encoding="utf-8"))
    if not shutil.which("node"):
        raise SystemExit("Node.js is required to syntax-check the patched frontend.")
    with zipfile.ZipFile(args.baseline) as original:
        if original.testzip() is not None:
            raise ValueError("Baseline ZIP is damaged")
        files = original.namelist()
        if len(files) != len(set(files)):
            raise ValueError("Duplicate archive paths")
        hits = [x for x in files if x == "dist/index.js" or x.endswith("/dist/index.js")]
        if len(hits) != 1:
            raise ValueError("Unexpected installer layout")
        prefix = hits[0][:-len("dist/index.js")]
        changes = {}
        for path, pairs in patches.items():
            full = prefix + path
            changes[full] = apply_patches(original.read(full).decode("utf-8"), pairs, path).encode("utf-8")
        for path in ("package.json", "plugin.json"):
            full = prefix + path
            data = json.loads(original.read(full))
            if data.get("version") != "4.6.7":
                raise ValueError("Unexpected version manifest")
            data["version"] = "4.6.8"
            data["description"] = "Game Theme Music 4.6.8 experimental authorized audio playback"
            if path == "plugin.json":
                data["publish"]["description"] = data["description"]
            changes[full] = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        compile(changes[prefix + "main.py"], "main.py", "exec")
        with tempfile.TemporaryDirectory() as tmp:
            entry = pathlib.Path(tmp) / "index.mjs"
            entry.write_bytes(changes[prefix + "dist/index.js"])
            subprocess.run(["node", "--check", str(entry)], check=True)
        # Preserve every untouched entry, original permissions and layout.
        output_tmp = args.output.with_name(args.output.name + ".partial")
        if output_tmp.exists():
            raise ValueError("Temporary output already exists")
        try:
            with zipfile.ZipFile(output_tmp, "x") as out:
                for info in original.infolist():
                    out.writestr(copy.copy(info), changes[info.filename] if info.filename in changes else original.read(info.filename))
            with zipfile.ZipFile(output_tmp) as out:
                if out.testzip() is not None or out.namelist() != files:
                    raise ValueError("Output ZIP validation failed")
                for name in files:
                    if out.read(name) != (changes[name] if name in changes else original.read(name)):
                        raise ValueError("Output byte mismatch: " + name)
            output_tmp.replace(args.output)
        finally:
            output_tmp.unlink(missing_ok=True)
    print("Built:", args.output)
    print("SHA256:", hashlib.sha256(args.output.read_bytes()).hexdigest())
    print("Syntax and ZIP integrity checks passed. Physical Steam Deck test still required.")

if __name__ == "__main__":
    main()
