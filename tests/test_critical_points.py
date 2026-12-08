import json

import pytest

from analysis import (
    find_critical_points,
    sample_function,
    parse_input,
    _fmt,
)

VALID = {"local minimum", "local maximum", "saddle point", "undetermined"}


# classification
@pytest.mark.parametrize("expr, variables, expected", [
    ("x**2 + y**2",        "x y",     ["local minimum"]),
    ("-x**2 - y**2",       "x y",     ["local maximum"]),
    ("x**2 - y**2",        "x y",     ["saddle point"]),
    ("x**3 - 3*x + y**2",  "x y",     ["local minimum", "saddle point"]),
    ("x**4 + y**4",        "x y",     ["undetermined"]),   # H = 0 at origin
    ("x + y",              "x y",     []),                # no critical points
    ("exp(2*x)",           "x",       []),                # gradient never vanishes

    # 3 variables
    ("x**2 + y**2 + z**2",        "x y z", ["local minimum"]),
    ("-x**2 - y**2 - z**2",       "x y z", ["local maximum"]),
    ("x**2 + y**2 - z**2",        "x y z", ["saddle point"]),
    ("x**2 + y**2 + z**4",        "x y z", ["undetermined"]),   # zero eigenvalue

    # 4 variables
    ("x**2 + y**2 + z**2 + w**2",     "x y z w", ["local minimum"]),
    ("x**2 + y**2 - z**2 - w**2",     "x y z w", ["saddle point"]),
])
def test_classifications(expr, variables, expected):
    result = find_critical_points(expr, variables)
    assert result["ok"]
    got = sorted(p["classification"] for p in result["critical_points"])
    assert got == sorted(expected)
    # every classification is from the known vocabulary
    assert all(p["classification"] in VALID for p in result["critical_points"])


# input errors

def test_undeclared_variable_is_friendly_error():
    result = find_critical_points("x**2 + z", "x y")
    assert not result["ok"]
    assert "not declared" in result["error"]


def test_empty_expression():
    result = find_critical_points("", "x y")
    assert not result["ok"]


def test_empty_variables():
    result = find_critical_points("x**2", "")
    assert not result["ok"]


def test_unparseable_expression():
    result = find_critical_points("x**2 + *", "x")
    assert not result["ok"]


def test_parse_input_returns_symbols():
    f, variables = parse_input("x**2 + y**2", "x y")
    assert [v.name for v in variables] == ["x", "y"]


def test_caret_is_power_not_xor():
    # sympify converts ^ to ** — the syntax reference promises this
    f, _ = parse_input("x^2", "x")
    assert f == parse_input("x**2", "x")[0]


# degenerate gradients

def test_zero_gradient_component_is_a_family_not_a_crash():
    # declared y is unused: solve() would return a dict WITHOUT the y key
    result = find_critical_points("x**2 + z**2", "x y z")
    assert result["ok"]
    assert result["critical_points"] == []
    assert "lines/sheets" in result["warning"]


def test_unused_declared_variable_same_story():
    result = find_critical_points("x**2", "x y")
    assert result["ok"]
    assert result["critical_points"] == []
    assert result["warning"]


def test_flat_function():
    result = find_critical_points("3", "x y")
    assert result["ok"]
    assert result["critical_points"] == []
    assert "identically zero" in result["warning"]


def test_parametric_family_reported_not_crashed():
    # x**2*y: critical set is the line x = 0 — solve returns a dict
    # missing y. must be reported as a skipped family
    result = find_critical_points("x**2*y", "x y")
    assert result["ok"]
    assert result["critical_points"] == []
    assert "curves/families" in result["warning"]


def test_transcendental_refused_with_message():
    # sin(x**y) monster: refused up front
    result = find_critical_points("sin(x**y)", "x y")
    assert result["ok"]
    assert result["critical_points"] == []
    assert "non-linear" in result["warning"]


def test_linear_argument_is_allowed():
    # exp(2*x) has a function with a LINEAR argument — the guard
    # must NOT refuse it (it's solvable: no solutions, since exp > 0)
    result = find_critical_points("exp(2*x)", "x")
    assert result["ok"]
    assert result["critical_points"] == []
    assert result["warning"] is None


# steps payload

def test_steps_structure():
    result = find_critical_points("x**2 + y**2", "x y")
    assert result["ok"]

    ids = [s["id"] for s in result["steps"]]
    assert ids == ["parse", "gradient", "jacobian", "critical", "hessian", "classify"]

    for step in result["steps"]:
        assert step["title"]

    # gradient step: one item per variable, each with LaTeX
    grad_step = next(s for s in result["steps"] if s["id"] == "gradient")
    assert len(grad_step["items"]) == 2
    assert all("latex" in it for it in grad_step["items"])

    # matrix steps carry bmatrix LaTeX
    hess_step = next(s for s in result["steps"] if s["id"] == "hessian")
    assert r"\begin{bmatrix}" in hess_step["matrix_latex"]


def test_latex_fields_present():
    result = find_critical_points("x**2 + y**2", "x y")
    assert result["ok"]
    assert result["expression_latex"]
    assert r"\begin{bmatrix}" in result["hessian_latex"]
    cp = result["critical_points"][0]
    assert cp["point_latex"]
    assert cp["hessian_at_latex"]
    assert len(cp["eigenvalues"]) == 2
    assert len(cp["eigenvectors"]) == 2


def test_fmt():
    assert _fmt(2.0) == "2"
    assert _fmt(-1) == "-1"
    assert _fmt(0.70710678118) == "0.7071"
    assert _fmt("x") == "x"          # non-numeric passes through

# testing solve first, represent later implementation

def test_curve_payload():
    raw = sample_function("x**3 - 3*x", ["x"])
    data = json.loads(raw)
    assert data["ok"]
    assert data["type"] == "curve"
    assert len(data["points"]) == 50          # default resolution

    # standardized marker keys: x, z, kind — sorted by x
    pts = sorted(data["critical_points"], key=lambda p: p["x"])
    assert pts == [
        {"x": -1.0, "z": 2.0,  "kind": "local maximum"},
        {"x": 1.0,  "z": -2.0, "kind": "local minimum"},
    ]


def test_surface_payload():
    raw = sample_function("x**2 + y**2", ["x", "y"])
    data = json.loads(raw)
    assert data["ok"]
    assert data["type"] == "surface"
    assert data["nx"] == 50 and data["ny"] == 50
    assert len(data["x"]) == len(data["y"]) == len(data["z"]) == 2500

    assert data["critical_points"] == [
        {"x": 0.0, "y": 0.0, "z": 0.0, "kind": "local minimum"}
    ]


def test_analysis_only_for_three_variables():
    raw = sample_function("x**2 + y**2 + z**2", ["x", "y", "z"])
    data = json.loads(raw)
    assert data["ok"]
    assert data["type"] == "none"
    assert data["plot_note"]                    # the UI shows this
    assert data["critical_points"] == []       # nothing to plot

    # but the ANALYSIS is complete: 3 eigenvalues at the origin
    analysis = data["analysis"]
    assert analysis["ok"]
    cp = analysis["critical_points"][0]
    assert cp["classification"] == "local minimum"
    assert len(cp["eigenvalues"]) == 3


def test_complex_critical_points_solved_but_not_plotted():
    # x**3 + x: gradient 3x**2 + 1 = 0 -> x = ±i/sqrt(3) — complex
    # the analysis keeps them but the plot must skip them silently
    raw = sample_function("x**3 + x", ["x"])
    data = json.loads(raw)
    assert data["ok"]
    assert data["type"] == "curve"
    assert len(data["analysis"]["critical_points"]) == 2
    assert data["critical_points"] == []       # both are imaginary — nothing to plot


def test_singularities_become_nulls_not_nan():
    # 1/x at x = 0: inf must be cleaned to null so the JSON is strict
    raw = sample_function("1/x", ["x"], resolution=51)
    data = json.loads(raw)                     # would raise on NaN/inf
    assert data["ok"]
    assert data["type"] == "curve"
    # x = 0 sits at the middle of the 51-point grid
    assert data["points"][25][1] is None
    assert all(f is None or isinstance(f, float) for _, f in data["points"])


def test_transcendental_still_gets_a_plot():
    raw = sample_function("sin(x**y)", ["x", "y"])
    data = json.loads(raw)
    assert data["ok"]
    assert data["type"] == "surface"          # plot is best-effort
    assert "non-linear" in data["analysis"]["warning"]
    assert data["critical_points"] == []


def test_plot_failure_never_loses_analysis(monkeypatch):
    import analysis

    def boom(*args, **kwargs):
        raise RuntimeError("lambdify exploded")

    monkeypatch.setattr(analysis, "lambdify", boom)

    raw = sample_function("x**2 + y**2", ["x", "y"])
    data = json.loads(raw)
    assert data["ok"]
    assert data["type"] == "none"
    assert "Plotting failed" in data["plot_note"]
    assert data["analysis"]["ok"]
    assert data["analysis"]["critical_points"][0]["classification"] == "local minimum"


def test_errors_are_json_never_exceptions():
    # every failure mode returns {"ok": false, ...}, never raises
    for expr, variables in [("", ["x"]), ("x**2 + *", ["x"]), ("x + y", ["x"])]:
        raw = sample_function(expr, variables)
        data = json.loads(raw)
        assert not data["ok"]
        assert data["error"]


def test_resolution_is_respected():
    raw = sample_function("x**2", ["x"], resolution=97)
    data = json.loads(raw)
    assert len(data["points"]) == 97