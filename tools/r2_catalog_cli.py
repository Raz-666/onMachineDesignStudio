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


def test_key():
    """Explicit online check, bypassing all cached responses; never print a key."""
    if not (os.environ.get('REBRICKABLE_API_KEY') or settings().get('rebrickable_key')):
        print('Kein API-Schluessel konfiguriert.'); return False
    try:
        data=HTTP().json('https://rebrickable.com/api/v3/lego/colors/?page_size=1',force=True)
        if not isinstance(data,dict) or not isinstance(data.get('results'),list):
            raise CatalogError('Unexpected Rebrickable response')
    except (CatalogError, OSError, ValueError) as exc:
        message=str(exc)
        if 'HTTP 401' in message or 'HTTP 403' in message:
            print('Rebrickable hat den API-Zugriff abgelehnt (HTTP 401/403). '
                  'API-Schluessel und Konto/API-Freigabe bei Rebrickable pruefen.')
        elif 'network failed' in message:
            print('Rebrickable nicht erreichbar. Internet/DNS pruefen; Schluessel wurde nicht bewertet.')
        else:
            print('Rebrickable-Pruefung fehlgeschlagen; bestehender Schluessel bleibt erhalten.')
        return False
    print('Rebrickable API erreichbar: Schluessel fuer die abgefragten Katalogdaten akzeptiert.')
    return True


def _answer(prompt):
    try:return input(prompt).strip().lower()
    except EOFError:return ''


def configure(check=False):
    try:
        from r2_bricks_gcode import geometry_api
        geometry_api()
        print('Bricks G-Code: Shapely/GEOS vorhanden.')
    except CatalogError:
        print('Bricks G-Code deaktiviert: python3-shapely fehlt. Debian/Pi: sudo apt install python3-shapely')
    path=Path(os.environ.get('R2_CATALOG_CONFIG',Path.home()/'.config/r2-catalog/settings.json'))
    if path.is_symlink():raise CatalogError('Refusing symlink for secret settings')
    env_key=bool(os.environ.get('REBRICKABLE_API_KEY'))
    configured=bool(settings().get('rebrickable_key'))
    if env_key:
        print('Rebrickable-Schluessel kommt aus der Umgebung und hat Vorrang vor der Datei (Wert verborgen).')
    elif configured:
        print('Rebrickable-Schluessel lokal gespeichert (Wert verborgen).')
    else:
        print('Kein Rebrickable-Schluessel gespeichert. RC-GitHub-Kataloge benoetigen keinen.')
    print('Fuer oeffentliche Rebrickable-Katalogdaten genuegt ein API-Schluessel; '
          'kein Passwort im Drucker eingeben. Schluessel auf rebrickable.com im Konto erstellen.')
    if os.geteuid()==0:
        print('Keine Schluessel als root speichern. Setup als r2-postproc-Dienstbenutzer ausfuehren.')
        return
    if check or not sys.stdin.isatty() or not sys.stdout.isatty():
        print('Spaeter aendern/testen: python3 tools/r2_catalog_cli.py setup')
        return
    if configured or env_key:
        choice=_answer('API-Schluessel: [Enter] behalten, [a] aendern, [t] online testen: ')
        if choice in ('t','test'):
            test_key();return
        if choice not in ('a','aendern','ändern','change'):
            print('Schluessel unveraendert.');return
        if env_key:
            print('Hinweis: REBRICKABLE_API_KEY aus der Dienstumgebung hat weiter Vorrang. '
                  'Dort aendern oder entfernen, damit die Datei wirksam wird.')
    try:key=getpass.getpass('Neuer Rebrickable API-Schluessel (leer = behalten/abbrechen): ').strip()
    except EOFError:key=''
    if not key:
        print('Abgebrochen. Vorhandene Einstellungen bleiben erhalten.');return
    if not key.isascii() or not key.isalnum() or len(key)>200:
        raise CatalogError('Invalid key format')
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    data=settings();data['rebrickable_key']=key
    atomic(path,(json.dumps(data)+'\n').encode())
    os.chmod(path,0o600)
    print('Schluessel lokal gespeichert (0600). Kein Passwort und kein Katalog-Download gespeichert.')
    if env_key:
        print('Der Umgebungsschluessel bleibt aktiv; den Dienst nach Aenderung seiner Umgebung neu starten.')
    if _answer('Aktiven API-Schluessel jetzt online pruefen? [j/N]: ') in ('j','ja','y','yes'):
        test_key()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest='command',required=True)
    p=subs.add_parser('setup');p.add_argument('--check',action='store_true')
    p=subs.add_parser('browse');p.add_argument('--domain',choices=['bricks','rc'],default='bricks')
    p.add_argument('--kind',choices=['parts','sets','botanicals','timing','formula1','colors'],default='parts')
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
