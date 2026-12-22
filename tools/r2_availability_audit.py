#!/usr/bin/env python3
"""Read-only inventory of literal False/0 menu rows and trivial raise stubs.

This is a search aid, not proof that every dynamic gate or every code path is
reachable. It does not unlock a menu or execute printer commands. Classification
is deliberately limited to recognizable legacy groups; new rows are REVIEW.
"""
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent

# Native Klipper/standard-extra commands observed in static LCD gcode. This is
# an explicit audit allowlist, not a guarantee that a printer configured the
# associated extra (e.g. TESTZ needs an active calibration).
NATIVE_MENU_COMMANDS=frozenset(('ABORT','M117','RESPOND','SAVE_VARIABLE',
    'SET_GCODE_OFFSET','SET_GCODE_VARIABLE','TESTZ','UPDATE_DELAYED_GCODE'))


def classify(section):
    # Only previously identified exact rows are recognized; a new disabled
    # row under the same parent must remain REVIEW, not silently become legacy.
    browser={'__how','__none','__del','__up','__home','__pgd','__pgu'}
    prefix='__main __sdcard '
    if section.startswith(prefix):
        tail=section[len(prefix):]
        if tail in browser or re.fullmatch(r'__f(?:[0-9]|[12][0-9]|3[0-9])',tail):
            return 'LEGACY_BROWSER_ROWS'
    if section in {'__main __live __temp '+name for name in
                   ('__fclamp','__fmin','__fmax','__fbr','__fhold')}:
        return 'RETIRED_FAN_CONTROLS_REVIEW'
    if section.startswith('__main __gen __bricks '): return 'BRICKS_DISABLED_REVIEW'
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
        if re.search(r'^\s*enable:\s*\{\s*(?:[Ff]alse|0)\s*\}\s*(?:\#.*)?$',block,re.M):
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
    # Flag literal command names absent from checked-in macro/shell-command
    # definitions and the explicit native allowlist. This does not evaluate
    # Jinja branches, Klipper includes or Python-registered extra commands.
    definitions=set(NATIVE_MENU_COMMANDS)
    for path in sorted((root/'macros').glob('*.cfg')):
        definitions.update(name.upper() for name in re.findall(
            r'^\[gcode_(?:macro|shell_command)\s+([^\]]+)\]\s*$',
            path.read_text(encoding='utf-8'),re.M|re.I))
    unresolved=[]
    inherited_names={item['section'] for item in inherited}
    for match in re.finditer(r'^\[menu ([^\]]+)\]\s*$',text,re.M):
        section=match.group(1)
        if section in disabled or section in inherited_names:continue
        next_header=re.search(r'^\[',text[match.end():],re.M)
        end=match.end()+next_header.start() if next_header else len(text)
        active=False
        for offset,line in enumerate(text[match.end():end].splitlines(),1):
            if line.startswith('gcode:'):
                active=True;command=line[len('gcode:'):].strip()
            elif active and (not line or line[0].isspace()):
                command=line.strip()
            else:
                active=False;continue
            found=re.match(r'^([A-Z_][A-Z_0-9]+)(?:\s|$)',command)
            if found and found.group(1) not in definitions:
                unresolved.append(dict(section=section,command=found.group(1),
                                       line=text.count('\n',0,match.end())+offset))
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
                menu_unresolved_literal_commands=unresolved,
                unconditional_raise_functions=stubs,
                limitations=['Only literal enable False/0 and their descendants are inventoried, not dynamic expressions.',
                             'An unlisted menu may still be unavailable: parent installation and dynamic conditions are not evaluated.',
                             'Literal-command checks do not verify config includes, external extras, runtime prerequisites or dynamically rendered commands.',
                             'AST stubs include legitimate error helpers and do not show reachability.',
                             'A hidden legacy path can be replaced, obsolete, or still require review.'])


if __name__ == '__main__': print(json.dumps(inventory(),ensure_ascii=False,indent=2))
