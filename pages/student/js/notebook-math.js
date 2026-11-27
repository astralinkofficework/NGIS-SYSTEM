/**
 * NGIS Student Notebook — Semantic Mathematical Formula & Notation Renderer
 * Zero-dependency LaTeX-subset & scientific notation DOM renderer.
 * Supports fractions, roots, exponents, subscripts, integrals, sums, limits,
 * matrices, Greek letters, and scientific symbols with persistent data-tex.
 */
(function (window) {
  "use strict";

  var SYMBOLS = {
    "\\alpha": "α", "\\beta": "β", "\\gamma": "γ", "\\delta": "δ", "\\epsilon": "ε",
    "\\zeta": "ζ", "\\eta": "η", "\\theta": "θ", "\\iota": "ι", "\\kappa": "κ",
    "\\lambda": "λ", "\\mu": "μ", "\\nu": "ν", "\\xi": "ξ", "\\pi": "π",
    "\\rho": "ρ", "\\sigma": "σ", "\\tau": "τ", "\\upsilon": "υ", "\\phi": "φ",
    "\\chi": "χ", "\\psi": "ψ", "\\omega": "ω",
    "\\Gamma": "Γ", "\\Delta": "Δ", "\\Theta": "Θ", "\\Lambda": "Λ", "\\Xi": "Ξ",
    "\\Pi": "Π", "\\Sigma": "Σ", "\\Phi": "Φ", "\\Psi": "Ψ", "\\Omega": "Ω",
    "\\infty": "∞", "\\partial": "∂", "\\nabla": "∇", "\\pm": "±", "\\mp": "∓",
    "\\times": "×", "\\div": "÷", "\\cdot": "·", "\\leq": "≤", "\\le": "≤",
    "\\geq": "≥", "\\ge": "≥", "\\neq": "≠", "\\ne": "≠", "\\approx": "≈",
    "\\equiv": "≡", "\\propto": "∝", "\\to": "→", "\\rightarrow": "→",
    "\\leftarrow": "←", "\\Rightarrow": "⇒", "\\Leftrightarrow": "⇔",
    "\\in": "∈", "\\notin": "∉", "\\subset": "⊂", "\\cup": "∪", "\\cap": "∩",
    "\\forall": "∀", "\\exists": "∃", "\\degree": "°", "\\circ": "∘",
    "\\,": " ", "\\;": " ", "\\quad": "  "
  };

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function readBraced(src, idx) {
    while (idx < src.length && src[idx] === " ") idx++;
    if (idx >= src.length) return ["", idx];
    if (src[idx] !== "{") {
      // Read single command or single char
      if (src[idx] === "\\") {
        var m = src.slice(idx).match(/^\\[A-Za-z]+|^\\[,; ]/);
        if (m) return [m[0], idx + m[0].length];
      }
      return [src[idx], idx + 1];
    }
    var depth = 0;
    var start = idx + 1;
    var i = idx;
    while (i < src.length) {
      if (src[i] === "{") depth++;
      else if (src[i] === "}") {
        depth--;
        if (depth === 0) return [src.slice(start, i), i + 1];
      }
      i++;
    }
    return [src.slice(start), src.length];
  }

  function parseExpr(src) {
    var s = String(src || "").trim();
    if (!s) return "";

    // Matrix environments: \begin{pmatrix}...\end{pmatrix} or bmatrix
    s = s.replace(/\\begin\{(p|b)matrix\}([\s\S]*?)\\end\{\1matrix\}/g, function (_, kind, inner) {
      var rows = inner.split("\\\\").map(function (r) { return r.trim(); }).filter(Boolean);
      var htmlRows = rows.map(function (r) {
        var cols = r.split("&").map(function (c) {
          return "<td>" + parseExpr(c.trim()) + "</td>";
        }).join("");
        return "<tr>" + cols + "</tr>";
      }).join("");
      return '<table class="ngis-eq-matrix ngis-eq-' + kind + 'matrix"><tbody>' + htmlRows + "</tbody></table>";
    });

    var out = "";
    var i = 0;
    while (i < s.length) {
      if (s.slice(i).startsWith("<table class=\"ngis-eq-matrix")) {
        var endTbl = s.indexOf("</table>", i);
        if (endTbl !== -1) {
          out += s.slice(i, endTbl + 8);
          i = endTbl + 8;
          continue;
        }
      }

      if (s.startsWith("\\frac", i)) {
        var r1 = readBraced(s, i + 5);
        var r2 = readBraced(s, r1[1]);
        out += '<span class="ngis-eq-frac"><span class="ngis-eq-num">' + parseExpr(r1[0]) +
          '</span><span class="ngis-eq-den">' + parseExpr(r2[0]) + "</span></span>";
        i = r2[1];
        continue;
      }

      if (s.startsWith("\\sqrt", i)) {
        var idxStart = i + 5;
        var rootIdx = "";
        while (idxStart < s.length && s[idxStart] === " ") idxStart++;
        if (s[idxStart] === "[") {
          var closeBr = s.indexOf("]", idxStart);
          if (closeBr !== -1) {
            rootIdx = '<sup class="ngis-eq-root-idx">' + parseExpr(s.slice(idxStart + 1, closeBr)) + "</sup>";
            idxStart = closeBr + 1;
          }
        }
        var rad = readBraced(s, idxStart);
        out += '<span class="ngis-eq-sqrt">' + rootIdx +
          '<span class="ngis-eq-rad-sym">√</span><span class="ngis-eq-radicand">' + parseExpr(rad[0]) + "</span></span>";
        i = rad[1];
        continue;
      }

      if (s.startsWith("\\lim", i) || s.startsWith("\\int", i) || s.startsWith("\\sum", i) || s.startsWith("\\prod", i)) {
        var cmdMatch = s.slice(i).match(/^\\(lim|int|sum|prod)\b/);
        if (cmdMatch) {
          var cmd = cmdMatch[1];
          i += cmdMatch[0].length;
          var subHtml = "";
          var supHtml = "";
          for (var pass = 0; pass < 2; pass++) {
            while (i < s.length && s[i] === " ") i++;
            if (s[i] === "_") {
              var sb = readBraced(s, i + 1);
              subHtml = parseExpr(sb[0]);
              i = sb[1];
            } else if (s[i] === "^") {
              var sp = readBraced(s, i + 1);
              supHtml = parseExpr(sp[0]);
              i = sp[1];
            }
          }
          var symMap = { lim: "lim", int: "∫", sum: "∑", prod: "∏" };
          out += '<span class="ngis-eq-opwrap">';
          if (supHtml) out += '<span class="ngis-eq-op-sup">' + supHtml + "</span>";
          out += '<span class="ngis-eq-op-sym' + (cmd === "lim" ? " ngis-eq-op-text" : "") + '">' + symMap[cmd] + "</span>";
          if (subHtml) out += '<span class="ngis-eq-op-sub">' + subHtml + "</span>";
          out += "</span>";
          continue;
        }
      }

      if (s[i] === "^") {
        var sp2 = readBraced(s, i + 1);
        out += '<sup class="ngis-eq-sup">' + parseExpr(sp2[0]) + "</sup>";
        i = sp2[1];
        continue;
      }

      if (s[i] === "_") {
        var sb2 = readBraced(s, i + 1);
        out += '<sub class="ngis-eq-sub">' + parseExpr(sb2[0]) + "</sub>";
        i = sb2[1];
        continue;
      }

      if (s[i] === "\\") {
        var symMatch = s.slice(i).match(/^\\[A-Za-z]+|^\\[,;]/);
        if (symMatch) {
          var tok = symMatch[0];
          if (SYMBOLS[tok]) {
            out += esc(SYMBOLS[tok]);
          } else if (tok === "\\text") {
            var txtArg = readBraced(s, i + 5);
            out += '<span class="ngis-eq-text">' + esc(txtArg[0]) + "</span>";
            i = txtArg[1];
            continue;
          } else {
            out += esc(tok.slice(1));
          }
          i += tok.length;
          continue;
        }
      }

      if (s[i] === "{" || s[i] === "}") {
        i++;
        continue;
      }

      out += esc(s[i]);
      i++;
    }
    return out;
  }

  function renderEquationHtml(tex) {
    var cleanTex = String(tex || "").trim();
    var rendered = parseExpr(cleanTex) || esc(cleanTex);
    return '<span class="ngis-eq" contenteditable="false" data-tex="' + esc(cleanTex) + '" title="Click to edit equation">' + rendered + "</span>";
  }

  var PRESETS = [
    { group: "Fractions & Roots", items: [
      { label: "Fraction", tex: "\\frac{a}{b}" },
      { label: "Quadratic Formula", tex: "x = \\frac{-b \\pm \\sqrt{b^{2} - 4ac}}{2a}" },
      { label: "Square Root", tex: "\\sqrt{x^{2} + y^{2}}" },
      { label: "nth Root", tex: "\\sqrt[n]{x}" }
    ]},
    { group: "Calculus & Limits", items: [
      { label: "Definite Integral", tex: "\\int_{a}^{b} f(x)\\,dx" },
      { label: "Summation", tex: "\\sum_{i=1}^{n} i = \\frac{n(n+1)}{2}" },
      { label: "Limit", tex: "\\lim_{x \\to 0} \\frac{\\sin x}{x} = 1" },
      { label: "Derivative", tex: "\\frac{dy}{dx} = f'(x)" }
    ]},
    { group: "Matrices & Linear Algebra", items: [
      { label: "2×2 Matrix", tex: "\\begin{pmatrix} a & b \\\\ c & d \\end{pmatrix}" },
      { label: "3×3 Identity", tex: "\\begin{bmatrix} 1 & 0 & 0 \\\\ 0 & 1 & 0 \\\\ 0 & 0 & 1 \\end{bmatrix}" }
    ]},
    { group: "Physics & Chemistry", items: [
      { label: "Mass-Energy", tex: "E = mc^{2}" },
      { label: "Newton's 2nd Law", tex: "\\Sigma F = ma" },
      { label: "Ideal Gas Law", tex: "PV = nRT" },
      { label: "Glucose Formula", tex: "C_{6}H_{12}O_{6} + 6O_{2} \\rightarrow 6CO_{2} + 6H_{2}O" }
    ]},
    { group: "Greek & Operators", items: [
      { label: "α", tex: "\\alpha" }, { label: "β", tex: "\\beta" }, { label: "θ", tex: "\\theta" },
      { label: "λ", tex: "\\lambda" }, { label: "π", tex: "\\pi" }, { label: "Δ", tex: "\\Delta" },
      { label: "Σ", tex: "\\Sigma" }, { label: "±", tex: "\\pm" }, { label: "≤", tex: "\\leq" },
      { label: "≥", tex: "\\geq" }, { label: "≠", tex: "\\neq" }, { label: "≈", tex: "\\approx" },
      { label: "→", tex: "\\rightarrow" }, { label: "∞", tex: "\\infty" }
    ]}
  ];

  window.NGISMath = {
    renderExpr: parseExpr,
    renderEquationHtml: renderEquationHtml,
    PRESETS: PRESETS
  };
})(window);
