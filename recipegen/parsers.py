from __future__ import annotations
import re, pathlib, pdfplumber
from typing import List, Dict, Any

ING_START = re.compile(r'^\s*(ingredients?)\s*$', re.I)
STEP_START = re.compile(r'^\s*(instructions?|method|directions)\s*$', re.I)
SERVINGS_RE = re.compile(r'servings?\s*[:\-]\s*([0-9]+)', re.I)

ING_LINE_PATTERNS = [
    re.compile(r'^\s*[-•]?\s*(.+?)\s+([0-9]+(?:\.[0-9]+)?)\s*(cups?|cup|c|tablespoons?|tbsp|teaspoons?|tsp|grams?|g|kg)\s*$', re.I),
    re.compile(r'^\s*[-•]?\s*([0-9]+(?:\.[0-9]+)?)\s*(cups?|cup|c|tablespoons?|tbsp|teaspoons?|tsp|grams?|g|kg)\s+(.+?)\s*$', re.I),
    re.compile(r'^\s*[-•]?\s*(.+?)\s*$', re.I),
]

def read_pdf_text(pdf_path: pathlib.Path) -> str:
    chunks = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            t = page.extract_text() or ""
            t = t.replace('\u2022', '-')
            chunks.append(t)
    return "\n".join(chunks)

def parse_recipe_pdf(pdf_path: pathlib.Path) -> Dict[str, Any]:
    text = read_pdf_text(pdf_path)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    servings = None
    ingredients: List[Dict[str, Any]] = []
    steps: List[str] = []

    mode = None
    for line in lines:
        m = SERVINGS_RE.search(line)
        if m:
            try: servings = int(m.group(1))
            except: pass

        if ING_START.match(line): mode = 'ing'; continue
        if STEP_START.match(line): mode = 'step'; continue

        if mode == 'ing':
            parsed = parse_ingredient_line(line)
            if parsed: ingredients.append(parsed)
        elif mode == 'step':
            if len(line) > 0: steps.append(line)

    if not ingredients:
        for line in lines:
            parsed = parse_ingredient_line(line)
            if parsed: ingredients.append(parsed)

    if not ingredients:
        raise ValueError(f"No ingredients detected in {pdf_path.name}. Ensure headings 'Ingredients'/'Instructions' exist.")

    return {'servings': servings or 1, 'ingredients': ingredients, 'instructions': steps or []}

def parse_ingredient_line(line: str):
    for pat in ING_LINE_PATTERNS:
        m = pat.match(line)
        if m:
            groups = [g for g in m.groups() if g is not None]
            if len(groups) == 3:
                if groups[0].replace('.', '', 1).isdigit():
                    amount = float(groups[0]); unit = groups[1]; name = groups[2]
                elif groups[1].replace('.', '', 1).isdigit():
                    name = groups[0]; amount = float(groups[1]); unit = groups[2]
                else:
                    name = groups[0]; amount = None; unit = None
            elif len(groups) == 1:
                name = groups[0]; amount = None; unit = None
            else:
                name = groups[0]; amount = float(groups[1]) if len(groups)>1 else None; unit = groups[2] if len(groups)>2 else None

            return {'name': name.strip(), 'amount': amount, 'unit': (unit or '').lower()}
    return None
