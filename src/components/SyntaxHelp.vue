<script setup>
const GROUPS = [
  {
    name: "Arithmetic",
    rows: [
      ["a + b, a - b", "addition, subtraction", "x**2 - 4"],
      ["a * b", "multiplication — implicit like 2x is NOT allowed", "2*x*sin(x)"],
      ["a / b", "division — stays exact: 1/3 is a rational, not 0.333…", "x / 2"],
      ["a ** b  or  a ^ b", "power — both work, ^ is NOT xor here", "x**3"],
      ["( )", "grouping", "(x + 1)**2"],
    ],
  },
  {
    name: "Powers & roots",
    rows: [
      ["sqrt(x)", "square root", "sqrt(x**2 + y**2)"],
      ["cbrt(x)", "cube root", "cbrt(x)"],
      ["x**(p/q)", "any rational power", "x**(1/3)"],
    ],
  },
  {
    name: "Exponential & logarithm",
    rows: [
      ["exp(x)  or  E**x", "e to the power x", "exp(-x**2)"],
      ["log(x)", "natural logarithm, base e", "log(x)"],
      ["log(x, b)", "logarithm in base b", "log(x, 10)"],
      ["ln(x)", "alias of log(x)", "ln(x*y)"],
    ],
  },
  {
    name: "Trigonometric",
    rows: [
      ["sin, cos, tan", "basic trigonometry", "sin(x)*cos(y)"],
      ["cot, sec, csc", "reciprocal trigonometry", "cot(x)"],
      ["asin, acos, atan", "inverse trigonometry", "asin(x)"],
      ["atan2(y, x)", "two-argument arctangent", "atan2(y, x)"],
    ],
  },
  {
    name: "Hyperbolic",
    rows: [
      ["sinh, cosh, tanh", "hyperbolic functions", "cosh(x)"],
      ["asinh, acosh, atanh", "inverse hyperbolic", "asinh(x)"],
    ],
  },
  {
    name: "Constants",
    rows: [
      ["pi", "π ≈ 3.14159…", "sin(2*pi*x)"],
      ["E", "Euler's number, e ≈ 2.71828…", "E**x"],
      ["oo", "infinity", "1 / oo"],
    ],
  },
  {
    name: "Other functions",
    rows: [
      ["abs(x)", "absolute value", "abs(x) + y**2"],
      ["sign(x)", "sign: −1, 0 or 1", "sign(x)"],
      ["floor(x), ceiling(x)", "round down / up", "floor(x)"],
      ["factorial(n)  or  n!", "factorial", "factorial(4)"],
      ["Min(a, b), Max(a, b)", "minimum / maximum of expressions", "Max(x, 0)"],
      ["Mod(a, b)", "modulo", "Mod(x, 3)"],
    ],
  },
];
</script>

<template>
  <section class="panel syntax" aria-label="Syntax reference">
    <details>
      <summary>
        <span class="summary-title">Syntax reference</span>
        <span class="dim summary-hint">everything you can type in the expression box</span>
      </summary>

      <p class="syntax-intro">
        Expressions use Python / SymPy syntax. Declare every variable in the
        variables box — one or two variables can be plotted. Implicit
        multiplication (<code>2x</code>) is not allowed: write
        <code>2*x</code>.
      </p>

      <div v-for="g in GROUPS" :key="g.name" class="syntax-group">
        <h3>{{ g.name }}</h3>
        <div class="table-scroll">
          <table>
            <thead>
              <tr><th>Write</th><th>Meaning</th><th>Example</th></tr>
            </thead>
            <tbody>
              <tr v-for="row in g.rows" :key="row[0]">
                <td class="mono">{{ row[0] }}</td>
                <td>{{ row[1] }}</td>
                <td class="mono">{{ row[2] }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </details>
  </section>
</template>

<style scoped>
.syntax details {
  width: 100%;
}

summary {
  display: flex;
  align-items: baseline;
  gap: 10px;
  cursor: pointer;
  user-select: none;
  list-style: none;
  font-size: 17px;
}

summary::-webkit-details-marker {
  display: none;
}

.summary-title {
  font-weight: 650;
  color: var(--text-h);
}

.summary-hint {
  font-size: 13px;
}

summary:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 4px;
  border-radius: 4px;
}

.syntax-intro {
  margin: 14px 0 4px;
  font-size: 13.5px;
  color: var(--text);
}

.syntax-group {
  margin-top: 14px;
}

.syntax-group h3 {
  margin: 0 0 6px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-h);
}

/* tables scroll horizontally on narrow screens instead of breaking layout */
.table-scroll {
  overflow-x: auto;
  max-width: 100%;
}

table {
  border-collapse: collapse;
  width: 100%;
  min-width: 420px;
  font-size: 13px;
}

th,
td {
  text-align: left;
  padding: 6px 10px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}

th {
  color: var(--text);
  font-weight: 600;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

td.mono {
  color: var(--text-h);
  white-space: nowrap;
}
</style>