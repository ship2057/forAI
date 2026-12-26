"""Mutation run with per-test evidence. A detection counts only if a PRE-LISTED test of the targeted
property passes on the baseline and fails on the mutant with an assertion (or DID NOT RAISE)."""
import difflib, json, os, pathlib, re, shutil, subprocess, sys, tempfile
import xml.etree.ElementTree as ET
M1 = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(M1 / "r2/src"))
from mutation import MUTANTS                      # same mutants as R2, unchanged
SUITES = ["tests", "r1/tests", "r2/tests"]
TARGETS = {
 "transport_swapped_S": "test_transform_matches_reference|test_equivariance|test_covariance_every_node",
 "edge_direction_reversed": "test_aggregate_hand_computed|test_covariance_every_node|test_snapshot_checker",
 "weights_ignored": "test_aggregate_hand_computed|test_covariance_every_node|test_snapshot_checker",
 "concat_order": "test_covariance_every_node|test_vectorised_matches_reference",
 "gram_scaled": "test_covariance_every_node|test_vectorised_matches_reference|test_snapshot_checker",
 "reference_inplace": "test_vectorised_matches_reference|test_chain_order_dependence|test_inplace_depends_on_order",
 "path_order": "test_order_and_noncommutation|test_concatenation|test_local_basis_covariance",
 "path_no_consecutive_check": "test_path_rejects_nonconsecutive|test_nonconsecutive_rejected",
 "collapse_checks_reference_only": "test_every_status_combination|test_perturbed_keeps_evolving",
 "perturbed_replaced_by_reference": "test_every_status_combination|test_perturbed_keeps_evolving",
 "zero_reported_as_collapsed": "test_every_status_combination",
}
ASSERTION = re.compile(r"^(AssertionError|assert\b|Failed: DID NOT RAISE)")

def judge(results, baseline, pattern):
    """results/baseline: {test_id: (outcome, message)}; outcome in passed/failed/error/skipped."""
    errors = [t for t, (o, _) in results.items() if o == "error"]
    valid, other = [], []
    for t, (o, msg) in results.items():
        if o != "failed": continue
        ok = re.search(pattern, t) and baseline.get(t, ("",))[0] == "passed" and ASSERTION.match(msg.strip())
        (valid if ok else other).append(t)
    if valid: return "valid", valid, other, errors
    return ("invalid_error_only" if errors and not other else "unverified" if other else "not_detected"), valid, other, errors

def parse(xml):
    out = {}
    for c in ET.parse(xml).getroot().iter("testcase"):
        tid = f"{c.get('classname')}::{c.get('name')}"
        bad = next((x for x in c if x.tag in ("failure", "error", "skipped")), None)
        out[tid] = ("passed", "") if bad is None else ({"failure": "failed", "error": "error", "skipped": "skipped"}[bad.tag], bad.get("message", ""))
    return out

def run(name, evidence):
    d = pathlib.Path(tempfile.mkdtemp()) / "m1"
    shutil.copytree(M1, d, ignore=shutil.ignore_patterns(".git", "results*", "run[0-9]", "repro", "logs", "audit[0-9]", "__pycache__"))
    info = {}
    if name:
        rel, old, new = MUTANTS[name]; f = d / rel; s = f.read_text(); count = s.count(old)
        t = s.replace(old, new); f.write_text(t)
        compile(t, rel, "exec")                                   # a syntax error aborts the whole run
        info = dict(file=rel, old=old, new=new, injection_sites=count,
                    diff="".join(difflib.unified_diff(s.splitlines(True), t.splitlines(True), rel, rel)))
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1"); results, codes = {}, {}
    for suite in SUITES:
        xml = evidence / f"{name or 'baseline'}__{suite.replace('/', '_')}.xml"
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", suite, "-p", "no:cacheprovider", f"--junitxml={xml}"], cwd=d, env=env, capture_output=True, text=True)
        codes[suite] = p.returncode
        results.update({f"{suite}/{k}": v for k, v in parse(xml).items()})
    shutil.rmtree(d.parent)
    return info, results, codes

if __name__ == "__main__":
    res = pathlib.Path(sys.argv[1]).resolve(); ev = res / "junit"; ev.mkdir()
    assert set(TARGETS) == set(MUTANTS)
    _, base, codes = run(None, ev)
    base_ok = all(c == 0 for c in codes.values())
    out = dict(baseline=dict(exit_codes=codes, tests=len(base), passed=sum(v[0] == "passed" for v in base.values())), mutants={})
    for i, name in enumerate(MUTANTS, 1):
        info, r, codes = run(name, ev)
        verdict, valid, other, errors = judge(r, base, TARGETS[name])
        if info["injection_sites"] != 1: verdict = "invalid_injection"
        if any(c not in (0, 1) for c in codes.values()): verdict = "invalid_environment"
        missing = sorted(set(base) - set(r))
        out["mutants"][name] = dict(id=f"MUT-{i:02d}", **info, targets=TARGETS[name], exit_codes=codes, verdict=verdict,
            valid_detections={t: r[t][1][:300] for t in valid}, valid_count=len(valid),
            non_target_or_non_assertion_failures={t: r[t][1][:300] for t in other}, errors={t: r[t][1][:300] for t in errors},
            baseline_tests_not_run=missing)
        print(f"MUT-{i:02d}", name, verdict, len(valid), "valid,", len(other), "other,", len(errors), "errors")
    n = sum(m["verdict"] == "valid" for m in out["mutants"].values())
    out.update(baseline_passes=base_ok, valid_detected=n, total=len(MUTANTS))
    (res / "mutation_evidence.json").write_text(json.dumps(out, indent=1)); print("valid", n, "/", len(MUTANTS), "baseline_passes", base_ok)
    sys.exit(0 if base_ok and n == len(MUTANTS) else 1)
