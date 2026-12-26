import importlib.util, json, pathlib, sys
import pytest
R3 = pathlib.Path(__file__).resolve().parents[1]

def load(name):
    s = importlib.util.spec_from_file_location("r3_" + name, R3 / "src" / f"{name}.py"); m = importlib.util.module_from_spec(s)
    saved = sys.modules.pop("mutation", None); s.loader.exec_module(m)
    return m
M, C, X = load("manifest"), load("compare"), load("mutation")

@pytest.fixture
def tree(tmp_path):
    (tmp_path / "a").mkdir(); (tmp_path / "man").mkdir()
    (tmp_path / "a/x.txt").write_text("x"); (tmp_path / "y.txt").write_text("y")
    m = tmp_path / "man/m.json"; M.generate(tmp_path, m)
    return tmp_path, m

def test_manifest_clean_tree_passes(tree):
    assert not any(M.verify(*tree).values())

@pytest.mark.parametrize("change,field", [
    (lambda r: (r / "y.txt").unlink(), "missing"),
    (lambda r: (r / "y.txt").write_text("z"), "changed"),
    (lambda r: (r / "new.txt").write_text("n"), "extra"),
    (lambda r: (r / "a/.hidden").write_text("n"), "extra"),
    (lambda r: ((r / "__pycache__").mkdir(), (r / "__pycache__/evil.py").write_text("n")), "extra"),
    (lambda r: (r / "man/manifest_other.json").write_text("{}"), "extra"),
    (lambda r: (r / "link").symlink_to("y.txt"), "extra")])
def test_manifest_detects(tree, change, field):
    root, m = tree; change(root); out = M.verify(root, m)
    assert out[field] and not any(v for k, v in out.items() if k != field)

def test_manifest_stated_exclusions_only(tree):
    root, m = tree; (root / ".git").mkdir(); (root / ".git/o").write_text("1")
    (root / "__pycache__").mkdir(); (root / "__pycache__/a.pyc").write_text("1")
    assert not any(M.verify(root, m).values())

BASE = {"t::test_target": ("passed", ""), "t::test_other": ("passed", "")}
@pytest.mark.parametrize("results,verdict", [
    ({"t::test_target": ("failed", "AssertionError: x")}, "valid"),
    ({"t::test_target": ("failed", "Failed: DID NOT RAISE ValueError")}, "valid"),
    ({"t::test_target": ("failed", "ImportError: no module")}, "unverified"),
    ({"t::test_target": ("failed", "NameError: q")}, "unverified"),
    ({"t::test_other": ("failed", "AssertionError")}, "unverified"),
    ({"t::test_target": ("error", "SyntaxError")}, "invalid_error_only"),
    ({"t::test_target": ("passed", "")}, "not_detected")])
def test_judge(results, verdict):
    assert X.judge(results, BASE, "test_target")[0] == verdict

def test_judge_ignores_tests_failing_on_baseline():
    assert X.judge({"t::test_target": ("failed", "AssertionError")}, {"t::test_target": ("failed", "")}, "test_target")[0] == "unverified"

EXP = {("p", 1, 1.0, 1.0, s, 0.5) for s in (0, 1)}
def rows(kind):
    base = dict(phi="p", K="1", scale="1.0", U_norm="1.0", level="0.5")
    extra = dict(status="finite", steps="200") if kind == 1 else dict(ref_status="finite", pert_status="finite", common_steps="200")
    return [dict(base, seed=str(s), **extra) for s in (0, 1)]

def test_compare_consistent_regardless_of_order():
    assert C.compare(rows(1), rows(2)[::-1], EXP)["verdict"] == "consistent"

@pytest.mark.parametrize("edit", [lambda r: r.pop(), lambda r: r.append(dict(r[0])), lambda r: r[0].update(K="4"),
                                  lambda r: r[0].update(scale="2.0"), lambda r: r[0].update(U_norm="10.0"), lambda r: r[1].update(seed="0")])
def test_compare_bad_correspondence_is_unverified(edit):
    r = rows(2); edit(r)
    out = C.compare(rows(1), r, EXP)
    assert out["verdict"] == "unverified" and out["changed"] is None

@pytest.mark.parametrize("edit", [dict(pert_status="collapsed"), dict(common_steps="199")])
def test_compare_reports_changes(edit):
    r = rows(2); r[0].update(edit)
    out = C.compare(rows(1), r, EXP)
    assert out["verdict"] == "inconsistent" and len(out["changed"]) == 1
