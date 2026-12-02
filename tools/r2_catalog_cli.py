#!/usr/bin/env python3
"""Terminal-only credential setup and offline/admin catalogue inspection.

Model exports on a printer use CATALOG_ACTION and the existing global queue.
Never print keys or copy GitHub authentication into catalogue settings.
"""
import argparse
import getpass
import json
import os
from pathlib import Path
import stat
import sys
from r2_catalog import HTTP, Store, CatalogError, settings, atomic


def configure(check=False):
    try:
        from r2_bricks_gcode import geometry_api
        geometry_api()
        print('Bricks G-Code: Shapely/GEOS vorhanden.')
    except CatalogError:
        print('Bricks G-Code deaktiviert: python3-shapely fehlt. Debian/Pi: sudo apt install python3-shapely')
        print('Danach r2-postproc neu starten. Kein Paket wird automatisch installiert.')
    path=Path(os.environ.get('R2_CATALOG_CONFIG',Path.home()/'.config/r2-catalog/settings.json'))
    if path.is_symlink():
        raise CatalogError('Refusing symlink for secret settings')
    configured=bool(settings().get('rebrickable_key') or os.environ.get('REBRICKABLE_API_KEY'))
    if configured:
        print('Catalogue key configured locally (value hidden).')
        return
    print('Rebrickable key absent. RC public GitHub catalogues do not require a key.')
    print('Optional: register/login at https://rebrickable.com, open Account / Settings / API, create an API key.')
    print('The key stays in a private local JSON file; never paste it into chat or Git.')
    if os.geteuid()==0:
        print('Do not store a printer key for root. Run this setup as the r2-postproc service user (without sudo).')
        return
    if check or not sys.stdin.isatty() or not sys.stdout.isatty():
        print('To configure later: python3 tools/r2_catalog_cli.py setup')
        return
    key=getpass.getpass('Rebrickable key (empty = skip): ').strip()
    if not key:
        print('Skipped. No source refresh or download started.')
        return
    if not key.isalnum() or len(key)>200:
        raise CatalogError('Invalid key format')
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    data=settings();data['rebrickable_key']=key
    # atomic() creates temp file 0600 and replaces; no world-readable window.
    atomic(path,(json.dumps(data)+'\n').encode())
    os.chmod(path,0o600)
    print('Saved private local settings. No source refresh started.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    p=subs.add_parser('setup');p.add_argument('--check',action='store_true')
    p=subs.add_parser('browse');p.add_argument('--domain',choices=['bricks','rc'],default='bricks')
    p.add_argument('--kind',choices=['parts','sets','botanicals','colors'],default='parts')
    p.add_argument('--query',default='');p.add_argument('--page',type=int,default=0)
    p=subs.add_parser('refresh');p.add_argument('--domain',choices=['bricks','rc'],required=True)
    p.add_argument('--force',action='store_true')
    args=parser.parse_args()
    if args.command=='setup':return configure(args.check)
    store=Store()
    try:
        if args.command=='browse':
            print(json.dumps(store.page(args.domain,args.kind,args.page,args.query),indent=2))
        else:
            # Administrative data refresh only; not a model/print generator.
            if args.domain=='bricks':from lego_rebrickable_ldraw_catalog import refresh
            else:from rc_modellbau_catalog_builder import refresh
            refresh(store,HTTP(store.root),args.force)
            print('Catalogue data refreshed. No model created or print selected.')
    finally:store.close()


if __name__=='__main__':
    try:main()
    except (CatalogError,OSError,json.JSONDecodeError):
        print('Catalogue operation failed. Check local configuration/source access; existing data retained.',file=sys.stderr)
        sys.exit(1)
