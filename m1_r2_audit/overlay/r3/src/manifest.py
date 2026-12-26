"""Manifest with file-SET verification: missing, changed and unregistered files all fail.

generate <root> <manifest_dir> <name>     verify <root> <manifest.json>

Exclusions, exhaustive:
  1. anything under a directory named .git
  2. *.pyc files inside a __pycache__ directory
  3. exactly two files: the manifest being written/verified and its <name>.sha256 list
     (a manifest cannot contain its own hash; other manifests are ordinary registered files)
Empty directories are not tracked. Symlinks are registered by their target text.
"""
import hashlib, json, os, pathlib, subprocess, sys

def excluded(rel, own):
    parts = rel.split("/")
    return ".git" in parts or (rel.endswith(".pyc") and "__pycache__" in parts) or rel in own

def scan(root, own):
    out = {}
    for d, dirs, files in os.walk(root):
        for n in files + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            p = pathlib.Path(d) / n; rel = p.relative_to(root).as_posix()
            if excluded(rel, own): continue
            out[rel] = "symlink:" + os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest()
    return dict(sorted(out.items()))

def own_paths(root, manifest):
    m = pathlib.Path(manifest).resolve()
    return {p.relative_to(pathlib.Path(root).resolve()).as_posix() for p in (m, m.with_suffix(".sha256"))}

def generate(root, manifest, extra=None):
    root = pathlib.Path(root).resolve(); own = own_paths(root, manifest); files = scan(root, own)
    pathlib.Path(manifest).write_text(json.dumps(dict(extra or {}, exclusions=__doc__.split("Exclusions, exhaustive:")[1],
                                                     self_excluded=sorted(own), count=len(files), sha256=files), indent=1))
    pathlib.Path(manifest).with_suffix(".sha256").write_text("".join(f"{v}  {k}\n" for k, v in files.items() if not v.startswith("symlink:")))

def verify(root, manifest):
    root = pathlib.Path(root).resolve(); want = json.loads(pathlib.Path(manifest).read_text())["sha256"]
    have = scan(root, own_paths(root, manifest))
    return dict(missing=sorted(set(want) - set(have)), extra=sorted(set(have) - set(want)),
                changed=sorted(k for k in set(want) & set(have) if want[k] != have[k]))

if __name__ == "__main__":
    cmd, root = sys.argv[1], sys.argv[2]
    if cmd == "generate":
        git = lambda *a: subprocess.check_output(["git", "-C", root, *a], text=True).rstrip("\n")
        generate(root, pathlib.Path(sys.argv[3]) / f"{sys.argv[4]}.json",
                 dict(git_commit=git("rev-parse", "HEAD"), git_branch=git("branch", "--show-current"),
                      git_status=git("status", "--porcelain=v1", "--untracked-files=all").splitlines()))
    elif cmd == "verify":
        r = verify(root, sys.argv[3]); ok = not any(r.values())
        print("OK" if ok else "FAIL", {k: (len(v), v[:10]) for k, v in r.items()}); sys.exit(0 if ok else 1)
    else:
        sys.exit(2)
