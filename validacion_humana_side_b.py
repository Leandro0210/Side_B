#!/usr/bin/env python3
"""SIDE B: prepara formularios ciegos y analiza valoraciones de relevancia independientes.
Solo usa la biblioteca estándar de Python. No entrena modelos ni modifica datos originales.
"""
import argparse
import csv
import hashlib
import random
import json
import math
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSIGNMENTS = 'private/assignments_v022.json'
STATES = ('valid','ne','blank','missing_row')
REPRESENTATION = 'solo_etiquetas_artista'
POLICIES = {'A_pop25_sin_tope', 'C_pop05_sin_tope'}
RATING_FIELDS = ['participant_id', 'profile', 'item_id', 'artist_name', 'example_track',
                 'musicbrainz_url', 'familiar_yes_no', 'relevance_1_5', 'notes']
KEY_FIELDS = ['profile', 'item_id', 'artist_mbid', 'artist_name', 'example_track',
              'popularity_group', 'A_position', 'C_position']


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        sample = f.read(2048)
        f.seek(0)
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=',;\t').delimiter
        except csv.Error:
            delimiter = ';'
        reader = csv.DictReader(f, delimiter=delimiter)
        if not reader.fieldnames or len(reader.fieldnames)!=len(set(reader.fieldnames)):
            raise ValueError('Cabecera CSV ausente o duplicada')
        rows=list(reader)
        if any(None in r or None in r.values() for r in rows):
            raise ValueError('Fila CSV con número de campos incorrecto')
        return rows


def write_csv(path, fields, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, delimiter=';', extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def build_key(rankings):
    need = {'representation','profile','policy','position','artist_mbid','artist_name','example_track','group'}
    if not rankings or not need.issubset(rankings[0]):
        raise ValueError('Faltan columnas en robustness_recommendations.csv')
    items = {}
    for r in rankings:
        if r['representation'] != REPRESENTATION or r['policy'] not in POLICIES:
            continue
        k = (r['profile'], r['artist_mbid'])
        item_id = 'SB' + hashlib.sha256(('|'.join(k)).encode('utf-8')).hexdigest()[:10].upper()
        if k not in items:
            items[k] = {'profile':r['profile'], 'item_id':item_id, 'artist_mbid':r['artist_mbid'],
                        'artist_name':r['artist_name'], 'example_track':r['example_track'],
                        'popularity_group':r['group'], 'A_position':'', 'C_position':''}
        col = 'A_position' if r['policy'].startswith('A_') else 'C_position'
        if items[k][col]:
            raise ValueError('Artista repetido dentro de una misma lista de recomendaciones')
        items[k][col] = int(r['position'])
    if not items:
        raise ValueError('No hay recomendaciones A/C con representación solo_etiquetas_artista')
    key = sorted(items.values(), key=lambda r:(r['profile'],r['item_id']))
    profiles = {r['profile'] for r in key}
    for profile in profiles:
        for col in ('A_position','C_position'):
            positions = sorted(int(r[col]) for r in key if r['profile']==profile and r[col]!='')
            if positions != list(range(1, len(positions)+1)):
                raise ValueError(f'Posiciones inválidas para {profile} / {col}: {positions}')
    validate_key(key)
    return key


def dataset_urls(dataset):
    result = {}
    for r in dataset:
        a = r.get('artist_mbid','')
        t = r.get('track_name','').strip().casefold()
        url = r.get('musicbrainz_url','').strip()
        if a and t and url:
            result.setdefault((a,t),url)
    return result


def private_out(path):
    """Nunca crear ni leer los nuevos expedientes dentro del repositorio."""
    out=Path(path).expanduser().resolve()
    if out.is_relative_to(ROOT.resolve()):
        raise ValueError('Usa un directorio privado FUERA del repositorio; no reutilices evidencia retirada')
    if out.name=='estudio_v08' or 'estudio_v08' in out.parts:
        raise ValueError('No reutilizar evidencia retirada')
    for name in ('private','ratings','analysis'):
        if not (out/name).resolve().is_relative_to(out):
            raise ValueError('Directorio privado redirigido fuera de su raíz')
    return out


def pseudonym(raw):
    pid=str(raw).strip().upper()
    if not re.fullmatch(r'P[0-9]{2,8}',pid):
        raise ValueError('Usa un seudónimo P seguido de 2 a 8 dígitos; no nombres ni contactos')
    return pid


def validate_key(rows):
    key={}
    artist_keys=set()
    for row in rows:
        if not set(KEY_FIELDS)<=set(row):
            raise ValueError('Clave de evaluación incompleta')
        profile,item=row['profile'],row['item_id']
        aid=row['artist_mbid']
        if not profile or not item or not aid:
            raise ValueError('Identificador ausente en clave')
        if (profile,item) in key or (profile,aid) in artist_keys:
            raise ValueError('Candidato duplicado en clave')
        if row['A_position']=='' and row['C_position']=='':
            raise ValueError('Candidato fuera de A y C')
        key[profile,item]=row
        artist_keys.add((profile,aid))
    if not key:
        raise ValueError('Clave vacía')
    for profile in {k[0] for k in key}:
        for col in ('A_position','C_position'):
            positions=sorted(int(r[col]) for k,r in key.items() if k[0]==profile and r[col]!='')
            if not positions or positions!=list(range(1,len(positions)+1)):
                raise ValueError('Listas A/C vacías o posiciones no consecutivas')
    return key


def key_digest(rows):
    validate_key(rows)
    canonical=[{k:str(r[k]) for k in KEY_FIELDS}
               for r in sorted(rows,key=lambda r:(r['profile'],r['item_id']))]
    return hashlib.sha256(json.dumps(canonical,ensure_ascii=False,sort_keys=True,
                         separators=(',',':')).encode('utf-8')).hexdigest()


def write_assignments(out,key_rows,assignments):
    record={'schema_version':1,'representation':REPRESENTATION,'key_sha256':key_digest(key_rows),
            'assignments':assignments}
    path=Path(out)/ASSIGNMENTS
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as f:
        temp=Path(f.name)
        json.dump(record,f,ensure_ascii=False,indent=2)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def read_assignments(out,key_rows):
    path=Path(out)/ASSIGNMENTS
    if not path.is_file():
        raise ValueError('Faltan asignaciones previas v0.22; no inferir perfiles de respuestas entregadas')
    record=json.loads(path.read_text(encoding='utf-8'))
    if (record.get('schema_version')!=1 or record.get('representation')!=REPRESENTATION or
        record.get('key_sha256')!=key_digest(key_rows)):
        raise ValueError('Asignaciones no corresponden a la clave congelada')
    assignments=record['assignments']
    profiles={r['profile'] for r in key_rows}
    if not isinstance(assignments,dict) or not assignments:
        raise ValueError('No hay asignaciones previas')
    for pid,selected in assignments.items():
        if (pseudonym(pid)!=pid or not isinstance(selected,list) or not selected or
            any(not isinstance(p,str) for p in selected) or len(set(selected))!=len(selected) or
            not set(selected)<=profiles):
            raise ValueError('Asignación de perfiles inválida')
    return assignments


def prepare(args):
    out=private_out(args.out)
    key=build_key(read_csv(args.rankings))
    selected=args.profiles if args.profiles!=['all'] else sorted({r['profile'] for r in key})
    if not selected or len(set(selected))!=len(selected) or not set(selected)<={r['profile'] for r in key}:
        raise ValueError('Perfiles desconocidos o duplicados')
    pid=pseudonym(args.participant)
    keypath=out/'private'/'evaluation_key.csv'
    target=out/'ratings'/f'{pid}.csv'
    assignments_path=out/ASSIGNMENTS
    if keypath.exists() or assignments_path.exists() or any((out/'ratings').glob('*.csv')):
        if not keypath.is_file() or not assignments_path.is_file():
            raise ValueError('Directorio legado o incompleto: iniciar un estudio v0.22 separado')
        saved=read_csv(keypath)
        assignments=read_assignments(out,saved)
        if key_digest(saved)!=key_digest(key):
            raise ValueError('No cambiar clave de un estudio iniciado')
    else:
        assignments={}
    if pid in assignments or target.exists():
        raise FileExistsError('Seudónimo ya asignado; no sobrescribir ni reasignar hojas')
    urls=dataset_urls(read_csv(args.dataset)) if args.dataset else {}
    shuffled=[]
    for profile in selected:
        rows=[r for r in key if r['profile']==profile]
        rng=random.Random(f'{pid}|{profile}|SIDE_B_2026')
        rng.shuffle(rows)
        for r in rows:
            shuffled.append({'participant_id':pid,'profile':profile,'item_id':r['item_id'],
                             'artist_name':r['artist_name'],'example_track':r['example_track'],
                             'musicbrainz_url':urls.get((r['artist_mbid'],r['example_track'].strip().casefold()),''),
                             'familiar_yes_no':'','relevance_1_5':'','notes':''})
    if not keypath.exists():
        write_csv(keypath,KEY_FIELDS,key)
    assignments[pid]=list(selected)
    # Registrar asignación antes de entregar la hoja: una hoja ausente cuenta como no recibida.
    write_assignments(out,key,assignments)
    write_csv(target,RATING_FIELDS,shuffled)
    print(f'Plantilla privada preparada: {len(shuffled)} candidatos, {len(selected)} perfiles.')
    print('Entregar solo la hoja ciega, nunca la clave ni las asignaciones. Requiere autorización previa verificable.')


def parse_rating(raw):
    if not isinstance(raw,str):
        raise ValueError('Valoración inválida')
    value=raw.strip()
    if not value:
        return 'blank',None
    if value.upper()=='NE':
        return 'ne',None
    if value in ('1','2','3','4','5'):
        return 'valid',int(value)
    raise ValueError('Valoración inválida: usar entero 1–5, NE o vacío; no convertir a cero')


def mean_or_none(values):
    return math.fsum(values)/len(values) if values else None


def fraction(num,den):
    return num/den if den else None


def counts_for(items,observations):
    states=Counter()
    scores=[]
    for k in items:
        state,value=observations.get(k,('missing_row',None))
        states[state]+=1
        if state=='valid':
            scores.append(value)
    expected=len(items)
    return {'expected':expected,**{s:states[s] for s in STATES},
            'coverage':fraction(states['valid'],expected),'mean':mean_or_none(scores)}


def analyze_records(key_rows,assignments,received):
    """Cálculo puro; 'received' contiene hojas por seudónimo, nunca inferir asignación."""
    key=validate_key(key_rows)
    if set(received)-set(assignments):
        raise ValueError('Hoja sin asignación previa')
    for pid,profiles in assignments.items():
        if pseudonym(pid)!=pid or not profiles or len(set(profiles))!=len(profiles) or not set(profiles)<={k[0] for k in key}:
            raise ValueError('Asignación de perfiles inválida')
    coverage=[]
    paired=[]
    for pid,profiles in sorted(assignments.items()):
        observations={}
        rows=received.get(pid,[])
        for r in rows:
            if not set(RATING_FIELDS)<=set(r):
                raise ValueError('Hoja de valoración con campos incompletos')
            if (r.get('notes') or '').lstrip().startswith('['):
                raise ValueError('Notas con marcador de procedencia; revisar origen')
            if r.get('participant_id','').strip().upper()!=pid:
                raise ValueError('participant_id no coincide con asignación')
            k=(r.get('profile',''),r.get('item_id',''))
            if k not in key or k[0] not in profiles:
                raise ValueError('Candidato o perfil sin asignación')
            if k in observations:
                raise ValueError('item_id duplicado')
            observations[k]=parse_rating(r['relevance_1_5'])
        for profile in profiles:
            items=[k for k in key if k[0]==profile]
            union=counts_for(items,observations)
            record={'participant_id':pid,'profile':profile,'sheet_received':pid in received,
                    **{k:v for k,v in union.items() if k!='mean'}}
            policy_counts={}
            for prefix in ('A','C'):
                subset=[k for k in items if key[k][prefix+'_position']!='']
                stat=counts_for(subset,observations)
                policy_counts[prefix]=stat
                record.update({prefix+'_'+k:v for k,v in stat.items()})
            complete=union['valid']==union['expected']
            record['paired_complete']=complete
            record['paired_exclusion']='' if complete else '|'.join(s for s in ('ne','blank','missing_row') if union[s])
            coverage.append(record)
            if complete:
                a=policy_counts['A']['mean']
                c=policy_counts['C']['mean']
                paired.append({'participant_id':pid,'profile':profile,'candidates_rated':union['valid'],
                               'A_n':policy_counts['A']['valid'],'A_mean_relevance':a,
                               'C_n':policy_counts['C']['valid'],'C_mean_relevance':c,'C_minus_A':c-a})
    summaries=[]
    for profile in sorted({r['profile'] for r in coverage}):
        all_rows=[r for r in coverage if r['profile']==profile]
        pairs=[r for r in paired if r['profile']==profile]
        record={'profile':profile,'assigned_participants':len(all_rows),
                'received_sheets':sum(r['sheet_received'] for r in all_rows),
                'complete_participants':len(pairs),'excluded_participants':len(all_rows)-len(pairs),
                'paired_coverage':fraction(len(pairs),len(all_rows))}
        for prefix in ('','A_','C_'):
            for field in ('expected',*STATES):
                record[prefix+field]=sum(r[prefix+field] for r in all_rows)
            den=record[prefix+'expected']
            for state in STATES:
                record[prefix+state+'_share']=fraction(record[prefix+state],den)
        record.update(mean_A=mean_or_none([r['A_mean_relevance'] for r in pairs]),
                      mean_C=mean_or_none([r['C_mean_relevance'] for r in pairs]),
                      mean_paired_difference_C_minus_A=mean_or_none([r['C_minus_A'] for r in pairs]))
        summaries.append(record)
    return {'coverage':coverage,'paired':paired,'summary':summaries}


def rounded_rows(rows):
    return [{k:round(v,6) if type(v) is float else v for k,v in r.items()} for r in rows]


def analyze(args):
    out=private_out(args.out)
    keypath=out/'private'/'evaluation_key.csv'
    key=read_csv(keypath)
    assignments=read_assignments(out,key)
    received={}
    for file in sorted((out/'ratings').glob('*.csv')):
        pid=pseudonym(file.stem)
        if pid in received or pid not in assignments:
            raise ValueError('Hoja duplicada o sin asignación previa')
        received[pid]=read_csv(file)
    report=analyze_records(key,assignments,received)
    # Outputs privados; publicar únicamente tras nueva revisión de autorización y divulgación.
    paired_fields=['participant_id','profile','candidates_rated','A_n','A_mean_relevance','C_n',
                   'C_mean_relevance','C_minus_A']
    write_csv(out/'analysis'/'per_participant_profile.csv',paired_fields,rounded_rows(report['paired']))
    write_csv(out/'analysis'/'coverage_by_participant_profile.csv',list(report['coverage'][0]),
              rounded_rows(report['coverage']))
    write_csv(out/'analysis'/'summary_by_profile.csv',list(report['summary'][0]),
              rounded_rows(report['summary']))
    print(f"Diagnóstico privado: {len(report['coverage'])} asignaciones persona-perfil; "
          f"{len(report['paired'])} pares completos.")
    print('NE, omisiones en blanco y filas ausentes se contabilizan por separado. No se imputan ceros.')
    print('No divulgar estos archivos sin autorización verificable; ninguna autorización se infiere del cálculo.')
    return report


def synthetic_check():
    """Solo datos inventados en memoria para verificar aritmética, nunca evidencia humana."""
    ranks=[{'representation':REPRESENTATION,'profile':'rock','policy':policy,
            'position':str(i),'artist_mbid':artist,'artist_name':artist,'example_track':'Sintético',
            'group':'low_observed'}
           for policy,artists in (('A_pop25_sin_tope',['a','b']),('C_pop05_sin_tope',['b','c','d']))
           for i,artist in enumerate(artists,1)]
    key=build_key(ranks)
    def row(pid,artist,score):
        item=next(r for r in key if r['artist_mbid']==artist)
        return dict(dict.fromkeys(RATING_FIELDS,''),participant_id=pid,profile='rock',
                    item_id=item['item_id'],relevance_1_5=score)
    received={'P01':[row('P01',a,v) for a,v in zip('abcd','1534')],
              'P02':[row('P02','a','5'),row('P02','b','NE'),row('P02','c','')]}
    report=analyze_records(key,{'P01':['rock'],'P02':['rock'],'P03':['rock']},received)
    s=report['summary'][0]
    if ((s['expected'],s['valid'],s['ne'],s['blank'],s['missing_row'],s['complete_participants'])!=(12,5,1,1,5,1)
        or s['mean_A']!=3 or s['mean_C']!=4 or s['mean_paired_difference_C_minus_A']!=1):
        raise ValueError('Autocomprobación sintética incorrecta')
    print('SINTÉTICO: 3 asignaciones; 12 candidatos esperados; 5 válidos; 1 NE; 1 blanco; 5 filas ausentes.')
    print('1 par completo; diferencia C-A = 1. No se leyeron formularios reales ni se publicaron resultados humanos.')


def main():
    parser=argparse.ArgumentParser(description='SIDE B - Protocolo futuro de evaluación humana ciega A/C')
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('prepare',help='Preparar formulario ciego después de autorización verificable')
    p.add_argument('--rankings',required=True)
    p.add_argument('--dataset',help='CSV de enlaces MusicBrainz cuando existan')
    p.add_argument('--out',required=True,help='Directorio privado nuevo fuera del repositorio')
    p.add_argument('--participant',required=True)
    p.add_argument('--profiles',nargs='+',default=['pop','rock'])
    q=sub.add_parser('analyze',help='Analizar exclusivamente un estudio v0.22 privado autorizado')
    q.add_argument('--out',required=True,help='Directorio privado fuera del repositorio')
    sub.add_parser('check',help='Comprobación sintética aislada, sin archivos reales')
    args=parser.parse_args()
    if args.command=='prepare':
        prepare(args)
    elif args.command=='analyze':
        analyze(args)
    else:
        synthetic_check()


if __name__=='__main__':
    main()
