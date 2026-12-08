import json
import math

import numpy as np
from sympy import (
    symbols, sympify, diff, hessian, solve, SympifyError, lambdify,
    Matrix, Function, latex, Poly,
)


def _fmt(value):
    """compact display string: 2.0 -> '2', 0.70710678 -> '0.7071'"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    if abs(v - round(v)) < 1e-10:
        return str(int(round(v)))
    return f"{v:.4g}"


def _latex_matrix(M):
    """SymPy Matrix -> bmatrix LaTeX string"""
    rows = [
        " & ".join(latex(M[i, j]) for j in range(M.shape[1]))
        for i in range(M.shape[0])
    ]
    return r"\begin{bmatrix}" + r" \\ ".join(rows) + r"\end{bmatrix}"


# input parser
def parse_input(expression_str, variables_str):
    """
    parse user strings into (function, variables)

    raises an error on bad input
    """
    if not expression_str or not expression_str.strip():
        raise ValueError("Expression is empty.")
    if not variables_str or not variables_str.strip():
        raise ValueError("Variable list is empty.")

    try:
        f = sympify(expression_str)
    except (SympifyError, SyntaxError) as e:
        raise ValueError(f"Could not parse expression: {e}")

    variables = symbols(variables_str)
    if not isinstance(variables, (list, tuple)):
        variables = (variables,)
    variables = list(variables)

    # check if we have variables that are not declared in the expression, or are unused
    declared = set(variables)
    actual = f.free_symbols
    missing = actual - declared
    unused = declared - actual

    if missing:
        names = ", ".join(sorted(s.name for s in missing))
        raise ValueError(
            f"Expression contains variable(s) not declared: {names}. "
            f"Add them to the variable list."
        )
    if unused:
        names = ", ".join(sorted(s.name for s in unused))
        print(f"Warning: declared variable(s) {names} do not appear in the expression.")

    return f, variables


def compute_gradient(f, variables):
    return [diff(f, v) for v in variables]


def _is_transcendental(gradient, variables):
    """
    true if any gradient term applies a function to an argument that is
    NON-LINEAR in the variables — e.g. cos(x**y), exp(x*y), log(x + y)**2.

    linear arguments (x, 2*x, x + 1) are safe to hand to solve().
    non-polynomial arguments we can't classify are refused too —
    solve() on those can hang, and Pyodide runs on the main thread,
    which would freeze the whole page.
    """
    varset = set(variables)
    for g in gradient:
        for fn in g.atoms(Function):
            for a in fn.args:
                if not (a.free_symbols & varset):
                    continue          # constant argument — harmless
                try:
                    if Poly(a, *variables).total_degree() > 1:
                        return True
                except Exception:
                    return True        # not a polynomial in our vars — refuse
    return False


def find_solutions(gradient, variables):
    """
    returns (solutions, warning).

    solutions: list of dicts {Symbol: value} — GUARANTEED to contain every
    declared variable. anything else is mathematically a family of critical
    points (a line, a sheet), not an isolated point, and is reported as a
    warning instead of crashing downstream.
    """
    zero_components = [v.name for v, g in zip(variables, gradient) if g == 0]

    if len(zero_components) == len(variables):
        return [], ("The gradient is identically zero (flat function). "
                    "Every point is critical — no isolated points to classify.")

    if zero_components:
        names = ", ".join(zero_components)
        return [], (
            f"∂f/∂{names} ≡ 0, so f does not depend on {names} near its "
            f"critical set — the critical points form lines/sheets rather "
            f"than isolated points, and cannot be classified individually."
        )

    if _is_transcendental(gradient, variables):
        return [], (
            "The gradient involves functions of non-linear arguments "
            "(e.g. sin(x**y)); symbolic solving was skipped to keep the "
            "page responsive. The plot is still shown."
        )

    try:
        raw = solve(gradient, variables, dict=True)
    except Exception as e:
        return [], f"SymPy could not solve the system: {e}"

    solutions, warnings = [], []
    for sol in raw:
        # a solution missing a declared variable = a free direction =
        # a family of critical points, not an isolated one
        if any(v not in sol for v in variables):
            warnings.append(
                "Some critical points form curves/families (a variable is "
                "unconstrained) and were skipped."
            )
            continue
        # free symbols left in the values — same story, parametric family
        if any(v.free_symbols for v in sol.values()):
            warnings.append(
                "Some critical points form curves/families and were skipped."
            )
            continue
        solutions.append(sol)

    warning = "; ".join(dict.fromkeys(warnings)) or None
    return solutions, warning


def hessian_eigenvalues(H_at):
    """
    returns a list of numeric eigenvalues, or None if they can't be computed
    """
    H = H_at.evalf()
    try:
        vals = H.eigenvals()  # dict {eigenvalue: multiplicity}
        out = []
        for val, mult in vals.items():
            out.extend([float(val)] * mult)
        return out
    except Exception:
        pass
    # fallback: numpy eigensolver for matrices sympy can't handle
    try:
        return list(np.linalg.eigvalsh(np.array(H.tolist(), dtype=float)))
    except Exception:
        return None


def hessian_eigendata(H_at):
    """
    eigenvalues AND eigenvectors of the evaluated Hessian, computed once.

    returns {"eigenvalues": [str], "eigenvectors": [[str]], "raw": [float]}
    """
    H = H_at.evalf()
    try:
        Hnum = np.array(H.tolist(), dtype=float)
        if Hnum.ndim == 2 and Hnum.shape[0] == Hnum.shape[1]:
            # symmetric matrix -> eigh: ascending eigenvalues, orthonormal vectors
            w, V = np.linalg.eigh(Hnum)
            return {
                "eigenvalues": [_fmt(v) for v in w],
                "eigenvectors": [
                    [_fmt(V[r, i]) for r in range(V.shape[0])] for i in range(len(w))
                ],
                "raw": [float(v) for v in w],
            }
    except Exception:
        pass
    # sympy fallback for matrices numpy can't handle
    try:
        vals, vecs, raw = [], [], []
        for val, mult, basis in H.eigenvects():
            for _ in range(mult):
                vals.append(_fmt(val))
                raw.append(float(val.evalf()))
                vecs.append([_fmt(c) for c in basis[0]])
        return {"eigenvalues": vals, "eigenvectors": vecs, "raw": raw}
    except Exception:
        raw = hessian_eigenvalues(H_at)
        return {
            "eigenvalues": [_fmt(v) for v in (raw or [])],
            "eigenvectors": [],
            "raw": raw,
        }


def classify_from_eigenvalues(eigenvalues):
    """
    eigenvalue test, works for any number of variables:
    all positive -> local minimum, all negative -> local maximum,
    mixed -> saddle point, any zero -> undetermined
    """
    if eigenvalues is None:
        return "undetermined"
    signs = set()
    for ev in eigenvalues:
        if abs(ev) < 1e-12:     # exact zero or float noise
            return "undetermined"
        signs.add(ev > 0)
    if len(signs) == 1:
        return "local minimum" if True in signs else "local maximum"
    return "saddle point"


def classify_point(H_at):
    """kept for compatibility — classify from the evaluated Hessian"""
    return classify_from_eigenvalues(hessian_eigenvalues(H_at))


def find_critical_points(expression_str, variables_str):
    """
    full analysis — returns a JSON-compatible dictionary with a `steps`
    list the frontend renders as the step-by-step explanation.

    every step carries BOTH plain-text and LaTeX versions; the frontend
    prefers LaTeX (KaTeX) and falls back to text.

    works for ANY number of variables — this is the product; the plot
    is a bonus handled separately in sample_function.
    """
    try:
        f, variables = parse_input(expression_str, variables_str)
    except ValueError as e:
        return {"ok": False, "error": str(e)}

    gradient = compute_gradient(f, variables)
    H = hessian(f, variables)
    solutions, warning = find_solutions(gradient, variables)

    # Jacobian: for a scalar function it is the gradient as a 1×n row matrix
    J = Matrix([gradient])

    var_names = [v.name for v in variables]
    vars_tex = ",\\ ".join(var_names)          # pre-computed: no backslash inside f-string exprs

    steps = [
        {
            "id": "parse",
            "title": "Parse the input",
            "body": f"f({', '.join(var_names)}) = {f}",
            "body_latex": f"f\\left({vars_tex}\\right) = {latex(f)}",
        },
        {
            "id": "gradient",
            "title": "Compute the gradient",
            "body": "The gradient collects all first-order partial derivatives. "
                    "It points in the direction of steepest increase.",
            "body_latex": r"\nabla f = " + _latex_matrix(Matrix(gradient)),
            "items": [
                {
                    "text": f"∂f/∂{v.name} = {g}",
                    "latex": rf"\frac{{\partial f}}{{\partial {v.name}}} = {latex(g)}",
                }
                for v, g in zip(variables, gradient)
            ],
        },
        {
            "id": "jacobian",
            "title": "Jacobian matrix",
            "body": "For a scalar function the Jacobian is the gradient "
                    "written as a 1×n row vector.",
            "matrix": [[str(g) for g in gradient]],
            "matrix_latex": _latex_matrix(J),
        },
        {
            "id": "critical",
            "title": "Solve ∇f = 0",
            "body": "Critical points are where every component of the "
                    "gradient vanishes simultaneously.",
            "items": [
                {
                    "text": "(" + ", ".join(f"{v.name} = {_fmt(sol[v])}" for v in variables) + ")",
                    "latex": r"\left(" + r",\ ".join(latex(sol[v]) for v in variables) + r"\right)",
                }
                for sol in solutions
            ] or [{"text": "No isolated critical points found.", "latex": None}],
        },
        {
            "id": "hessian",
            "title": "Hessian matrix",
            "body": "The Hessian collects all second-order partial derivatives. "
                    "Its curvature at each critical point decides the type.",
            "matrix": [
                [str(H[i, j]) for j in range(H.shape[1])] for i in range(H.shape[0])
            ],
            "matrix_latex": _latex_matrix(H),
        },
    ]

    points = []
    classify_items = []
    for sol in solutions:
        H_at = H.subs(sol)
        eig = hessian_eigendata(H_at)          # computed ONCE per point
        classification = classify_from_eigenvalues(eig["raw"])

        coords = ", ".join(_fmt(sol[v]) for v in variables)
        coords_tex = r",\ ".join(latex(sol[v]) for v in variables)
        lam_tex = r",\ ".join(eig["eigenvalues"])

        entry = {
            "point": {v.name: str(sol[v]) for v in variables},
            "point_display": {v.name: _fmt(sol[v]) for v in variables},
            "point_latex": r"\left(" + coords_tex + r"\right)",
            "hessian_at": [
                [_fmt(H_at[i, j]) for j in range(H_at.shape[1])]
                for i in range(H_at.shape[0])
            ],
            "hessian_at_latex": _latex_matrix(H_at),
            "determinant": _fmt(H_at.det()),
            "eigenvalues": eig["eigenvalues"],
            "eigenvectors": eig["eigenvectors"],
            "eigenvectors_latex": [
                rf"v_{{{k + 1}}} = \left(" + r",\ ".join(vec) + r"\right)"
                for k, vec in enumerate(eig["eigenvectors"])
            ],
            "classification": classification,
        }
        points.append(entry)

        classify_items.append({
            "text": f"({coords}) → {classification}: λ = ({', '.join(eig['eigenvalues'])})",
            "latex": rf"\left({coords_tex}\right):\ \text{{{classification}}},\ \lambda = {lam_tex}",
        })

    steps.append({
        "id": "classify",
        "title": "Classify with the second-derivative test",
        "body": "Eigenvalues of the Hessian decide the local shape: "
                "all positive → local minimum, all negative → local maximum, "
                "mixed signs → saddle point, any zero → undetermined.",
        "items": classify_items or [{"text": "No critical points to classify.", "latex": None}],
    })

    return {
        "ok": True,
        "expression": str(f),
        "expression_latex": latex(f),
        "variables": var_names,
        "gradient": [str(g) for g in gradient],
        "gradient_latex": [latex(g) for g in gradient],
        "hessian": str(H),
        "hessian_latex": _latex_matrix(H),
        "jacobian": [[str(g) for g in gradient]],
        "jacobian_latex": _latex_matrix(J),
        "steps": steps,
        "critical_points": points,
        "warning": warning,             # None or a message to display
    }


def _clean(value):
    """NaN/inf -> None, so the result is valid strict JSON."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _numeric_critical_points(analysis, f, variables):
    """
    turn find_critical_points' output into plottable numeric points with
    STANDARDIZED keys: first variable -> "x", second -> "y",
    function value -> "z":  [{"x": 0, "y": 0, "z": 0, "kind": ...}, ...]

    only called for 1 or 2 variables. points with symbolic/complex
    coordinates are skipped — they have no place on a real plot.
    """
    out = []
    if not analysis.get("ok"):
        return out
    names = [v.name for v in variables]

    for entry in analysis.get("critical_points", []):
        coords = entry.get("point", {})
        vals = {}
        ok = True
        for v in variables:
            if v.name not in coords:
                ok = False
                break
            try:
                # coords values are strings like "0", "-1", "1/2", "sqrt(2)/2"
                vals[v.name] = float(sympify(coords[v.name]).evalf())
            except Exception:
                ok = False        # symbolic/complex — not plottable
                break
        if not ok:
            continue

        try:
            z = float(f.subs({v: vals[v.name] for v in variables}))
            if not math.isfinite(z):
                z = None
        except Exception:
            z = None

        point = {"z": z, "kind": entry.get("classification", "undetermined")}
        for i, name in enumerate(names):
            point["x" if i == 0 else "y"] = vals[name]
        out.append(point)
    return out


def sample_function(expression_str, variables, x_min=-5.0, x_max=5.0,
                    y_min=-5.0, y_max=5.0, resolution=50):
    """
    variables: list of variable names, any length.

    PARADIGM: solve first, represent second.
      - the symbolic analysis runs for ANY number of variables and is
        always included in the payload.
      - plotting is best-effort: 1 variable -> curve, 2 -> surface,
        3+ -> no plot, just a note. a plotting failure NEVER loses
        the analysis.

    returns a JSON string:
        {ok, type: "curve"|"surface"|"none", ...geometry?, analysis,
         critical_points, plot_note?}

    errors are returned as {"ok": false, "error": "..."} — never raised.
    """
    try:
        variables_str = ",".join(variables)
        f, vars_ = parse_input(expression_str, variables_str)
        names = [v.name for v in vars_]

        # --- 1. SOLVE: the analysis is the product, for any dimension ---
        analysis = find_critical_points(expression_str, variables_str)

        result = {
            "ok": True,
            "expression": str(f),
            "variables": names,
            "analysis": analysis,
            "critical_points": [],
            "type": "none",
            "plot_note": None,
        }

        # --- 2. REPRESENT: best-effort, never fatal ---
        try:
            if len(vars_) == 1:
                v = vars_[0]
                func = lambdify(v, f, modules="numpy")
                xs = np.linspace(x_min, x_max, resolution)
                with np.errstate(all="ignore"):
                    try:
                        fs = np.asarray(func(xs), dtype=float)
                        if fs.shape != xs.shape:      # constant f
                            fs = np.full_like(xs, float(fs))
                    except Exception:
                        fs = np.full_like(xs, np.nan)
                result["type"] = "curve"
                result["points"] = [[float(x), _clean(fv)] for x, fv in zip(xs, fs)]
                result["critical_points"] = _numeric_critical_points(
                    analysis, f, vars_)

            elif len(vars_) == 2:
                v1, v2 = vars_
                func = lambdify((v1, v2), f, modules="numpy")
                xs = np.linspace(x_min, x_max, resolution)
                ys = np.linspace(y_min, y_max, resolution)
                X, Y = np.meshgrid(xs, ys)
                with np.errstate(all="ignore"):
                    Z = np.asarray(func(X, Y), dtype=float)
                    if Z.shape != X.shape:          # f didn't broadcast
                        Z = np.full_like(X, float(Z))
                result["type"] = "surface"
                result["nx"] = resolution
                result["ny"] = resolution
                result["x"] = X.flatten().tolist()
                result["y"] = Y.flatten().tolist()
                result["z"] = [_clean(zv) for zv in Z.flatten().tolist()]
                result["critical_points"] = _numeric_critical_points(
                    analysis, f, vars_)

            else:
                result["plot_note"] = (
                    f"Plotting supports 1 or 2 variables — this function has "
                    f"{len(vars_)}. The full symbolic analysis is shown."
                )

        except Exception as e:
            result["type"] = "none"
            result["plot_note"] = (
                f"Plotting failed ({type(e).__name__}: {e}) — "
                f"the full analysis is shown below."
            )

        return json.dumps(result, allow_nan=False)

    except Exception as e:
        return json.dumps({"ok": False, "error": f"{type(e).__name__}: {e}"})