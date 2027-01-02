"""Watcher adapter: every catalogue action uses the existing global idle/RAM queue.

UI sends opaque view/snapshot tokens, never remote names/URLs/paths as G-code.
Parts lists are durable, domain-separated, color-aware and never auto-cleared.
"""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import time
from r2_catalog import Store, HTTP, CatalogError, atomic, safe_text, export_models
from r2_bricks_job import BricksJobError
import lego_rebrickable_ldraw_catalog as lego
import rc_modellbau_catalog_builder as rc


def put_token(root, group, payload):
    raw=json.dumps(payload,sort_keys=True).encode()
    token=hashlib.sha256(raw).hexdigest()
    path=Path(root)/group/(token+'.json')
    if not path.is_file() or path.read_bytes()!=raw:
        atomic(path,raw)
    return token


def get_token(root, group, token):
    if not re.fullmatch(r'[0-9a-f]{64}',str(token)):
        raise CatalogError('Catalogue view missing/stale - open it again')
    path=Path(root)/group/(token+'.json')
    if not path.is_file():
        raise CatalogError('Catalogue snapshot missing - open it again')
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=token:
        raise CatalogError('Catalogue snapshot hash mismatch')
    return json.loads(raw)


def push_ui(store,domain,kind,page,query,push):
    if kind=='basket':
        all_rows=store.basket(domain)
        page=min(max(0,int(page)),max(0,(len(all_rows)-1)//8))
        data=dict(page=page,total=len(all_rows),rows=[dict(id=r['id'],
                   title=('%dx %s BOM unbekannt' % (r['quantity'],r['data']['source_set'])
                          if r['data'].get('inventory_unavailable') else '%dx %s C%s' % (r['quantity'],r['id'],r['color'])),data=r)
                   for r in all_rows[page*8:page*8+8]])
    else:
        if domain=='bricks' and kind=='botanicals':
            lego.seed_botanicals(store)
        data=store.page(domain,kind,page,query)
    # Bind each slot to its exact immutable payload, not a later page index.
    view=dict(domain=domain,kind=kind,rows=data['rows'])
    token=put_token(store.root,'views',view)
    basket=store.snapshot(domain)
    btoken=put_token(store.root,'snapshots',dict(domain=domain,parts=basket))
    rows=[safe_text((r['title'] if kind=='basket' else (Path(r['title']).name+' '+r['id'][-4:] if domain=='rc' else r['id']+' '+r['title'])),40) for r in data['rows']]
    # Only ASCII allowlisted labels cross into Klipper expressions.
    rows += ['--']*(8-len(rows))
    cmds=["SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=domain VALUE='\"%s\"'" % domain,
          "SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=kind VALUE='\"%s\"'" % safe_text(kind),
          "SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=token VALUE='\"%s\"'" % token,
          "SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=rows VALUE='%s'" % json.dumps(rows),
          'SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=page VALUE=%d' % data['page'],
          'SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=total VALUE=%d' % data['total'],
          "SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=%s_snapshot VALUE='\"%s\"'" % (domain,btoken),
          'SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=%s_count VALUE=%d' % (domain,sum(r['quantity'] for r in basket)),
          'M117 Catalog %s: %d' % (domain,data['total'])]
    if domain == 'bricks' and kind != 'basket' and not data['total']:
        # An empty list must say why (no unexplained '0 von 0'): the catalogue
        # source has not been loaded yet. The fix is the Quelle-laden entry.
        cmds.append('M117 Liste leer: Quelle laden')
        cmds.append('RESPOND MSG="Bricks %s: keine Eintraege. Menue Katalog, Quelle laden ausfuehren, dann Liste erneut oeffnen."' % kind)
    if domain == 'rc' and kind == 'colors' and not data['total']:
        cmds.append('RESPOND MSG="RC source has no colour entries; no colours have been invented."')
    push('\n'.join(cmds))
    return data


def run_action(values,directory,push,tick=lambda:None,store=None,http=None,submit_plates=None):
    owned=store is None
    store=store or Store()
    http=http or HTTP(store.root,tick=tick)
    domain=str(values.get('catalog_domain','bricks'))
    action=str(values.get('catalog_action','page')).lower()
    kind=str(values.get('catalog_kind','parts'))
    successful=False;plate_status=None;failure_status=None
    try:
        if domain not in ('bricks','rc') or kind not in ('parts','sets','botanicals','timing','formula1','colors','basket'):
            raise CatalogError('Invalid catalogue domain/view')
        page=max(0,int(values.get('catalog_page',0)))
        query=str(values.get('catalog_query',''))[:100]
        result=[]
        if action=='refresh':
            force=bool(int(values.get('catalog_force',0)))
            if domain=='bricks':lego.refresh(store,http,force)
            else:rc.refresh(store,http,force)
        elif action in ('add','set','color','detail'):
            view=get_token(store.root,'views',values.get('catalog_token',''))
            if view['domain']!=domain:
                raise CatalogError('Catalogue selection belongs to another tool')
            slot=int(values.get('catalog_slot',-1))
            if not 0<=slot<len(view['rows']):
                raise CatalogError('Empty catalogue slot')
            selected=view['rows'][slot]
            count=int(values.get('catalog_count',1))
            if action in ('detail','color'):
                if action=='color':
                    if domain!='bricks' or view['kind']!='colors':
                        raise CatalogError('Not a source color')
                    color=int(selected['id'])
                    push('SAVE_VARIABLE VARIABLE=catalog_color VALUE=%d' % color)
                detail=selected['data']
                label=safe_text(selected['title'],40)
                push("SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=detail VALUE='\"%s\"'\nM117 %s" %
                     (label,label[:20]))
                successful=True
                return []
            if action=='set':
                if domain=='bricks' and view['kind'] in ('sets','botanicals','timing','formula1'):
                    outcome=lego.add_set(store,http,selected['id'],count)
                    if outcome.get('inventory_unknown'):
                        push('RESPOND MSG="Bricks: Set ausgewaehlt, Stueckliste unbekannt. Keine Teilezahlen geraten; Leerauftrag moeglich."')
                    elif outcome['cached_inventory']:
                        push('RESPOND MSG="Bricks: gespeicherte Setliste verwendet; sie kann veraltet sein."')
                else:
                    raise CatalogError('RC collections have no verified kit BOM - select actual parts')
            else:
                if view['kind']!='parts':
                    raise CatalogError('Choose a part view, not a set or color')
                if domain=='bricks':
                    color=int(values.get('catalog_color',0))
                    color_source=store.item('bricks','colors',str(color))
                    payload=dict(selected['data'],part_num=selected['id'],color_id=color,
                                 color_name=color_source.get('name'),color_rgb=color_source.get('rgb'),
                                 color_is_trans=bool(color_source.get('is_trans',False)))
                else:
                    color=0;payload=selected['data']
                    if not payload.get('printable_format'):
                        raise CatalogError('CAD/BOM entry is reference only, not an exportable surface mesh')
                store.add(domain,selected['id'],color,count,payload)
        elif action=='remove':store.remove_last(domain)
        elif action=='clear':store.clear(domain)
        elif action=='minifig':
            if domain!='bricks':raise CatalogError('Minifig nur fuer Bricks')
            from r2_practical import build, minifig_rows
            from r2_bricks_gcode import parse_request
            count=int(values.get('catalog_count',1))
            if not 1<=count<=24:raise CatalogError('Minifig Anzahl 1..24')
            rows=minifig_rows()
            for row in rows:row['quantity']*=count
            result=build(http,rows,directory,tick=tick,submit_plates=submit_plates,**parse_request(values.get('catalog_gcode_request')))
            plate_status='Minifig geplant' if submit_plates else 'Minifig %d Platten'%(len(result)-1)
            push('RESPOND MSG="Minifig Platten geplant - jede wird separat erzeugt. CC-BY-NC-SA."' if submit_plates else 'RESPOND MSG="Minifig Praxis-G-Code bereit: 9 Einzelteile je Figur. CC-BY-NC-SA. Stuetzen entfernen. Kein Druckstart."')
        elif action in ('export','plates','gcode','practical'):
            snap=get_token(store.root,'snapshots',values.get('catalog_snapshot',''))
            if snap['domain']!=domain:
                raise CatalogError('Parts-list snapshot belongs to another tool')
            if action in ('gcode','practical'):
                if domain!='bricks':raise CatalogError('Original-G-Code nur fuer Bricks')
                from r2_bricks_gcode import build,parse_request
                if action=='practical':
                    from r2_practical import build
                settings=parse_request(values.get('catalog_gcode_request'))
                if action=='practical' and submit_plates is not None:
                    result=build(http,snap['parts'],directory,tick=tick,submit_plates=submit_plates,**settings)
                    receipt=json.loads(Path(result[0]).read_text()) if result else {}
                    if receipt.get('empty_job'):
                        plate_status='Leerdatei bereit'
                        push('RESPOND MSG="Bricks: keine Teile verfuegbar; Leerdatei mit Start/Purge/Ende bereit. Kein Autostart."')
                    elif receipt.get('status') == 'NO_PARTS':
                        plate_status='Keine Teile'
                        push('RESPOND MSG="Bricks: keine Teile erzeugt; Fehlteile und Fehler im Bericht."')
                    else:
                        plate_status='Platten geplant'
                        push('RESPOND MSG="Bricks: Platten einzeln dauerhaft gespeichert; fertige Dateien erscheinen im SD-Menue."')
                else:
                    result=build(http,snap['parts'],directory,tick=tick,**settings)
                    manifest_path=next((Path(p) for p in result if Path(p).name == 'manifest.json'), None)
                    receipt=json.loads(manifest_path.read_text()) if manifest_path else {}
                    if receipt.get('empty_job'):
                        plate_status='Leerdatei bereit'
                        push('RESPOND MSG="Bricks: keine Teile verfuegbar; Leerdatei mit Start/Purge/Ende bereit. Kein Autostart."')
                    elif receipt.get('status') == 'NO_PARTS':
                        plate_status='Keine Teile'
                        push('RESPOND MSG="Bricks: keine Teile erzeugt; Fehlteile und Fehler im Bericht."')
                    elif not receipt.get('complete_parts_list', True):
                        # Teilauftrag: verfuegbare Teile sind als G-Code da; gesperrte/fehlende Positionen
                        # stehen in DRUCKPLAN.md und im Pruefbericht. Nie als vollstaendig melden.
                        missing_n=len(receipt.get('missing_parts',[]))+len(receipt.get('failed_parts',[]))
                        plate_status='Teil-G-Code %d Platten, %d fehlen'%(len(result)-1,missing_n)
                        push('RESPOND MSG="Bricks: TEIL-G-Code bereit - %d Position(en) nicht erzeugt (fehlend oder gesperrt). Liste: DRUCKPLAN.md. Pro Platte Farbe laden. Kein Autostart."'%missing_n)
                        push('M117 Bricks Teil: %d fehlen'%missing_n)
                    else:
                        plate_status='G-Code %d Platten'%(len(result)-1)
                        push('RESPOND MSG="Bricks: G-Code bereit. Pro Platte angegebene Farbe laden. Datei bewusst auswaehlen/starten. Kein automatischer Druck."')
            elif action=='plates':
                if domain!='bricks' or not values.get('catalog_plate_bed'):
                    raise CatalogError('Bricks plate export needs a frozen printer bed')
                from r2_catalog_plates import build_plates
                result=build_plates(http,snap['parts'],directory,values['catalog_plate_bed'],tick)
                report=json.loads(Path(result[-1]).read_text())
                count=len(report['plates']);warnings=report['topology_summary']['rows_needing_surface_review']
                plate_status='3MF %dP Warn%d'%(count,warnings)
                push('RESPOND MSG="Bricks: %d 3MF plate(s), %d surface-review row(s). Read README and manifest. No print selected."'%(count,warnings))
            else:
                result=export_models(store,http,domain,snap['parts'],directory,tick)
            if action not in ('gcode','practical'):push('RESPOND MSG="Catalogue models and BOM ready - orient, support and slice separately. No print selected."\nM117 Modelle + BOM bereit')
        elif action=='list':
            kind='basket'
            entries=store.basket(domain)
            lines=['RESPOND MSG="Parts list %s: %d unique rows"' % (domain,len(entries))]
            # Bounded page, no huge menu/G-code push on a Pi.
            for row in entries[page*8:page*8+8]:
                if row['data'].get('inventory_unavailable'):
                    lines.append('RESPOND MSG="%dx Set %s: Stueckliste unbekannt"' %
                                 (row['quantity'],safe_text(row['data']['source_set'])))
                else:
                    lines.append('RESPOND MSG="%dx %s color %s"' % (row['quantity'],safe_text(row['id']),safe_text(row['color'])))
            push('\n'.join(lines))
        elif action!='page':raise CatalogError('Unknown catalogue action')
        push_ui(store,domain,kind,page,query,push)
        successful=True
        return result
    except BricksJobError as error:
        failure_status='Gesperrt: %d'%error.blocked
        push('RESPOND MSG="Bricks: %d Teilepositionen gesperrt. Pruefbericht unter Bricks/Pruefberichte. Keine druckbare Position: kein G-Code erzeugt."\nM117 Bricks Pruefbericht'%error.blocked)
        raise
    except CatalogError:
        push('RESPOND MSG="Catalogue action failed - check key, source, selection and watcher log. Old catalogues and parts lists retained unless explicitly changed."\nM117 Catalog error')
        raise
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error):
        # Remote mesh/JSON parsing errors may embed quotes/newlines from the
        # asset. Never let the legacy queue worker interpolate them as G-code.
        push('RESPOND MSG="Invalid catalogue source data - old data retained"')
        raise CatalogError('Catalogue source data invalid - no model published') from None
    finally:
        try:
            label=((plate_status if action in ('plates','gcode','practical','minifig') else 'OBJ+BOM bereit') if action in ('export','plates','gcode','practical','minifig') else 'Katalog/Liste bereit') if successful else (failure_status or 'Abbruch oder Fehler')
            push("SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=status VALUE='\"%s\"'" % label)
            if not values.get('catalog_automatic'):
                push('SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=pending VALUE=False')
        finally:
            if owned:store.close()


def poll(state,values,directory,enqueue,push,tick=lambda:None,bed=None,non_artifact=None,submit_plates=None):
    """Observe nonce once; freeze UI request immediately, execute in normal FIFO.

    Initial value is consumed without replay. Repeated watcher passes cannot
    rerun an old request. Auto refresh is opt-in, durable and daily-or-longer.
    """
    nonce=values.get('catalog_nonce')
    if not state.get('started'):
        state.update(started=True,nonce=nonce,auto_checked=False)
    if nonce and nonce!=state.get('nonce'):
        state['nonce']=nonce
        frozen=dict(values)
        frozen['catalog_plate_bed']=list(bed) if bed else None
        def execute():
            result = run_action(frozen, directory, push, tick, submit_plates=submit_plates)
            # Browsing, changing the basket and refreshing the catalogue are
            # successful state operations, not generators with missing files.
            if not result and frozen.get('catalog_action') not in ('export','plates','gcode','practical','minifig'):
                return non_artifact if non_artifact is not None else result
            return result
        accepted = enqueue('Catalog','catalog:'+str(nonce), execute,
                ram_min=500 if frozen.get('catalog_action') in ('practical','minifig') else (180 if frozen.get('catalog_action')=='gcode' else 110))
        if accepted is False:
            push('SET_GCODE_VARIABLE MACRO=_CATALOG_UI VARIABLE=pending VALUE=False\nRESPOND MSG="Catalogue queue request was not accepted - please retry"')
    hours=int(values.get('catalog_auto_hours',0))
    boot=bool(int(values.get('catalog_auto_boot',0)))
    if not (hours or boot) or time.monotonic()-state.get('last_auto_check',0)<60:
        return
    state['last_auto_check']=time.monotonic()
    store=Store()
    try:
        for domain in ('bricks','rc'):
            key='auto_attempt_'+domain
            row=store.db.execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone()
            due=hours>=24 and (not row or time.time()-float(row[0])>=hours*3600)
            if not due and not (boot and not state.get('auto_checked')):continue
            with store.db:store.db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',(key,str(time.time())))
            vals=dict(catalog_automatic=True,catalog_action='refresh',catalog_domain=domain,catalog_kind='parts')
            def automatic(v=vals):
                result = run_action(v, directory, push, tick)
                return non_artifact if not result and non_artifact is not None else result
            enqueue('Catalog','catalog:auto:'+domain, automatic, ram_min=110)
        state['auto_checked']=True
    finally:store.close()
