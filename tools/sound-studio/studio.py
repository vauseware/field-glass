#!/usr/bin/env python3
"""The sound studio's hands (tools/sound-studio/server.mjs calls this; see README.md beside it).

    python3 -I tools/sound-studio/studio.py <command> < request.json > answer.json

Each command reads one JSON object on stdin and prints one on stdout. A failure exits 1 with the reason on stderr.

    search  { q, source }             candidates from freesound, commons or archive, by the fetch scripts' own searches
    pull    { cand }                  download a candidate into tools/sound-audition/refs9/ as an MP3, with its credit
    keep    { path, title, recipe }   file a sound the page rendered (a synth) in refs9/ as Dave's own
    add     { clip, era, cue, span, meta }   cut a new library take from a clip with export_pools.prepare()
    cue     { battle, edits }         change a cue's take or sound in the battle's make.py, and regenerate battle.json

It makes nothing up: searching and licences are fetch_refs8.py's, cutting and levelling are export_pools.py's, and a
battle's data still comes only from its make.py.
"""
import ast
import copy
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
AUDITION = os.path.join(REPO, 'tools', 'sound-audition')
SOUNDS = os.path.join(REPO, 'sounds')
REFS9 = os.path.join(AUDITION, 'refs9')
CLIP_OF = os.path.join(REPO, 'tools', 'sound-review', 'sources.json')
ERAS = ['common', 'flintlock', 'percussion', 'great-war', 'ww2']
LONG = {'air', 'transport'}
sys.path.insert(0, AUDITION)


def die(msg):
    sys.exit('studio: ' + msg)


def read(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def write(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write('\n')


# ---------- search and download: the fetch scripts' own methods ----------

def search(req):
    import fetch_refs8 as F
    q, source = req['q'].strip(), req['source']
    if not q:
        die('nothing to search for')
    if source == 'freesound':
        try:
            key = F.read_key()
        except OSError:
            die('no freesound key: put it in ~/.config/freesound/api_key')
        found = F.fs_search(q, key)
    elif source == 'commons':
        found = F.commons_search(q)
    elif source == 'archive':
        found = F.ia_search(q)
    else:
        die('unknown source ' + source)
    have = pulled()
    for c in found:
        c['text'] = c['text'][:600]
        c['clip'] = have.get((c['source'], c['id']))
    return {'results': found}


def refs9():
    path = os.path.join(REFS9, 'manifest.json')
    return read(path) if os.path.exists(path) else []


def pulled():
    return {(e.get('from'), e.get('id')): 'refs9/' + e['file'] for e in refs9()}


def probe(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                         capture_output=True, text=True)
    try:
        return round(float(out.stdout.strip()), 2)
    except ValueError:
        die('ffprobe could not read ' + path)


def file_clip(orig, stem, entry):
    """Convert `orig` to refs9/<n>-<stem>.mp3 and list it in refs9/manifest.json."""
    os.makedirs(REFS9, exist_ok=True)
    man = refs9()
    n = 1 + max([int(e['file'].split('-')[1]) for e in man] or [0])
    name = 'S-%d-%s.mp3' % (n, stem)
    dest = os.path.join(REFS9, name)
    p = subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', orig, '-vn', '-c:a', 'libmp3lame', '-q:a', '2', dest],
                       capture_output=True, text=True)
    if p.returncode:
        die('ffmpeg could not convert the download:\n' + p.stderr[-1500:])
    entry = dict(entry, file=name, duration_s=probe(dest))
    man.append(entry)
    write(os.path.join(REFS9, 'manifest.json'), man)
    return {'clip': 'refs9/' + name, 'entry': entry}


def pull(req):
    import fetch_refs8 as F
    c = req['cand']
    # The licence is read again from the source, never taken from the page's word.
    if c['source'] == 'freesound':
        c = F.fs_one(c['id'], F.read_key())
    elif c['source'] == 'commons':
        c = (F.commons_info([c['id']]) or [None])[0]
    else:
        ident, name = c['id'].split('/', 1)
        c = next((x for x in F.archive_item(ident, video=True) if x['id'] == c['id']), None)
    if not c:
        die('licence not accepted, or the recording is gone')
    have = pulled().get((c['source'], c['id']))
    if have:
        return {'clip': have, 'entry': next(e for e in refs9() if 'refs9/' + e['file'] == have)}
    orig_dir = os.path.join(REFS9, 'orig')
    os.makedirs(orig_dir, exist_ok=True)
    slug = (c['source'] + F.slug(c['source'], c['id'])) if c['source'] != 'freesound' else 'freesound' + c['id']
    ext = os.path.splitext(c['download'].split('?')[0])[1].lower() or '.bin'
    orig = os.path.join(orig_dir, slug + ext)
    F.fetch_original(c['id'], c, orig)
    return file_clip(orig, slug, {
        'row': 'S', 'from': c['source'], 'id': c['id'], 'page': c['page'], 'title': c['title'], 'author': c['author'],
        'licence': c['licence'], 'licence_url': c['licence_url'], 'note': req.get('note') or ''})


def keep(req):
    stem = re.sub(r'[^a-z0-9]+', '-', req.get('recipe', 'synth').lower()).strip('-')[:40] or 'synth'
    return file_clip(req['path'], 'synth-' + stem, {
        'row': 'S', 'from': 'synth', 'id': req.get('recipe', ''), 'page': '', 'title': req.get('title') or stem,
        'author': 'Field Glass', 'licence': 'own', 'licence_url': '', 'note': req.get('note') or 'rendered by the sound studio'})


# The licences the library may hold (the sound spec), by the names the fetch scripts write, with their deeds.
BRING = {
    'CC0 1.0': 'https://creativecommons.org/publicdomain/zero/1.0/', 'Public domain': 'https://creativecommons.org/publicdomain/mark/1.0/',
    'CC BY 4.0': 'https://creativecommons.org/licenses/by/4.0/', 'CC BY 3.0': 'https://creativecommons.org/licenses/by/3.0/',
    'CC BY-SA 4.0': 'https://creativecommons.org/licenses/by-sa/4.0/', 'CC BY-SA 3.0': 'https://creativecommons.org/licenses/by-sa/3.0/',
}


def bring(req):
    """A file Dave downloaded by hand: into refs9/ with where it came from, who made it and its licence, as he gives them."""
    page, title, author, licence = (req.get(k, '').strip() for k in ('page', 'title', 'author', 'licence'))
    if licence not in BRING:
        die('the library holds only CC0, public domain, CC BY and CC BY-SA sound, not "%s"' % licence)
    if not re.match(r'https?://[^\s/]+\.[^\s/]+', page):
        die('give the page the sound came from, so its licence can be checked again')
    if not title or (not author and licence not in ('CC0 1.0', 'Public domain')):
        die('give its title, and its author: a CC BY or CC BY-SA sound must be credited')
    host = re.sub(r'^www\.', '', page.split('/')[2].lower())
    stem = re.sub(r'[^a-z0-9]+', '-', (host.split('.')[0] + '-' + title).lower()).strip('-')[:48]
    return file_clip(req['path'], stem, {
        'row': 'S', 'from': host, 'id': page, 'page': page, 'title': title, 'author': author or 'unknown', 'licence': licence,
        'licence_url': BRING[licence], 'note': ' '.join(x for x in ('Brought in by hand; the licence is as Dave read it on the page.', req.get('note', '').strip()) if x)})


# ---------- a new take ----------

def add(req):
    import export_pools as X
    era, cue, clip = req['era'], req['cue'], req['clip']
    meta = req.get('meta') or {}
    if era not in ERAS:
        die('unknown era ' + era)
    if not re.fullmatch(r'[a-z][a-z0-9]*', cue):
        die('a cue is one lower-case word, such as volley, drum or rain')
    src = os.path.normpath(os.path.join(AUDITION, clip))
    if not src.startswith(AUDITION + os.sep) or not os.path.exists(src):
        die('no such clip: ' + clip)
    folder = os.path.dirname(os.path.relpath(src, AUDITION))
    entry = next((e for e in read(os.path.join(AUDITION, folder, 'manifest.json')) if e['file'] == os.path.basename(src)), None)
    if not entry:
        die('%s is not in its folder\'s manifest, so it has no credit' % clip)
    lic = 'own' if entry.get('licence') == 'own' else X.licence(entry['licence'])
    a, b = round(float(req['span'][0]), 3), round(float(req['span'][1]), 3)
    b = min(b, probe(src))  # a span past the clip's end stops at the end
    limit = 30.0 if cue in LONG else 10.0
    if not 0 <= a < b or b - a > limit + 0.005:
        die('%g to %g s is not a span of at most %g s' % (a, b, limit))
    path = os.path.join(SOUNDS, era, 'manifest.json')
    man = read(path)
    n = 1 + max([int(m.group(1)) for m in (re.fullmatch(re.escape(cue) + r'-(\d+)\.m4a', e.get('file') or '') for e in man) if m] or [0])
    name = '%s-%d.m4a' % (cue, n)
    prep, notes = X.prepare(src, os.path.join(SOUNDS, era, name), cue, (a, b))
    take = {'file': name, 'cue': cue}
    for k in ('kit', 'equipment'):
        if meta.get(k):
            take[k] = meta[k]
    if meta.get('standIn'):
        take['standIn'] = True
    take.update(seconds=prep['seconds'], source=entry.get('page') or entry.get('url') or '', title=entry.get('title') or entry.get('name') or '',
                author=entry.get('author') or entry.get('username') or '', licence=lic, trim=prep['trim'], gainDb=prep['gainDb'], battles=None)
    if meta.get('units'):
        take['units'] = meta['units']
    if meta.get('match'):
        take['match'] = meta['match']
    if cue == 'air':
        take['aircraft'] = meta.get('aircraft') or die('an aircraft take names its aircraft')
        take['kind'] = meta.get('kind') or 'pass'
        if take['kind'] == 'pass':
            take['peak'] = min(prep['seconds'], X.loudest_at(os.path.join(SOUNDS, era, name)))
    take['encoder'] = prep['encoder']
    if meta.get('note'):
        take['note'] = meta['note']
    if meta.get('parked'):
        take['parked'] = meta['parked']
    man.append(take)
    write(path, man)
    clips = read(CLIP_OF)
    clips['%s/%s' % (era, name)] = clip
    with open(CLIP_OF, 'w', encoding='utf-8') as f:
        json.dump(clips, f, indent=1, sort_keys=True)
        f.write('\n')
    return {'key': '%s/%s' % (era, name), 'take': take, 'notes': notes}


# ---------- a cue's take or sound, in make.py ----------

FIELDS = {'sound': 4, 'take': 5, 'shift': 99, 'hold': 99}  # where cue(at_, t, unit, state, sound, take) takes each one by position; the studio's own two go by name
EXTRA = ('shift', 'hold')  # arguments a battle's cue() helper learns the first time a cue needs one


def cue_calls(src):
    tree = ast.parse(src)
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'cue'
             and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str)]
    return sorted(calls, key=lambda n: (n.lineno, n.col_offset))


def offsets(src):
    starts, at = [], 0
    for line in src.split(b'\n'):
        starts.append(at)
        at += len(line) + 1
    return lambda line, col: starts[line - 1] + col


def rewrite(src, call, field, literal):
    """`src` (bytes) with `field` of one cue(...) call set to the Python literal."""
    off = offsets(src)
    kw = next((k for k in call.keywords if k.arg == field), None)
    node = kw.value if kw else call.args[FIELDS[field]] if len(call.args) > FIELDS[field] else None
    if kw and field in EXTRA and literal == 'None':  # a sound back on its words, or played once, loses the argument, so make.py reads as it did
        before = max((n for n in call.args + [k.value for k in call.keywords] if (n.end_lineno, n.end_col_offset) <= (kw.value.lineno, kw.value.col_offset)),
                     key=lambda n: (n.end_lineno, n.end_col_offset))
        return src[:off(before.end_lineno, before.end_col_offset)] + src[off(kw.value.end_lineno, kw.value.end_col_offset):]
    if node is not None:
        a, b = off(node.lineno, node.col_offset), off(node.end_lineno, node.end_col_offset)
        return src[:a] + literal.encode() + src[b:]
    end = off(call.end_lineno, call.end_col_offset) - 1  # the closing bracket
    return src[:end] + (', %s=%s' % (field, literal)).encode() + src[end:]


def forms(field, value):
    if value is None:
        return ['None']
    if field == 'sound':
        return [json.dumps(value, ensure_ascii=False)]
    if field in EXTRA:
        return [repr(value)]
    d, stem = value[:-4].split('/')
    return [json.dumps(x) for x in (stem, '%s/%s' % (d, stem), value)]


def make(battle):
    p = subprocess.run([sys.executable, os.path.join('battles', battle, 'make.py')], cwd=REPO, capture_output=True, text=True)
    return p.returncode == 0, p.stderr[-800:]


def cue(req):
    battle = req['battle']
    mk, bj = os.path.join(REPO, 'battles', battle, 'make.py'), os.path.join(REPO, 'battles', battle, 'battle.json')
    if not re.fullmatch(r'[a-z0-9-]+', battle) or not os.path.exists(mk):
        die('no such battle: ' + battle)
    done = []
    for e in req['edits']:
        src = src0 = open(mk, 'rb').read()
        was = open(bj, 'rb').read()
        old = json.loads(was)
        i, k, set_ = e['chapter'], e['k'], e['set']
        try:
            target = old['events'][i]['cues'][k]
        except (IndexError, KeyError):
            die('%s has no cue %d in chapter %d' % (battle, k + 1, i + 1))
        if target['at'] != e['at']:
            die('%s chapter %d cue %d is "%s", not "%s": reload the page' % (battle, i + 1, k + 1, target['at'], e['at']))
        for f, v in set_.items():
            if f not in FIELDS:
                die('a cue\'s %s is not the studio\'s to change' % f)
            if f == 'shift' and v is not None and not (isinstance(v, (int, float)) and v != 0 and abs(v) <= 5):
                die('a shift is seconds, at most 5 either way, and never 0')
            if f == 'hold' and v is not None and not (isinstance(v, (int, float)) and 0 < v <= 120):
                die('a hold is seconds, over 0 and at most 120')
            if f == 'take' and v is not None and not re.fullmatch(r'[a-z0-9-]+/[a-z0-9-]+\.m4a', v):
                die('a take is "<era or common>/<file>.m4a", not %r' % v)
        want = copy.deepcopy(old)
        for f, v in set_.items():
            if v is None:
                want['events'][i]['cues'][k].pop(f, None)
            else:
                want['events'][i]['cues'][k][f] = v
        if want == old:
            done.append(target['at'])
            continue
        for f in EXTRA:
            if f in set_:
                src = with_arg(src, f)  # the helper learns the argument the first time a battle needs it
        all_calls = cue_calls(src)
        idxs = [n for n, c in enumerate(all_calls) if c.args[0].value == e['at']]
        # Which call, and which spelling of the take its helper wants, is settled by trying: the one that changes
        # battle.json in exactly the way asked, and in no other way, is right.
        tries = [(src, n, combo) for n in idxs for combo in product(*[forms(f, v) for f, v in set_.items()])]
        wide = widen(src, battle) if set_.get('take') else None
        if wide:  # last, a helper that takes any "<dir>/<file>.m4a", for a take from another folder
            tries += [(wide, n, [forms(f, v)[-1] for f, v in set_.items()]) for n in idxs]
        why = 'make.py has no cue("%s", ...) call' % e['at']
        for base, n, combo in tries:
            new = base
            for f, lit in zip(set_, combo):
                new = rewrite(new, cue_calls(new)[n], f, lit)
            open(mk, 'wb').write(new)
            ok, err = make(battle)
            if ok and json.load(open(bj, encoding='utf-8')) == want:
                for f in EXTRA:  # the helper forgets an argument no cue gives any more, so make.py reads as it did
                    if f in set_ and set_[f] is None and not any(k.arg == f for c in cue_calls(new) for k in c.keywords):
                        a, b = (', %s=None' % f).encode(), (', %s=%s' % (f, f)).encode()
                        bare = new.replace(a, b'', 1).replace(b, b'', 1) if new.count(a) == 1 and new.count(b) == 1 else new
                        open(mk, 'wb').write(bare)
                        ok2, _ = make(battle)
                        if not (ok2 and json.load(open(bj, encoding='utf-8')) == want):
                            open(mk, 'wb').write(new)
                            make(battle)
                break
            why = err.strip().split('\n')[-1] if not ok else 'no spelling of the change gave the battle.json asked for'
            open(mk, 'wb').write(src0)
            open(bj, 'wb').write(was)
        else:
            die('%s "%s": %s. Change it in make.py by hand.' % (battle, e['at'], why))
        done.append(target['at'])
    return {'done': done}


WARS = {'American Revolutionary War': 'flintlock', 'War of 1812': 'flintlock', 'Civil War': 'percussion', 'World War I': 'great-war', 'World War II': 'ww2'}


def widen(src, battle):
    """make.py with its cue() helper taking a bare name, "<dir>/<name>" or "<dir>/<name>.m4a"; None when it has no such helper."""
    era = WARS[next(e['war'] for e in read(os.path.join(REPO, 'battles', 'index.json')) if e['id'] == battle)]
    for fn in ast.walk(ast.parse(src)):
        if isinstance(fn, ast.FunctionDef) and fn.name == 'cue':
            for n in ast.walk(fn):
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'dict':
                    kw = next((k for k in n.keywords if k.arg == 'take'), None)
                    if kw:
                        off = offsets(src)
                        a, b = off(kw.value.lineno, kw.value.col_offset), off(kw.value.end_lineno, kw.value.end_col_offset)
                        lit = 'None if not take else take if take.endswith(".m4a") else (take if "/" in take else "%s/" + take) + ".m4a"' % era
                        return src[:a] + lit.encode() + src[b:]
    return None


def with_arg(src, name):
    """make.py with a `shift` or `hold` argument on its cue() helper, passed into the cue; `src` itself when it has one."""
    arg = name.encode()
    for fn in ast.walk(ast.parse(src)):
        if isinstance(fn, ast.FunctionDef) and fn.name == 'cue':
            if any(a.arg == name for a in fn.args.args):
                return src
            d = next((n for n in ast.walk(fn) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'dict'), None)
            last = fn.args.args[-1]
            if d is None or last.arg not in ('take',) + EXTRA:
                die('this make.py has a cue() helper the studio does not know: add %s to it by hand' % name)
            off = offsets(src)
            end = off(d.end_lineno, d.end_col_offset) - 1
            src = src[:end] + b', ' + arg + b'=' + arg + src[end:]  # the later edit first, so the earlier offset holds
            dflt = fn.args.defaults[-1]
            at = off(dflt.end_lineno, dflt.end_col_offset)
            return src[:at] + b', ' + arg + b'=None' + src[at:]
    die('this make.py has no cue() helper')


def product(*lists):
    out = [[]]
    for l in lists:
        out = [o + [x] for o in out for x in l]
    return out


if __name__ == '__main__':
    cmds = {'search': search, 'pull': pull, 'keep': keep, 'bring': bring, 'add': add, 'cue': cue}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        sys.exit(__doc__)
    json.dump(cmds[sys.argv[1]](json.load(sys.stdin)), sys.stdout, ensure_ascii=False)
