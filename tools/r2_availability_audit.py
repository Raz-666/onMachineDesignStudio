#!/usr/bin/env python3
"""Read-only inventory of literal disabled menu rows and trivial raise stubs.

This is a search aid, not proof that every dynamic gate or every code path is
reachable. It does not unlock a menu or execute printer commands. Classification
is deliberately limited to recognizable legacy groups; new rows are REVIEW.
"""
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent


def classify(section):
    if section.startswith('__main __sdcard '): return 'LEGACY_BROWSER_ROWS'
    if section.startswith('__main __live __temp __f'): return 'RETIRED_FAN_CONTROLS_REVIEW'
    if section.startswith('__main __gen __bricks '): return 'LEGACY_NATIVE_BRICKS_REVIEW'
    if section in ('__main __octoprint','__main __temp','__main __setup'): return 'REPLACED_STOCK_MENU'
    if section == '__main __gen __rc __colors': return 'RC_COLOR_VIEW_REVIEW'
    return 'REVIEW'


def inventory(root=ROOT):
    root=Path(root)
    text=(root/'menus/lcd_menues.cfg').read_text(encoding='utf-8')
    rows=[]
    sections=[]
    for match in re.finditer(r'^\[menu ([^\]]+)\]\s*$',text,re.M):
        next_header=re.search(r'^\[',text[match.end():],re.M)
        end=match.end()+next_header.start() if next_header else len(text)
        block=text[match.end():end]
        section=match.group(1)
        row=dict(section=section,line=text.count('\n',0,match.start())+1)
        sections.append(row)
        if re.search(r'^\s*enable:\s*\{\s*[Ff]alse\s*\}\s*$',block,re.M):
            rows.append(dict(row,classification=classify(section)))
    # A row without its own literal False may still be unreachable in the
    # LCD hierarchy because an ancestor is disabled. Do not mistake the child
    # for an independently usable route or claim other dynamic gates resolved.
    disabled={row['section'] for row in rows}
    inherited=[]
    for row in sections:
        tokens=row['section'].split()
        ancestors=[' '.join(tokens[:i]) for i in range(1,len(tokens))]
        blockers=[name for name in ancestors if name in disabled]
        if blockers and row['section'] not in disabled:
            inherited.append(dict(row,disabled_ancestors=blockers,
                                  classification=classify(blockers[-1])))
    stubs=[]
    for path in sorted((root/'tools').glob('*.py')):
        if path.name.startswith('test'):continue
        try: tree=ast.parse(path.read_text(encoding='utf-8'))
        except (UnicodeError,SyntaxError):continue
        for node in ast.walk(tree):
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            body=node.body
            if body and isinstance(body[0],ast.Expr) and isinstance(body[0].value,ast.Constant) and isinstance(body[0].value.value,str):body=body[1:]
            if len(body)==1 and isinstance(body[0],ast.Raise):
                stubs.append(dict(file=str(path.relative_to(root)),line=node.lineno,
                                  function=node.name,statement=ast.unparse(body[0])))
    return dict(menu_literal_false=rows, menu_inherited_literal_false=inherited,
                unconditional_raise_functions=stubs,
                limitations=['Only literal enable False and its descendants are inventoried, not dynamic expressions.',
                             'An unlisted menu may still be unavailable: parent installation and dynamic conditions are not evaluated.',
                             'AST stubs include legitimate error helpers and do not show reachability.',
                             'A hidden legacy path can be replaced, obsolete, or still require review.'])


if __name__ == '__main__': print(json.dumps(inventory(),ensure_ascii=False,indent=2))
