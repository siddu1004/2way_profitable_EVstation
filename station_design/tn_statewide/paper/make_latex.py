"""LaTeX (IEEEtran conference) version of the paper, from the same content as make_paper.py.
Writes paper/latex/main.tex + paper/latex/figs/*.png and paper/paper_latex_overleaf.zip (upload to Overleaf as is).
Run from station_design/tn_statewide:  python paper/make_latex.py"""
import pathlib
import re
import shutil
import sys
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make_paper as mp  # noqa: E402

PAPER = pathlib.Path(__file__).resolve().parent
OUT = PAPER / "latex"
FLOW = ("topology", "framework", "sizing_flow", "dispatch_flow", "dacl_flow")

EQ = {
    "d(p) = clip[1 − b (p − p_ref), 0, 1.3]":
        r"d(p) = \min\!\bigl\{\max\bigl[1 - b\,(p - p_{\mathrm{ref}}),\,0\bigr],\,1.3\bigr\}",
    "p*_j = argmax_p (p − c_j) · min[Q_j + E_j d(p), S_j]":
        r"p^{*}_{j} = \arg\max_{p}\,(p - c_j)\,\min\bigl[Q_j + E_j\,d(p),\,S_j\bigr]",
    "c_m ∝ (1/2)^(m−1),   Σ c_m² = 1":
        r"c_m \propto \left(\tfrac{1}{2}\right)^{m-1}, \qquad \sum_m c_m^2 = 1",
    "F = Σ_m (c_m x_m^(−m))²":
        r"F = \sum_{m} \bigl(c_m\, x_m^{-m}\bigr)^{2}",
    "J = F + max(0, P50_disc − 7) + max(0, P90_simple − 7)":
        r"J = F + \max\bigl(0,\,P50_{\mathrm{disc}} - 7\bigr) + \max\bigl(0,\,P90_{\mathrm{simple}} - 7\bigr)",
    "b_w = Σ c_m b̂_(w−m+1) / Σ c_m,   m = 1…4":
        r"b_w = \frac{\sum_{m=1}^{4} c_m\, \hat{b}_{w-m+1}}{\sum_{m=1}^{4} c_m}",
    "P_n = P_0 a^n / n!,   n ≤ s,   a = λ/μ":
        r"P_n = \begin{cases} P_0\,\dfrac{a^{n}}{n!}, & n \le s \\[6pt] "
        r"P_0\,\dfrac{a^{s}}{s!}\left(\dfrac{a}{s}\right)^{n-s}, & s < n \le K \end{cases} \qquad a = \frac{\lambda}{\mu}",
    "P_n = P_0 a^s (a/s)^(n−s) / s!,   s < n ≤ K": None,          # merged into the cases above
    "F_AA = exp[15000/383 − 15000/(θ_H + 273)]":
        r"F_{AA} = \exp\!\left[\frac{15000}{383} - \frac{15000}{\theta_H + 273}\right]",
    "LOL = Σ F_AA Δt,   %LOL = 100 · LOL / 180,000 h":
        r"\mathrm{LOL} = \sum_t F_{AA}\,\Delta t, \qquad \%\mathrm{LOL} = \frac{100\cdot\mathrm{LOL}}{180{,}000\ \mathrm{h}}",
}

GREEK_M = {"τ": r"\tau", "θ": r"\theta", "λ": r"\lambda", "μ": r"\mu", "σ": r"\sigma", "φ": r"\phi", "η": r"\eta"}
UNI = {"₹": r"\rupee{}", "≤": r"$\leq$", "≥": r"$\geq$", "±": r"$\pm$", "×": r"$\times$", "−": r"$-$",
       "Σ": r"$\Sigma$", "σ": r"$\sigma$", "φ": r"$\phi$", "λ": r"$\lambda$", "μ": r"$\mu$", "τ": r"$\tau$",
       "η": r"$\eta$", "Δ": r"$\Delta$", "θ": r"$\theta$", "∝": r"$\propto$", "→": r"$\rightarrow$",
       "←": r"$\leftarrow$", "≈": r"$\approx$", "°": r"\textdegree{}", "²": r"$^{2}$", "₁": r"$_{1}$",
       "₂": r"$_{2}$", "₃": r"$_{3}$", "₄": r"$_{4}$", "…": r"\ldots{}", "–": "--", "—": "---", "·": r"$\cdot$",
       "½": r"$\frac{1}{2}$"}
ESC = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{",
       "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}


def tex(t):
    keep = []

    def hold(s):
        keep.append(s)
        return f"\x00{len(keep) - 1}\x00"
    t = re.sub(r"\{fig:(\w+)\}", lambda m: hold(rf"Fig.~\ref{{fig:{m.group(1)}}}"), t)
    t = re.sub(r"\{tab:(\w+)\}", lambda m: hold(rf"Table~\ref{{tab:{m.group(1)}}}"), t)
    t = re.sub(r"\{ref:(\w+)\}", lambda m: hold(rf"\cite{{{m.group(1)}}}"), t)
    t = re.sub(r"(https?://\S+?)(?=[\s)]|$)", lambda m: hold(rf"\url{{{m.group(1)}}}"), t)
    t = t.replace("b̂", hold(r"$\hat{b}$"))

    def ident(m):
        base, sub = m.group(1), m.group(2)
        base = "".join(GREEK_M.get(ch, ch) for ch in base)
        sub_t = rf"\mathrm{{{sub}}}" if len(sub) > 1 and sub.isalpha() else sub
        return hold(f"${base}_{{{sub_t}}}$")
    t = re.sub(r"(?<![A-Za-z\\])([A-Za-zτθ][A-Za-z0-9]*\*?)_([A-Za-z0-9,]+?)(?=[\s.,;:)\]]|$)", ident, t)
    t = "".join(ESC.get(ch, ch) for ch in t)
    t = "".join(UNI.get(ch, ch) for ch in t)
    t = re.sub(r"'([^']+)'", r"`\1'", t)
    t = re.sub(r"\x00(\d+)\x00", lambda m: keep[int(m.group(1))], t)
    return t.replace("$$", "")


def table(k, cap, rows):
    n = len(rows[0])
    head = " & ".join(rf"\textbf{{{tex(str(c))}}}" for c in rows[0]) + r" \\"
    body = "\n".join(" & ".join(tex(str(c)) for c in r) + r" \\" for r in rows[1:])
    if k == "params":
        spec, wrap0, wrap1 = r"@{}p{0.24\columnwidth}p{0.70\columnwidth}@{}", "", ""
    else:
        spec = "l" + "c" * (n - 1)
        wrap0, wrap1 = "\\resizebox{\\columnwidth}{!}{%\n", "}"
    return (f"\\begin{{table}}[!t]\n\\centering\n\\caption{{{tex(cap)}}}\n\\label{{tab:{k}}}\n\\footnotesize\n"
            f"{wrap0}\\begin{{tabular}}{{{spec}}}\n\\toprule\n{head}\n\\midrule\n{body}\n\\bottomrule\n"
            f"\\end{{tabular}}{wrap1}\n\\end{{table}}\n")


def build():
    sub, fn, tn_, refs, roman = mp.resolve()        # also checks every figure/table is cited
    (OUT / "figs").mkdir(parents=True, exist_ok=True)
    L = [r"""\documentclass[conference]{IEEEtran}
\IEEEoverridecommandlockouts
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{cite}
\usepackage{url}
\usepackage{textcomp}
\IfFileExists{tfrupee.sty}{\usepackage{tfrupee}}{\providecommand{\rupee}{Rs.\,}}
\graphicspath{{figs/}}
\begin{document}
""",
         f"\\title{{{tex(mp.TITLE)}}}\n",
         r"""\author{\IEEEauthorblockN{V. S. Sai Siddardh, [Co-author names], and Dr. Anu [Surname]}
\IEEEauthorblockA{[Department], [Institution], [City], Tamil Nadu, India\\ {}[email addresses]}}
\maketitle
""",
         f"\\begin{{abstract}}\n{tex(mp.ABSTRACT)}\n\\end{{abstract}}\n\n",
         f"\\begin{{IEEEkeywords}}\n{tex(mp.KEYWORDS.rstrip('.'))}\n\\end{{IEEEkeywords}}\n\n"]
    eq_n = 0
    for b in mp.C:
        kind = b[0]
        if kind == "h1":
            L.append(f"\n\\section{{{tex(b[1])}}}\n")
        elif kind == "h2":
            L.append(f"\n\\subsection{{{tex(b[1])}}}\n")
        elif kind == "p":
            L.append(tex(b[1]) + "\n\n")
        elif kind == "list":
            L.append("\\begin{enumerate}\n" + "".join(f"\\item {tex(it)}\n" for it in b[1]) + "\\end{enumerate}\n")
        elif kind == "eq":
            e = EQ[b[1]]
            if e is not None:
                eq_n += 1
                L.append(f"\\begin{{equation}}\n{e}\n\\label{{eq:{eq_n}}}\n\\end{{equation}}\n")
        elif kind == "fig":
            k = b[1]
            shutil.copy(mp.FIG / f"{k}.png", OUT / "figs" / f"{k}.png")
            w = r"0.92\columnwidth" if k in FLOW else r"\columnwidth"
            L.append(f"\\begin{{figure}}[!t]\n\\centering\n\\includegraphics[width={w}]{{{k}.png}}\n"
                     f"\\caption{{{tex(b[2])}}}\n\\label{{fig:{k}}}\n\\end{{figure}}\n\n")
        elif kind == "tab":
            L.append(table(b[1], b[2], b[3]))
    L.append("\n\\begin{thebibliography}{99}\n")
    for k in refs:
        L.append(f"\\bibitem{{{k}}} {tex(mp.REFS[k])}\n")
    L.append("\\end{thebibliography}\n\n\\end{document}\n")
    src = "".join(L).replace("predicts demand with (1)", r"predicts demand with \eqref{eq:1}")
    (OUT / "main.tex").write_text(src)
    z = PAPER / "paper_latex_overleaf.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as f:
        f.write(OUT / "main.tex", "main.tex")
        for pth in sorted((OUT / "figs").glob("*.png")):
            f.write(pth, f"figs/{pth.name}")
    print("wrote", OUT / "main.tex", "and", z.name, f"({len(fn)} figures, {len(tn_)} tables, {len(refs)} refs)")


if __name__ == "__main__":
    build()
