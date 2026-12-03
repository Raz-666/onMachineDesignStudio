"""Discover ALL snapshot Botanicals plus retained requested/legacy references.

Catalogue scope is not an approval. Missing inventory and not-yet-tested sets
remain distinct. No network, generated plant substitutes, or guessed set IDs.
"""
import csv
from pathlib import Path
from r2_catalog import CatalogError,identifier

MAX_SCOPE_BYTES=16*1024*1024
MAX_SCOPE_ROWS=100000
MAX_THEMES=4096
MAX_THEME_DEPTH=64


def discover(sets_csv,themes_csv,configured=None):
    from lego_rebrickable_ldraw_catalog import BOTANICALS_SETS
    from verify_bricks_sets import sha
    configured=BOTANICALS_SETS if configured is None else configured
    paths=[Path(sets_csv),Path(themes_csv)]
    if paths[0].resolve()==paths[1].resolve() or sum(p.stat().st_size for p in paths)>MAX_SCOPE_BYTES:
        raise CatalogError('Botanicals scope input byte/path limit')
    def read(path,required):
        with path.open(newline='',encoding='utf-8-sig') as stream:
            reader=csv.DictReader(stream)
            if not required.issubset(reader.fieldnames or []):raise CatalogError('Botanicals scope CSV columns missing')
            for n,row in enumerate(reader):
                if n>=MAX_SCOPE_ROWS:raise CatalogError('Botanicals scope row budget')
                if any(row.get(k) is None for k in required):raise CatalogError('Botanicals scope CSV row incomplete')
                yield row
    themes={}
    for row in read(paths[1],{'id','name','parent_id'}):
        key=identifier(row['id'])
        if key in themes:raise CatalogError('Duplicate theme ID')
        if len(themes)>=MAX_THEMES:raise CatalogError('Botanicals theme budget')
        themes[key]=row
    for key in themes:
        chain=set();current=key
        while current:
            if current in chain or current not in themes:raise CatalogError('Cyclic/missing catalogue theme parent')
            chain.add(current)
            if len(chain)>MAX_THEME_DEPTH:raise CatalogError('Botanicals theme depth budget')
            current=themes[current]['parent_id']
    roots={key for key,row in themes.items() if row['name'].strip().casefold()=='botanicals'}
    if not roots:raise CatalogError('Botanicals theme absent - refusing configured-only scope')
    selected=set(roots)
    for _ in range(len(themes)):
        more={key for key,row in themes.items() if row['parent_id']in selected}-selected
        if not more:break
        selected.update(more)
    records={};seen=set()
    for row in read(paths[0],{'set_num','name','theme_id','num_parts','year'}):
        key=identifier(row['set_num'])
        if key in seen:raise CatalogError('Duplicate catalogue set ID')
        seen.add(key)
        if row['theme_id']not in selected and key not in configured:continue
        try:count=int(row['num_parts']);year=int(row['year'])
        except ValueError:raise CatalogError('Invalid set year/part count') from None
        if count<0 or not 1900<=year<=2200:raise CatalogError('Invalid set year/part count')
        records[key]=dict(set_num=key,name=configured.get(key,row['name']),snapshot_name=row['name'],
            theme_id=row['theme_id'],year=year,catalogue_parts=count,
            inclusion='THEME_AND_CONFIGURED' if key in configured and row['theme_id']in selected else
                      'THEME' if row['theme_id']in selected else 'RETAINED_CONFIGURED',
            status='NOT_VERIFIED',physical_approval=False)
    for key,name in configured.items():
        identifier(key)
        if key not in records:records[key]=dict(set_num=key,name=name,inclusion='CONFIGURED_ABSENT_FROM_SNAPSHOT',
                                               status='MISSING_SNAPSHOT_ENTRY',physical_approval=False)
    return dict(schema='r2-botanicals-scope/1',live_catalogue_acceptance=False,scope_complete_for_supplied_snapshot=True,
        all_current_official_sets_claimed=False,theme_ids=sorted(selected),set_count=len(records),
        fully_verified_sets=0,physical_approved_sets=0,
        inputs=[dict(file=p.name,bytes=p.stat().st_size,sha256=sha(p))for p in paths],
        sets=[records[key]for key in sorted(records)])
