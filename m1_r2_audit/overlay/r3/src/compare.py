"""T=200 label consistency between R1 results_v3 and R2 run3, matched by the full sample key."""
import csv, itertools, json, pathlib, sys
M1 = pathlib.Path(__file__).resolve().parents[2]
KEY = ("phi", "K", "scale", "U_norm", "seed", "level")

def key(r):
    return (r["phi"], int(r["K"]), float(r["scale"]), float(r["U_norm"]), int(r["seed"]), float(r["level"]))

def grid(c):
    return set(itertools.product(c["phi"], c["K"], map(float, c["scales"]), map(float, c["U_norm"]), c["seeds"], map(float, c["levels"])))

def compare(r1, r2, expected):
    problems = []
    for name, rows in (("R1", r1), ("R2", r2)):
        ks = [key(r) for r in rows]
        if len(ks) != len(expected): problems.append(f"{name}: {len(ks)} rows, expected {len(expected)}")
        if len(set(ks)) != len(ks): problems.append(f"{name}: duplicate keys")
        if set(ks) != expected: problems.append(f"{name}: key set differs from preregistered grid")
    if problems:
        return dict(verdict="unverified", problems=problems, compared=0, changed=None)
    new = {key(r): r for r in r2}; changed = []
    for o in r1:
        n = new[key(o)]
        label = n["ref_status"] if n["ref_status"] == n["pert_status"] else f"{n['ref_status']}/{n['pert_status']}"
        if o["status"] != label or int(o["steps"]) != int(n["common_steps"]):
            changed.append(dict(zip(KEY, key(o)), r1_status=o["status"], r2_status=label, r1_steps=o["steps"], r2_steps=n["common_steps"]))
    return dict(verdict="consistent" if not changed else "inconsistent", problems=[], compared=len(r1), changed=changed)

def read(p):
    with open(p) as f: return list(csv.DictReader(f))

if __name__ == "__main__":
    c = json.loads((M1 / "r1/configs/r1.json").read_text())["perturbation"]
    r1, r2 = read(M1 / "r1/results_v3/perturbation_runs.csv"), read(M1 / "r2/run3/short_T200.csv")
    out = compare(r1, r2, grid(c))
    # second check of sample correspondence: stored initial norm and D0 must agree bit for bit
    first = {key(r): (float(r["reference_norm"]), float(r["distance"])) for r in read(M1 / "r1/results_v3/perturbation.csv") if r["step"] == "0"}
    out["initial_state_samples_compared"] = sum(key(r) in first for r in r2)
    out["initial_state_mismatches"] = sum(first.get(key(r)) != (float(r["ref_initial_norm"]), float(r["D0"])) for r in r2)
    if out["initial_state_mismatches"] and out["verdict"] == "consistent": out["verdict"] = "unverified"
    pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1)); print(json.dumps(out))
    sys.exit(0 if out["verdict"] == "consistent" else 1)
