#!/usr/bin/env python3
"""
norm_check.py — stile 5/25/5 (CLAUDE.md) sui file Python.

Per file al massimo 5 funzioni (quelle di modulo più i metodi delle classi;
le funzioni annidate fanno parte del corpo di chi le contiene), per funzione
al massimo 25 righe di codice (esclusi docstring, righe vuote e commenti) e
5 argomenti (self e cls esclusi). Un file col commento di eccezione
(vedi CLAUDE.md, "ignora-file") è un'eccezione dichiarata: elencato, non conta.

Uso: python3 scripts/norm_check.py [percorsi...]   (default: server electron scripts)
Esce con 1 se trova violazioni. Il lato JS/JSX è scripts/norm_check.mjs.
"""
import ast
import re
import sys
from pathlib import Path

MAX_FUNZIONI, MAX_RIGHE, MAX_ARGOMENTI = 5, 25, 5
ESCLUSE = {"node_modules", "__pycache__", ".venv", "dist"}
ECCEZIONE = re.compile(r"^\s*#.*norm-check: ignora-file", re.MULTILINE)


def _righe_di_codice(righe, nodo):
    """Righe del corpo non vuote e non commento, docstring escluso."""
    inizio = nodo.lineno
    primo = nodo.body[0]
    if isinstance(primo, ast.Expr) and isinstance(primo.value, ast.Constant) \
            and isinstance(primo.value.value, str):
        inizio = primo.end_lineno
    testo = (righe[n - 1].strip() for n in range(inizio + 1, nodo.end_lineno + 1))
    return sum(1 for t in testo if t and not t.startswith("#"))


def _argomenti(nodo):
    a = nodo.args
    nomi = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs]
    nomi += [x.arg for x in (a.vararg, a.kwarg) if x]
    return len(nomi) - (1 if nomi[:1] in (["self"], ["cls"]) else 0)


def controlla_file(percorso):
    """Violazioni di un file .py, oppure None se è un'eccezione dichiarata."""
    sorgente = percorso.read_text(encoding="utf-8")
    if ECCEZIONE.search(sorgente):
        return None
    righe, albero = sorgente.splitlines(), ast.parse(sorgente)
    funzioni = []
    for nodo in albero.body:
        corpo = nodo.body if isinstance(nodo, ast.ClassDef) else [nodo]
        funzioni += [f for f in corpo if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))]
    problemi = []
    if len(funzioni) > MAX_FUNZIONI:
        problemi.append(f"{percorso}: {len(funzioni)} funzioni (max {MAX_FUNZIONI})")
    for f in funzioni:
        if (n := _righe_di_codice(righe, f)) > MAX_RIGHE:
            problemi.append(f"{percorso}:{f.lineno}: {f.name} ha {n} righe (max {MAX_RIGHE})")
        if (n := _argomenti(f)) > MAX_ARGOMENTI:
            problemi.append(f"{percorso}:{f.lineno}: {f.name} ha {n} argomenti (max {MAX_ARGOMENTI})")
    return problemi


def raccogli(percorsi):
    """I file .py sotto i percorsi dati, escluse le cartelle generate."""
    for base in map(Path, percorsi):
        candidati = [base] if base.is_file() else sorted(base.rglob("*.py"))
        yield from (p for p in candidati if not ESCLUSE & set(p.parts))


def main():
    problemi, eccezioni, totale = [], [], 0
    for percorso in raccogli(sys.argv[1:] or ["server", "electron", "scripts"]):
        totale += 1
        trovati = controlla_file(percorso)
        if trovati is None:
            eccezioni.append(percorso)
        else:
            problemi += trovati
    for p in eccezioni:
        print(f"  (eccezione dichiarata) {p}")
    for p in problemi:
        print(f"  {p}")
    print(f"{len(problemi)} violazioni in {totale} file Python.")
    sys.exit(1 if problemi else 0)


if __name__ == "__main__":
    main()
