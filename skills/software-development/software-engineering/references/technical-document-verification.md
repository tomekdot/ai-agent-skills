# Static Verification of Technical Documents (LaTeX / structured source)

Copy-paste Python probes for verifying a `.tex` (or similar structured) document
when **no build engine is available** (`NO_LATEX_ENGINE`, no `pdflatex`) or as a
fast pre-commit gate. All are pure Python + regex — run via `execute_code` or
`python`, no LaTeX toolchain required.

A document is a codebase; treat it like one. These checks are **strong proxies**
but cannot replace a real compile (see Limits at the bottom).

---

## 1. Citation ↔ bibitem resolution (both directions)
```python
import re, collections
src = open('main-draft.tex', encoding='utf-8').read()

cites = re.findall(r'\\cite\{([^}]+)\}', src)
bibs  = re.findall(r'\\bibitem\{([^}]+)\}', src)

cc, bc = collections.Counter(cites), set(bibs)
print('missing bibitems (cited, no \\bibitem):', [k for k in cc if k not in bc] or 'NONE')
print('unused bibitems (\\bibitem, never cited):', [k for k in bc if k not in cc] or 'NONE')
for k, v in cc.most_common():
    print(f'  {k}: {v}')
```
Note: a `\cite{a,b,c}` key list is captured as a single group `"a,b,c"` — split
on comma if you need per-key granularity.

---

## 2. Bibentry CONTENT audit — presence is NOT sufficient
Extract the `thebibliography` block and **read every line**: verify
author / title / venue / year / arXiv-ID / DOI.

**Real catch from this class of task:** `wang2019` resolved to a `\bibitem`
(so probe #1 passed green), but the entry could have pointed at an unrelated
arXiv paper instead of the intended *Neural Graph Collaborative Filtering*
(SIGIR 2019, pp. 165–174). Only reading the bibentry text caught it. A wrong ID
that was correctly discarded during abstract-fetching can still linger in the
bibliography if the entry itself was never updated.

```python
start = src.index('\\begin{thebibliography}')
end   = src.index('\\end{thebibliography}') + len('\\end{thebibliography}')
print(src[start:end])
```

---

## 3. Label / ref bijection
```python
labels = re.findall(r'\\label\{([^}]+)\}', src)
refs   = re.findall(r'\\(?:ref|eqref|autoref|cref)\{([^}]+)\}', src)
dupes    = [l for l,c in collections.Counter(labels).items() if c > 1]
dangling = sorted(set(r for r in refs if r not in set(labels)))
print('duplicate labels :', dupes or 'NONE')
print('dangling refs    :', dangling or 'NONE')
```

---

## 4. TODO / FIXME / XXX — word-boundary ONLY
```python
lines = src.split('\n')
hits = [(i+1, ln) for i, ln in enumerate(lines)
        if re.search(r'\b(todo|fixme|xxx)\b', ln, re.I)]
print(hits if hits else 'NONE')
```
**Pitfall:** never use `'todo' in src.lower()` / `src.lower().count('todo')`.
Substring scans false-positive inside real words — e.g. Polish
*me**todo**logicznym* produces a phantom "TODO" hit. Always anchor with `\b`.

To diagnose a suspected false positive, print the surrounding context:
```python
for m in re.finditer(r'.{0,25}todo.{0,25}', src, re.I):
    print(repr(m.group(0)))
```

---

## 5. Stale hardcoded section numbers after renumbering
When inserting/removing chapters or sections, cross-references written as literal
numbers ("see section 2.3") go stale silently. Prefer `\ref{}`, but scan for the
literals:
```python
for i, ln in enumerate(lines, 1):
    if re.search(r'(sekcji|rozdziale|rozdzia\u0142|podrozdziale|section|chapter)\s+\d+\.\d', ln, re.I):
        print(f'L{i}: {ln.strip()[:120]}')
```

---

## 6. Structural balance (envs, document, braces)
```python
# per-environment begin/end balance (adjust the slice to a region of interest)
sec = '\n'.join(lines[151:182])
envs = re.findall(r'\\(begin|end)\{([a-zA-Z*]+)\}', sec)
print(dict(collections.Counter((k, v) for k, v in envs)))

# document singularity — expect exactly 1 each
print('\\begin{document}:', src.count(r'\begin{document}'))
print('\\end{document}  :', src.count(r'\end{document}'))

# brace delta — subtract escaped \{ \} so it reflects real grouping
delta = src.count('{') - src.count('}') - src.count(r'\{') + src.count(r'\}')
print('brace delta (expect 0):', delta)
```

---

## 7. One-shot probe pack (drop into a single cell)
```python
import re, collections
src = open('main-draft.tex', encoding='utf-8').read()
lines = src.split('\n')

print('=== CITE <-> BIB ===')
cc = collections.Counter(re.findall(r'\\cite\{([^}]+)\}', src))
bc = set(re.findall(r'\\bibitem\{([^}]+)\}', src))
print('missing:', [k for k in cc if k not in bc] or 'NONE')
print('unused :', [k for k in bc if k not in cc] or 'NONE')

print('\n=== LABEL/REF ===')
labels = re.findall(r'\\label\{([^}]+)\}', src)
refs   = re.findall(r'\\(?:ref|eqref|autoref|cref)\{([^}]+)\}', src)
print('dupes:', [l for l,c in collections.Counter(labels).items() if c>1] or 'NONE')
print('dang :', sorted(set(r for r in refs if r not in set(labels))) or 'NONE')

print('\n=== TODO (word-boundary) ===')
print([(i+1, ln[:60]) for i, ln in enumerate(lines)
       if re.search(r'\b(todo|fixme|xxx)\b', ln, re.I)] or 'NONE')

print('\n=== STRUCTURE ===')
print('end{document}:', src.count(r'\end{document}'))
print('brace delta  :', src.count('{') - src.count('}') - src.count(r'\{') + src.count(r'\}'))
```

---

## Limits — still compile before final delivery
These checks are strong proxies, **not** a substitute for `pdflatex`. They cannot catch:
- missing packages (`\usepackage{...}`)
- math-mode typos (`$x^2` with an unclosed `$`)
- undefined commands / font / encoding issues
- float placement, page breaks, TOC / index generation

The document used standard classes → should build unmodified on **Overleaf**,
**MiKTeX**, or **TeX Live**. Compile there for the final gate whenever possible.
