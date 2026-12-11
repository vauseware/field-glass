#!/usr/bin/env python3
"""Export Dave's audition picks into Field Glass's sound library.

Reads a pools file (a dated pools-*.txt, or the page's summary text pasted on stdin with "-"),
the refs*/manifest.json files, and the CUES, WWROWS, RENAMED and DROPPED tables in index.html.
Writes sounds/<era>/<cue>-<n>.m4a and sounds/<era>/manifest.json in the shape of
docs/specs/battle-sound.md, then prints a battle.json "sound.kit" block for each World War battle.

    python3 -I export_pools.py pools-2026-11-13.txt            # writes ../../sounds
    python3 -I export_pools.py pools-2026-11-13.txt --dry-run  # report only, writes nothing
    python3 -I export_pools.py - < summary.txt                 # the page's summary text
    python3 -I export_pools.py pools-2026-12-04.txt --merge    # add new picks to the shipped library

--merge keeps every take the library already has, with every field added to it by hand, and only
adds picks it does not hold yet (same kit and clip). New takes are numbered after the
highest take of their cue. It removes nothing; it lists shipped takes the pools file leaves out.

Each take is prepared as the spec says: silence trimmed off both ends, cut to the length limit,
mono, levelled to -18 LUFS, 50 ms fades, AAC 96 kbit/s at 48 kHz with macOS's AudioToolbox encoder
(aac_at), its true peak measured on the encoded file. Needs ffmpeg built with aac_at, and ffprobe.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REF_DIRS = ['refs', 'refs2', 'refs3', 'refs4', 'refs5', 'refs6', 'refs7', 'refs8']

TARGET_LUFS = -18.0
PEAK_CEILING = -1.0       # dBTP after gain; the gain is lowered rather than limiting the take
SILENCE_DB = -50          # trim threshold for the ends
FADE = 0.05
AAC = os.environ.get('FIELDGLASS_AAC', 'aac_at')  # macOS's encoder; another machine may name its own to try a cut
LONG_CUES = {'air', 'transport'}   # spec: these may run to 30 s, the rest to 10 s

# The first pass (refs/) has no era or kit. Dave accepted this mapping on 2026-11-14.
# Each value: list of (era, kit) for the recordings, list of eras for the synth.
BP = ['flintlock', 'percussion']
WW = ['great-war', 'ww2']
REFS_ERAS = {
    'wind':      {'files': [('common', None)], 'synth': ['common']},
    'rumble':    {'files': [('great-war', None), ('ww2', None)], 'synth': BP},
    'whistle':   {'files': [('great-war', None)], 'synth': []},
    'cannon':    {'files': [(e, None) for e in BP], 'synth': BP},
    'shell':     {'files': [('great-war', None), ('ww2', None)], 'synth': BP},
    'volley':    {'files': [(e, None) for e in BP], 'synth': BP},
    'scatter':   {'files': [(e, None) for e in BP], 'synth': BP},
    'mg':        {'files': [('great-war', None)], 'synth': []},
    'transport': {'files': [('ww2', None)], 'synth': []},
    'stuka':     {'files': [('ww2', 'de')], 'synth': []},
    'hooves':    {'files': [('common', None)], 'synth': ['common']},
}
# refs/ clips that land in a World War era need equipment, a kit override, and the stand-in flag.
REFS_WW = {
    'rumble-1-184275.mp3': ('Tank guns on a range, distant', None, True),
    'rumble-2-581123.mp3': ('Distant thunder, for far guns', None, True),
    'whistle-2a-324539.mp3': ('Army whistle, old', None, False),
    'whistle-2b-324539.mp3': ('Army whistle, old', None, False),
    'whistle-3-451464.mp3': ('Police whistle, for the trench whistle', None, True),
    'mg-1-160773.mp3': ('Russian Maxim M1910, for the Vickers and MG 08 family', None, True),
    'shell-1-82682.mp3': ('Quarry blast at 800 m, for a shell burst', None, True),
    'shell-3-108640.mp3': ('Distant explosion, source not named', None, True),
    'transport-1-143557.mp3': ('Grumman F7F Tigercat, for the C-47', None, True),
    'transport-3-110737.mp3': ('Lockheed Super Constellation, for a four-engine tug', None, True),
    'stuka-1-143558.mp3': ('Messerschmitt Bf 109E, for the Ju 87', 'de', True),
    'stuka-2-143562.mp3': ('Focke-Wulf Fw 190, for the Ju 87', 'de', True),
    'stuka-3-96210.mp3': ('US aircraft diving, Iwo Jima film', 'us', True),
}
# The unit types a WWROWS row's takes suit (sound.js gunPool and the naval pool read `units`).
ROW_UNITS = {'DE4': ['artillery'], 'DE6': ['armor'], 'US7': ['ship'],
             'US4': ['armor'], 'US5': ['artillery'], 'UK3': ['artillery'], 'UK4': ['armor'],
             'W4': ['artillery'], 'W5': ['artillery'], 'W10': ['artillery'], 'W14': ['armor'], 'W15': ['armor'],
             'BP1': ['ship'], 'BP3': ['artillery']}
# Rows whose takes go to another cue and era than the page's row says: big explosions are one shared pool,
# sounds/common `blast` (sound.js blastPool), as the X1 takes were moved by hand.
ROW_TARGET = {'X1': ('blast', ['common']), 'X2': ('blast', ['common'])}
# The aircraft type an air row's takes play for. It must be the exact name the battles' air strikes use
# (sound.js airPool). A row that covers two types gives each take its own type in TAKE_AIRCRAFT, or, from refs8 on, in
# the clip's own manifest entry (`aircraft`).
ROW_AIRCRAFT = {'A2': 'Ju 87', 'A3': 'P-47', 'A5': 'Bf 109', 'A7': 'F4U Corsair', 'A8': 'Typhoon',
                'A10': 'Ju 88', 'A11': 'P-40'}
TAKE_AIRCRAFT = {
    'A6-1-freesound437778.mp3': 'F4F Wildcat', 'A6-2-freesound803093.mp3': 'F4F Wildcat',
    'A6-3-commonsgrumman-tbf-avenger-at-hahnweide-air-sho.mp3': 'F4F Wildcat',
    'A6-4-commonshahnweide-vintage-air-show-2011-grumman-.mp3': 'F6F Hellcat',
    'A6-5-freesound437777.mp3': 'F6F Hellcat', 'A6-6-freesound437788.mp3': 'F6F Hellcat',
    'A9-1-freesound437723.mp3': 'Breguet 14', 'A9-3-freesound437718.mp3': 'Breguet 14',
    'A9-5-freesound437720.mp3': 'Breguet 14', 'A9-2-freesound437717.mp3': 'DH-9',
    'A9-4-freesound437719.mp3': 'DH-9', 'A9-6-commonscurtiss-p-40c-tomahawk-and-curtiss-jn-4d.mp3': 'DH-9',
}
# Air takes that hold a steady drone rather than one aircraft going by (sound.js plays a pass at its peak).
DRONES = {'A5-5-freesound142898.mp3', 'A6-5-freesound437777.mp3', 'A6-6-freesound437788.mp3',
          'A9-1-freesound437723.mp3', 'A9-2-freesound437717.mp3'}
# Takes whose sound sits past the first 10 s of the clip: (start, end) in the clip, in place of the silence trim.
SPANS = {
    'US7-2-commonstorpedo-and-5-gun-exercise-aboard-uss-cu.mp3': (25.0, 29.68),  # the 5-inch shot; no torpedo launch
    'DE4-5-commons3-29-far-live-fire-b-roll.mp3': (20.5, 30.0),                  # the two near shots, not the faint first
}
# Side names in battle.json that map to one kit without a judgment call.
SIDE_KITS = {'american': 'us', 'us': 'us', 'british': 'uk', 'german': 'de', 'french': 'fr'}
WAR_ERA = {'World War I': 'great-war', 'World War II': 'ww2'}


def die(msg):
    sys.exit('export_pools: ' + msg)


def read_page():
    """Pull the pool tables out of index.html so this script never drifts from the page."""
    html = open(os.path.join(HERE, 'index.html'), encoding='utf-8').read()
    cues = dict(re.findall(r"\{ id: '([\w-]+)', cue: '([\w-]+)'", html))
    m = re.search(r'const WWROWS = \[(.*?)\]\.map', html, re.S)
    rows = re.findall(r"\['(\w+)', '(\w+)', '[^']*', '([^']*)'\]", m.group(1)) if m else []
    wwrows = {}
    for rid, cue, where in rows:
        eras_part, _, kits_part = where.partition(' · ')
        eras = (WW if eras_part == 'both wars' else ['flintlock', 'percussion', *WW] if eras_part == 'all eras'
                else ['flintlock', 'percussion'] if eras_part == 'black powder' else [eras_part])
        kits = [k.strip() for k in kits_part.split(',')] if kits_part else [None]
        wwrows[rid] = (cue, eras, kits)
    m = re.search(r'const DROPPED = new Set\((\[.*?\])\)', html)
    dropped = set(json.loads(m.group(1))) if m else set()
    m = re.search(r'const RENAMED = (\{.*?\});', html)
    renamed = json.loads(m.group(1)) if m else {}
    if not cues or not wwrows:
        die('could not read CUES or WWROWS from index.html')
    return cues, wwrows, dropped, renamed


def read_refs():
    clips = {}
    for d in REF_DIRS:
        path = os.path.join(HERE, d, 'manifest.json')
        if not os.path.exists(path):
            continue
        for e in json.load(open(path, encoding='utf-8')):
            clips[e['file']] = dict(e, dir=d)
    return clips


def read_pools(path):
    text = sys.stdin.read() if path == '-' else open(path, encoding='utf-8').read()
    pools = {}
    for line in text.splitlines():
        m = re.match(r'^(\w+)\s+(.+?)(\s+\(blind .*\))?\s*$', line)
        if not m or line.startswith('Notes'):
            continue
        members = [] if m.group(2) == 'undecided' else [x.strip() for x in m.group(2).split('+')]
        pools[m.group(1)] = members
    if not pools:
        die('no pool lines in ' + path)
    return pools


def licence(raw):
    s = raw.strip().replace('CC-BY', 'CC BY').replace('CC0-1.0', 'CC0 1.0')
    if s == 'Public domain':
        return 'PD'
    m = re.fullmatch(r'CC0 1\.0', s)
    if m:
        return 'CC0-1.0'
    m = re.fullmatch(r'CC BY(-SA)?[ -](\d\.\d)', s)
    if m:
        return 'CC-BY%s-%s' % (m.group(1) or '', m.group(2))
    die('licence %r is not on the allowed list' % raw)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        die('%s failed:\n%s' % (cmd[0], p.stderr[-2000:]))
    return p


def duration(path):
    out = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).stdout
    return float(out.strip())


def find_trim(src, cue):
    """Return (start, end) in the source: silence cut off both ends, then the length limit."""
    total = duration(src)
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', src, '-af',
               'silencedetect=noise=%ddB:d=0.25' % SILENCE_DB, '-f', 'null', '-']).stderr
    starts = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', err)]
    ends = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', err)]
    a, b = 0.0, total
    if starts and starts[0] <= 0.01 and ends:
        a = max(0.0, ends[0] - FADE)
    if len(starts) > len(ends) or (starts and ends and starts[-1] > ends[-1]):
        b = min(total, starts[-1] + FADE)
    limit = 30.0 if cue in LONG_CUES else 10.0
    cut = b - a > limit
    if cut:
        b = a + limit
    return round(a, 2), round(b, 2), cut


def measure(src, a, b):
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-ss', str(a), '-to', str(b), '-i', src,
               '-af', 'aformat=channel_layouts=mono,loudnorm=I=%g:TP=%g:print_format=json' % (TARGET_LUFS, PEAK_CEILING),
               '-f', 'null', '-']).stderr
    stats = json.loads(err[err.rindex('{'):err.rindex('}') + 1])
    return float(stats['input_i']), float(stats['input_tp'])


def encoded_peak(path):
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-']).stderr
    return float(re.findall(r'Peak:\s+(-?[\d.]+|-inf)', err)[-1])


def loudest_at(path, window=0.4, step=0.1):
    """The second of a take where its loudest 0.4 s is centred: where a pass goes overhead."""
    import array
    rate = 8000
    raw = subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(rate),
                          '-f', 's16le', '-'], capture_output=True).stdout
    x = array.array('h', raw)
    n, hop = int(window * rate), int(step * rate)
    best, at = -1.0, 0.0
    for i in range(0, max(1, len(x) - n), hop):
        e = sum(v * v for v in x[i:i + n:4])
        if e > best:
            best, at = e, (i + n / 2) / rate
    return round(at, 2)


def prepare(src, dst, cue, span=None, fade=None):
    """`fade` is (in, out) in seconds, for a take that should swell and die away; None gives the 50 ms fades."""
    a, b, cut = (span[0], span[1], False) if span else find_trim(src, cue)
    fin, fout = (min(float(f), (b - a) / 2) for f in (fade or (FADE, FADE)))
    lufs, tp = measure(src, a, b)
    gain = TARGET_LUFS - lufs
    capped = tp + gain > PEAK_CEILING
    if capped:
        gain = PEAK_CEILING - tp
    gain = round(gain, 1)
    seconds = round(b - a, 2)
    wav = dst + '.wav'
    for _ in range(6):
        # The downmix is the one measure() used, so the take lands where it was measured. The span goes to WAV
        # first, and aac_at encodes the WAV; its true peak is measured on the encoded file.
        af = 'aformat=channel_layouts=mono,volume=%.1fdB,afade=t=in:d=%g,afade=t=out:st=%g:d=%g' % (
            gain, fin, max(0, seconds - fout), fout)
        run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-ss', str(a), '-to', str(b), '-i', src,
             '-af', af, '-ar', '48000', '-c:a', 'pcm_s24le', wav])
        run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', '-i', wav,
             '-c:a', AAC, '-b:a', '96k', '-movflags', '+faststart', dst])
        os.remove(wav)
        over = encoded_peak(dst) - PEAK_CEILING
        if over <= 0:
            break
        gain = round(gain - over - 0.1, 1)
        capped = True
    else:
        die('%s: the encoded true peak stays over %g dBTP' % (dst, PEAK_CEILING))
    notes = []
    if cut:
        notes.append('cut to %g s' % seconds)
    if capped:
        notes.append('peak-capped: %.1f LUFS, not %g' % (lufs + gain, TARGET_LUFS))
    prep = {'seconds': seconds, 'trim': [a, b], 'gainDb': gain, 'encoder': AAC}
    if fade and (round(fin, 3), round(fout, 3)) != (FADE, FADE):
        prep['fade'] = [round(fin, 3), round(fout, 3)]  # longer or shorter than the 50 ms every take gets
    return prep, notes


def plan(pools, cues, wwrows, dropped, renamed, clips):
    """Turn pools into per-era lists of takes. Returns (takes, synths, skipped)."""
    takes, synths, skipped = [], [], []
    for pid, members in pools.items():
        if not members:
            skipped.append(pid)
            continue
        if pid in cues:
            cue, eras = cues[pid], REFS_ERAS.get(pid)
            if eras is None:
                die('pool %s has no era mapping in REFS_ERAS' % pid)
        elif pid in wwrows:
            cue = wwrows[pid][0]
        else:
            die('pool %s is neither a CUES id nor a WWROWS id in index.html' % pid)
        for m in members:
            if m == 'synth':
                for era in (REFS_ERAS[pid]['synth'] if pid in cues else []):
                    if era in WW and pid != 'wind':
                        die('synth %s may not go in %s' % (pid, era))
                    synths.append({'era': era, 'cue': cue, 'synth': pid})
                if pid in cues and not REFS_ERAS[pid]['synth']:
                    die('pool %s ticks synth but has no synth era' % pid)
                continue
            f = m + '.mp3'
            f = renamed.get(f, f)
            if f in dropped:
                skipped.append('%s: %s (dropped)' % (pid, f))
                continue
            clip = clips.get(f)
            if not clip:
                die('pool %s names %s, which no refs*/manifest.json lists' % (pid, f))
            src = os.path.join(HERE, clip['dir'], f)
            if not os.path.exists(src):
                die('%s is in %s/manifest.json but not on disk' % (f, clip['dir']))
            base = {
                'cue': cue,
                'source': clip.get('url') or clip.get('page'),
                'title': clip.get('name') or clip.get('title'),
                'author': clip.get('username') or clip.get('author'),
                'licence': licence(clip['licence']),
                'battles': None,
            }
            if base['author'] in (None, 'None'):
                base['author'] = 'USC sound library (archive.org)'
            if pid in cues:
                for era, kit in REFS_ERAS[pid]['files']:
                    t = dict(base, era=era, src=src, pool=pid, file0=f)
                    if era in WW:
                        equip, kit_over, stand = REFS_WW.get(f) or die('%s needs a REFS_WW entry for %s' % (f, era))
                        k = kit_over or kit
                        if k:
                            t['kit'] = k
                        t['equipment'] = equip
                        if stand:
                            t['standIn'] = True
                    takes.append(t)
            else:
                _, eras, kits = wwrows[pid]
                cue_to, eras = ROW_TARGET.get(pid, (cue, eras))
                if cue_to != cue:
                    base = dict(base, cue=cue_to)
                    kits = [None]
                for era in eras:
                    for kit in kits:
                        t = dict(base, era=era, src=src, pool=pid, file0=f, equipment=clip['equipment'])
                        if kit:
                            t['kit'] = kit
                        if not clip.get('exact'):
                            t['standIn'] = True
                        if pid in ROW_UNITS:
                            t['units'] = ROW_UNITS[pid]
                        if clip.get('match'):
                            t['match'] = clip['match']
                        if t['cue'] == 'air':
                            t['aircraft'] = clip.get('aircraft') or TAKE_AIRCRAFT.get(f) or ROW_AIRCRAFT.get(pid) or die(
                                '%s: name its aircraft in ROW_AIRCRAFT or TAKE_AIRCRAFT' % f)
                            t['kind'] = clip.get('kind') or ('drone' if f in DRONES else 'pass')
                        takes.append(t)
    return takes, synths, skipped


def kit_blocks():
    """battle.json sound.kit for each World War battle, from side names that need no judgment."""
    out = []
    for e in json.load(open(os.path.join(REPO, 'battles', 'index.json'), encoding='utf-8')):
        era = WAR_ERA.get(e.get('war'))
        if not era:
            continue
        b = json.load(open(os.path.join(REPO, 'battles', e['id'], 'battle.json'), encoding='utf-8'))
        kit = {s: SIDE_KITS[s] for s in b['sides'] if s in SIDE_KITS}
        unmapped = [s for s in b['sides'] if s not in SIDE_KITS]
        out.append((e['id'], era, kit, unmapped))
    return out


ORDER = ['id', 'file', 'cue', 'synth', 'kit', 'equipment', 'standIn', 'seconds', 'source', 'title',
         'author', 'licence', 'trim', 'gainDb', 'battles', 'units', 'match', 'aircraft', 'kind', 'peak', 'encoder']


def ordered(entry):
    return {k: entry[k] for k in ORDER if k in entry}


CLIP_OF = os.path.join(REPO, 'tools', 'sound-review', 'sources.json')  # shipped take -> the refs clip it was cut from


def take_key(e, clip=None):
    """A recording counts as shipped if any era holds the same clip for the same kit: a cue or era moved by hand
    (the X1 blasts went to common as `blast`) must not come back. A clip is known by its bytes, so the files of one
    archive.org item (one source page) stay apart, and a clip copied into a second row is the clip it copies.
    A synth counts per era and cue."""
    if 'synth' in e:
        return ('synth', e['cue'], e['synth'])
    return (e.get('kit'), clip_id(clip or e['src']))


_CLIP_IDS = {}


def clip_id(path):
    # A copy named for its origin (refs7/JP2-6-from-refs2-UK2-1-...) may be levelled again: follow the name.
    m = re.match(r'.*?-from-(refs\d*)-(.+)$', os.path.basename(path))
    if m and os.path.exists(os.path.join(HERE, *m.groups())):
        path = os.path.join(HERE, *m.groups())
    if path not in _CLIP_IDS:
        with open(path, 'rb') as fh:
            _CLIP_IDS[path] = hashlib.sha1(fh.read()).hexdigest()
    return _CLIP_IDS[path]


def merge(args, eras, takes, synths):
    """Add the picks the library lacks; keep every shipped entry exactly as it is."""
    clip_of = json.load(open(CLIP_OF, encoding='utf-8')) if os.path.exists(CLIP_OF) else {}

    def shipped_key(era, e):
        clip = clip_of.get('%s/%s' % (era, e.get('file')))
        if not clip:
            die('%s/%s has no clip in %s: run tools/sound-review/apply_trims.py --map' % (era, e.get('file'), CLIP_OF))
        return take_key(e, os.path.join(HERE, clip))

    library = set()
    for d in sorted(os.listdir(args.out)):
        path = os.path.join(args.out, d, 'manifest.json')
        if os.path.exists(path):
            library |= {shipped_key(d, e) for e in json.load(open(path, encoding='utf-8')) if 'synth' not in e}
    picked = {take_key(t) for t in takes + synths}
    for era in eras:
        path = os.path.join(args.out, era, 'manifest.json')
        shipped = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else []
        have = library | {take_key(e) for e in shipped if 'synth' in e}
        top = {}
        for e in shipped:
            m = re.fullmatch(r'([\w-]+?)-(\d+)\.m4a', e.get('file', ''))
            if m:
                top[m.group(1)] = max(top.get(m.group(1), 0), int(m.group(2)))
        mine = [t for t in takes if t['era'] == era] + [s for s in synths if s['era'] == era]
        added = []
        print('\n== %s (merge) ==' % era)
        for t in sorted(mine, key=lambda t: (t['cue'], t.get('kit') or '')):
            if take_key(t) in have:
                continue
            have.add(take_key(t))
            if 'synth' in t:
                added.append({'cue': t['cue'], 'synth': t['synth']})
                print('  %-14s      synth %s' % (t['cue'], t['synth']))
                continue
            top[t['cue']] = top.get(t['cue'], 0) + 1
            name = '%s-%d.m4a' % (t['cue'], top[t['cue']])
            entry = {k: v for k, v in t.items() if k not in ('era', 'src', 'pool', 'file0')}
            entry['file'] = name
            notes, size = [], ''
            if not args.dry_run:
                dst = os.path.join(args.out, era, name)
                if os.path.exists(dst):
                    die('%s exists but its manifest does not list it' % dst)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                prep, notes = prepare(t['src'], dst, t['cue'], SPANS.get(t['file0']))
                entry.update(prep)
                if entry.get('kind') == 'pass':
                    entry['peak'] = loudest_at(dst)
                size = '%5.2f s %+5.1f dB %3d KB' % (prep['seconds'], prep['gainDb'], os.path.getsize(dst) // 1024)
            added.append(ordered(entry))
            print('  %-14s %-4s %-50s %s%s' % (name, entry.get('kit', ''), t['file0'][:50], size,
                                                ('  [' + '; '.join(notes) + ']') if notes else ''))
        if not added:
            print('  nothing new')
        for e in shipped:
            if (take_key(e) if 'synth' in e else shipped_key(era, e)) not in picked:
                print('  kept, not in the picks: %s (%s)' % (e.get('file') or e['cue'] + ' synth ' + e['synth'],
                                                          e.get('equipment') or e.get('source')))
        if added and not args.dry_run:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(shipped + added, fh, indent=1, ensure_ascii=False)
                fh.write('\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('pools', help="a pools-*.txt file, or - to read the page's summary on stdin")
    ap.add_argument('--out', default=os.path.join(REPO, 'sounds'), help='library root (default: <repo>/sounds)')
    ap.add_argument('--dry-run', action='store_true', help='report the plan, write nothing')
    ap.add_argument('--merge', action='store_true', help='add new picks to the existing library; keep every shipped take')
    args = ap.parse_args()

    cues, wwrows, dropped, renamed = read_page()
    takes, synths, skipped = plan(read_pools(args.pools), cues, wwrows, dropped, renamed, read_refs())

    eras = sorted({t['era'] for t in takes} | {s['era'] for s in synths})
    if not args.dry_run and not args.merge:
        for era in eras:
            if os.path.exists(os.path.join(args.out, era, 'manifest.json')):
                die('%s/%s/manifest.json exists. This script builds a library from scratch; move the '
                    'old folder aside first.' % (args.out, era))

    if args.merge:
        merge(args, eras, takes, synths)
        eras = []

    for era in eras:
        mine = sorted((t for t in takes if t['era'] == era), key=lambda t: (t['cue'], t.get('kit') or ''))
        count, entries = {}, []
        print('\n== %s ==' % era)
        for t in mine:
            count[t['cue']] = count.get(t['cue'], 0) + 1
            name = '%s-%d.m4a' % (t['cue'], count[t['cue']])
            entry = {k: v for k, v in t.items() if k not in ('era', 'src', 'pool', 'file0')}
            entry['file'] = name
            notes = []
            if not args.dry_run:
                os.makedirs(os.path.join(args.out, era), exist_ok=True)
                dst = os.path.join(args.out, era, name)
                prep, notes = prepare(t['src'], dst, t['cue'])
                entry.update(prep)
                entry['_bytes'] = os.path.getsize(dst)
            entries.append(entry)
            print('  %-14s %-4s %-24s %s%s' % (
                name, entry.get('kit', ''), t['file0'],
                '' if args.dry_run else '%5.2f s %+5.1f dB %3d KB' % (entry['seconds'], entry['gainDb'], entry['_bytes'] // 1024),
                ('  [' + '; '.join(notes) + ']') if notes else ''))
        for s in synths:
            if s['era'] == era:
                entries.append({'cue': s['cue'], 'synth': s['synth']})
                print('  %-14s      synth %s' % (s['cue'], s['synth']))
        entries.sort(key=lambda e: (e['cue'], 'synth' in e, e.get('file', '')))
        if not args.dry_run:
            with open(os.path.join(args.out, era, 'manifest.json'), 'w', encoding='utf-8') as fh:
                json.dump([ordered(e) for e in entries], fh, indent=1, ensure_ascii=False)
                fh.write('\n')

    print('\n== skipped ==')
    for s in skipped:
        print('  ' + s + ('' if ':' in s else ': undecided'))

    print('\n== kit coverage (volley, mg, gun) ==')
    for era in WW:
        kits = sorted({t['kit'] for t in takes if t['era'] == era and t.get('kit')})
        for k in kits:
            have = {t['cue'] for t in takes if t['era'] == era and t.get('kit') == k}
            missing = [c for c in ('volley', 'mg', 'gun') if c not in have]
            print('  %-9s %-3s %s' % (era, k, 'complete' if not missing else 'missing ' + ', '.join(missing)))

    print('\n== battle.json "sound" for World War battles ==')
    for bid, era, kit, unmapped in kit_blocks():
        print('  %-13s %s' % (bid, json.dumps({'sound': {'kit': kit}})) +
              ('   needs Dave: ' + ', '.join(unmapped) if unmapped else ''))


if __name__ == '__main__':
    main()
