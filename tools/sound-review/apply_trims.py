#!/usr/bin/env python3
"""Apply the trims marked on the sound review page (tools/sound-review/index.html) to the sound library.

    python3 -I tools/sound-review/apply_trims.py --map                 # rewrite sources.json (each take's source clip)
    python3 -I tools/sound-review/apply_trims.py trims.json --dry-run  # what would change, writes nothing
    python3 -I tools/sound-review/apply_trims.py trims.json            # recut the marked takes

The page saves its marks in source seconds: a take's new span in the clip it was cut from. This script cuts each
marked take again from that clip with export_pools.prepare(), so it gets the same treatment as a new take: mono,
levelled to -18 LUFS, 50 ms fades, AAC with aac_at. It never re-encodes the shipped AAC. It rewrites the take's
`seconds`, `trim` and `gainDb`, and moves an aircraft pass take's `peak` with its start. A Park verdict parks the
take, with its note as the reason, and its marks are not cut. With --unpark, an OK or Trim verdict on a parked take
unparks it. Narration marks, and Edit and Replace verdicts and notes, are listed for a person to act on: narration
is made by tools/narrate.py. Needs ffmpeg built with aac_at (macOS), and ffprobe.

sources.json maps each take to the clip in tools/sound-audition/refs*/ it was cut from. Several clips can share a
source URL (a recording cut into a few clips), so --map picks the clip whose span sounds like the take: it compares
their loudness envelopes.
"""
import argparse
import array
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
AUDITION = os.path.join(REPO, 'tools', 'sound-audition')
SOUNDS = os.path.join(REPO, 'sounds')
SOURCES = os.path.join(HERE, 'sources.json')
ERAS = ['common', 'flintlock', 'percussion', 'great-war', 'ww2']
RATE, FRAME = 2000, 40  # the envelope: 2 kHz mono, 20 ms frames
PARK_REASON = 'parked on review'  # when the Park verdict has no note


def die(msg):
    sys.exit('apply_trims: ' + msg)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True)
    if p.returncode:
        die('%s failed:\n%s' % (cmd[0], p.stderr.decode(errors='replace')[-2000:]))
    return p.stdout


def envelope(path, a=None, b=None):
    """RMS per 20 ms frame of path (or of its span a..b), as a list of floats."""
    span = ['-ss', str(a), '-to', str(b)] if a is not None else []
    raw = run(['ffmpeg', '-hide_banner', '-v', 'error', *span, '-i', path, '-ac', '1', '-ar', str(RATE), '-f', 's16le', '-'])
    s = array.array('h'); s.frombytes(raw[:len(raw) // 2 * 2])
    return [math.sqrt(sum(x * x for x in s[i:i + FRAME]) / FRAME) for i in range(0, len(s) - FRAME + 1, FRAME)]


def likeness(x, y):
    """Pearson correlation of two envelopes over their common length (gain does not matter)."""
    n = min(len(x), len(y))
    if n < 5:
        return -1.0
    x, y = x[:n], y[:n]
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    sxx = sum((a - mx) ** 2 for a in x); syy = sum((b - my) ** 2 for b in y)
    return sxy / math.sqrt(sxx * syy) if sxx and syy else -1.0


def library():
    for era in ERAS:
        path = os.path.join(SOUNDS, era, 'manifest.json')
        if os.path.exists(path):
            yield era, path, json.load(open(path, encoding='utf-8'))


def clips():
    by_url = {}
    for d in sorted(os.listdir(AUDITION)):
        path = os.path.join(AUDITION, d, 'manifest.json')
        if not d.startswith('refs') or not os.path.exists(path):
            continue
        for e in json.load(open(path, encoding='utf-8')):
            f = os.path.join(d, e['file'])
            if os.path.exists(os.path.join(AUDITION, f)):
                by_url.setdefault(e.get('url') or e.get('page'), []).append(f)
    return by_url


def make_map():
    by_url, out = clips(), {}
    for era, _, takes in library():
        for t in takes:
            if not t.get('file'):
                continue
            key = '%s/%s' % (era, t['file'])
            cands = sorted(set(by_url.get(t.get('source'), [])))
            if not cands:
                print('  no clip  %s (%s)' % (key, t.get('source')))
                continue
            if len(cands) == 1:
                out[key] = cands[0]
                continue
            a, b = t['trim']
            take = envelope(os.path.join(SOUNDS, era, t['file']))
            scored = [(likeness(take, envelope(os.path.join(AUDITION, c), a, b)), c) for c in cands]
            scored.sort(key=lambda x: -round(x[0], 2))  # a tie keeps the first audition pass's copy
            out[key] = scored[0][1]
            print('  %-22s %s  (%s)' % (key, scored[0][1], ', '.join('%s %.2f' % (c, s) for s, c in scored)))
    with open(SOURCES, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, sort_keys=True)
        fh.write('\n')
    print('wrote %s: %d takes' % (os.path.relpath(SOURCES, REPO), len(out)))


def apply(args):
    marks = json.load(open(args.trims, encoding='utf-8'))
    takes = marks.get('takes', marks)
    sources = json.load(open(SOURCES, encoding='utf-8'))
    if not args.dry_run:
        sys.path.insert(0, AUDITION)
        from export_pools import prepare, FADE
    done = 0
    for era, path, manifest in library():
        changed = False
        for t in manifest:
            key = '%s/%s' % (era, t.get('file'))
            m = takes.get(key)
            if not m:
                continue
            if m.get('verdict') == 'park':  # a parked take plays nowhere, so its marks are not cut
                if not t.get('parked'):
                    t['parked'] = m.get('note') or PARK_REASON
                    print('  %-22s parked' % key)
                    changed = True
                continue
            if t.get('parked') and m.get('verdict') in ('ok', 'trim') and args.unpark:
                print('  %-22s unparked (was: %s)' % (key, t['parked']))
                del t['parked']
                changed = True
            if m.get('in') is None or m.get('out') is None:
                continue
            a, b = round(float(m['in']), 3), round(float(m['out']), 3)
            # A take's own fades (the sound studio sets them); 50 ms at each end when it has none.
            fades = tuple(round(float(x), 3) for x in m['fade']) if m.get('fade') else tuple(t.get('fade') or (FADE, FADE))
            if not all(0.005 <= f <= 5 for f in fades) or sum(fades) > b - a:
                die('%s: fades of %g and %g s do not fit a %g s take' % (key, fades[0], fades[1], b - a))
            if [a, b] == [round(x, 3) for x in t['trim']] and list(fades) == list(t.get('fade') or (FADE, FADE)):
                continue
            clip = sources.get(key) or die('%s has no clip in sources.json; run --map' % key)
            src = os.path.join(AUDITION, clip)
            limit = 30.0 if t['cue'] in ('air', 'transport') else 10.0
            if not 0 <= a < b or b - a > limit + 0.005:
                die('%s: %g..%g is not a span of at most %g s' % (key, a, b, limit))
            print('  %-22s %s  %.3f..%.3f -> %.3f..%.3f' % (key, clip, t['trim'][0], t['trim'][1], a, b))
            done += 1
            if args.dry_run:
                continue
            old = t['trim'][0]
            prep, notes = prepare(src, os.path.join(SOUNDS, era, t['file']), t['cue'], (a, b), fades)
            t.pop('fade', None)
            t.update(prep)
            if 'peak' in t:
                t['peak'] = round(max(0.0, t['peak'] + old - a), 2)
            if 'loop' in t:  # the loop stays on the same sound: it moves with the cut, and goes if the cut leaves it out
                L = {k: round(t['loop'][k] + (old - a if k != 'x' else 0), 3) for k in ('a', 'b', 'x')}
                if L['a'] >= 0 and L['b'] <= t['seconds'] + 0.01:
                    t['loop'] = L
                else:
                    del t['loop']
                    notes.append('loop dropped: the new cut leaves it out')
            for n in notes:
                print('      ' + n)
            changed = True
        if changed and not args.dry_run:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(manifest, fh, indent=1, ensure_ascii=False)
                fh.write('\n')
    for key, m in sorted(takes.items()):
        if key.startswith('narration/') and m.get('in') is not None:
            print('  narration, not cut: %s %.3f..%.3f' % (key, m['in'], m['out']))
    todo = [(k, m) for k, m in sorted(takes.items()) if m.get('verdict') in ('edit', 'replace') or (m.get('note') and m.get('verdict') != 'ok')]
    if todo:
        print('\nverdicts and notes, for you to act on:')
        for k, m in todo:
            print('  %-8s %-40s %s' % (m.get('verdict', ''), k, m.get('note', '')))
    print('%d take%s %s' % (done, '' if done == 1 else 's', 'to recut' if args.dry_run else 'recut'))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('trims', nargs='?', help="the page's saved marks (trims-*.json)")
    ap.add_argument('--map', action='store_true', help='rewrite sources.json')
    ap.add_argument('--dry-run', action='store_true', help='list the recuts, write nothing')
    ap.add_argument('--unpark', action='store_true', help='unpark a parked take given an OK or Trim verdict')
    args = ap.parse_args()
    if args.map:
        make_map()
    elif args.trims:
        apply(args)
    else:
        ap.error('give a trims file or --map')


if __name__ == '__main__':
    main()
