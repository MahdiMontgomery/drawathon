import json, time, secrets, random, os, base64, gzip, re, copy
from pathlib import Path

db = None
memory = {}
if os.getenv('TABLE'):
    import boto3

    db = boto3.resource('dynamodb').Table(os.environ['TABLE'])


def read(key, default=None):
    if db:
        item = db.get_item(Key={'id': key}, ConsistentRead=True).get('Item')
        if not item:
            return default
        raw = item['data']
    else:
        raw = memory.get(key)
    if not raw:
        return default
    return json.loads(gzip.decompress(base64.b64decode(raw[1:])) if raw.startswith('!') else raw)


def save(s):
    old = s['v']
    s['v'] += 1
    data = json.dumps(s, ensure_ascii=False, separators=(',', ':'))
    if len(data) > 2500:
        data = '!' + base64.b64encode(gzip.compress(data.encode(), 2)).decode()
    if db:
        args = (
            {'ConditionExpression': 'attribute_not_exists(id)'}
            if not old
            else {'ConditionExpression': 'v = :v', 'ExpressionAttributeValues': {':v': old}}
        )
        item = dict(id=s['id'], v=s['v'], data=data)
        if 'expires' in s:
            item['expires'] = s['expires']
        try:
            db.put_item(Item=item, **args)
        except db.meta.client.exceptions.ConditionalCheckFailedException:
            return False
    else:
        if read(s['id'], {}).get('v', 0) != old:
            return False
        memory[s['id']] = data
    return True


if db and os.getenv('CONTENT'):
    files = read(os.environ['CONTENT'])


def load(name):
    return files[name] if 'files' in globals() else Path(name).read_text()


categories = json.loads(load('cards.json'))
words = load('words.txt').strip().splitlines()
socket_url = os.getenv('SOCKET', '')
page = (
    load('page.html')
    .replace('/*cats*/', load('cats.js'))
    .replace('/*comedy*/', load('comedy.js'))
    .replace('/*reserve*/{}', load('reserve.json'))
    .replace('/*exhibition*/', load('exhibition.js'))
    .replace('WS_ENDPOINT', socket_url)
)
if 'judge' not in globals():
    from judge import judge, raster, MODEL
    from providers import safe_options, valid_lines, export_metrics, typhoon, direction, CUES
    from content import choices, offset, add_groups
    from keepsakes import add_keepsakes, remember_theme, greetings, callbacks, postcards
    from studio import produce, live, prepare, verdict, summarize
add_keepsakes(categories, words, offset)
decks = add_groups(load('groups.txt'), categories, words)
AI_ENABLED = os.getenv('AI_JUDGE') == '1'
ROUNDS = 8


def now_ms():
    return time.time_ns() // 1000000


def lobby(s):
    s.update(
        match=secrets.token_hex(8),
        ai=AI_ENABLED,
        score=[0, 0],
        gallery=[],
        targets=s.get('targets', {}),
        used=[],
        tributes=[],
        ready=[False, False],
        streak=[0, 0],
        best=[0, 0],
        reserved=s.get('reserved', {}),
        r=dict(mode=-1, phase='ready', nonce=secrets.token_hex(8)),
    )


def pool_for(group):
    d = decks[group]
    return set(range(d['start'], d['start'] + d['count']))


def vote(s, p, v):
    r = s['r']
    if type(v) != int or not 0 <= v < len(decks):
        return False
    votes = r.setdefault('votes', [None, None])
    if votes[p] != None:
        return False
    votes[p] = v
    if None in votes:
        return True
    winner = votes[0] if votes[0] == votes[1] else secrets.choice(votes)
    r['winner'] = winner
    # Replace only rewards outside the selected group. Keep the two offers disjoint.
    pool = pool_for(winner)
    for artist, index in list(s['reserved'].items()):
        if index not in pool:
            del s['reserved'][artist]
            offers = r.setdefault('replacement', {})
            available = pool - set(s['reserved'].values())
            for batch in offers.values():
                available.difference_update(batch)
            offers[str(1 - int(artist))] = random.sample(sorted(available), 3)
    return True


def new(s):
    if 'winner' in s['r']:
        s['group'] = s['r']['winner']
    if s['r']['mode'] == -2:
        lobby(s)
    n = len(s['gallery'])
    p = n % 2
    available = pool_for(s.get('group', 0)) - set(s['used']) - set(s['reserved'].values())
    fresh = [i for i in available if 50 <= i < 60 or all(i // 5 != j // 5 for j in s['used'])]
    index = s['reserved'].pop(str(p), None)
    if index is None:
        index = random.choice(fresh or sorted(available))
    s['used'].append(index)
    remaining = s['targets'].setdefault(str(index), [])
    if not remaining:
        remaining.extend(random.sample(range(10), 10))
    category, opts, key, word = choices(categories, words, index, remaining.pop())
    s['ready'] = [False, False]
    s['r'] = dict(
        nonce=secrets.token_hex(8),
        mode=3,
        phase='draw',
        prompt=category,
        opts=opts,
        key=key,
        word=word,
        ink=[],
        events=[],
        lines=[],
        lead=p,
        deadline=now_ms() + 45000,
        ratings=[None, None],
        round=n + 1,
    )


def record(s, name, **data):
    return save(dict(id=name + ':' + s['r']['nonce'], expires=s['expires'], v=0, **data))


def append(r, b):
    batch = b['value']
    events = r['events']
    start = b['start']
    if type(batch) != list or type(start) != int or not 0 <= start <= len(events) or start + len(batch) > 16000:
        return False
    fresh = batch[len(events) - start :]
    if not fresh:
        return False
    ink = r['ink'][:]
    last = events[-1][0] if events else 0
    for z in fresh:
        if type(z) != list or len(z) != 3 or not all(type(n) == int for n in z):
            return False
        t, x, y = z
        if not last <= t <= 45000 or not -2 <= x <= 1000 or not 0 <= y <= 1000 or (x == 0 and y > 10):
            return False
        last = t
        if x == -2:
            ink = []
        elif x == -1:
            while ink and ink.pop()[0]:
                pass
        elif len(ink) < 3000:
            ink.append([x, y])
        else:
            return False
    events.extend(fresh)
    r['ink'] = ink
    return True


def freeze(s):
    remember_theme(s)
    r = s['r']
    p = 1 - r['lead']
    r['guess'] = read('guess:' + r['nonce'], {}).get('pick')
    r['correct'] = r['guess'] == r['key']
    s['streak'][p] = s['streak'][p] + 1 if r['correct'] else 0
    s['best'][p] = max(s['best'][p], s['streak'][p])
    if r['correct']:
        r['offers'] = random.sample(
            sorted(pool_for(s.get('group', 0)) - set(s['used']) - set(s['reserved'].values())), 3
        )
    r.update(phase='prep', started=now_ms())


def profile():
    return read('duo:history') or dict(id='duo:history', v=0, counts=[0, 0, 0], lore=['', ''], matches=[])


def gallery(s):
    return [read('card:' + key)['card'] for key in s['gallery']]


def archive(s):
    cards = gallery(s)
    key = s['match']
    low = min(cards, key=lambda c: c['total'])
    h = profile()
    if key in h['matches']:
        return
    lore = summarize(h, cards) if s['ai'] else h['lore']
    save(dict(id='hall:' + key, v=0, card=low, date=int(time.time())))
    for _ in range(6):
        if key in h['matches']:
            return
        h['matches'].append(key)
        a, b = s['score']
        h['counts'][2 if a == b else int(b > a)] += 1
        h['lore'] = lore
        if save(h):
            return
        h = profile()
    raise RuntimeError('archive contention')


def finish_score(s, points):
    r = s['r']
    p = r['lead']
    r.update(aiScore=points, phase='scores', started=now_ms())
    total = sum(r['ratings']) + (points or 0)
    s['score'][p] += total
    top = max(r['lines'], key=lambda line: (sum(line['likes']), -line.get('both', 9999999999999)), default=None)
    caption = top['text'] if top and any(top['likes']) else r['reveal']
    card = dict(
        date=int(time.time()),
        artist=p,
        keyword=r['opts'][r['key']],
        category=r['prompt'],
        ink=r['ink'],
        ratings=r['ratings'],
        aiScore=points,
        total=total,
        correct=r['correct'],
        caption=caption,
        number=r['round'],
        laughs=[[l['text'][i] for l in r['lines'] if l['likes'][i]] for i in range(2)],
        reaction=r['reveal'],
    )
    record(s, 'card', card=card)
    s['gallery'].append(r['nonce'])


def advance(s):
    r = s['r']
    if 'offers' in r:
        r['phase'] = 'category'
    elif r['round'] == 8:
        r.update(phase='archive', started=now_ms())
    else:
        r['phase'] = 'ready'


def apply(s, p, b, at):
    op = b['op']
    r = s['r']
    v = b.get('value')
    phase = r['phase']
    if op == 'join' and p == 1 and not s['joined']:
        s['joined'] = True
        return True
    if b.get('nonce') != r['nonce']:
        return False
    if not s['joined']:
        return False
    if r['mode'] in (-1, -2):
        if op == 'vote':
            return vote(s, p, v)
        if 'winner' not in r:
            return False
        pending = r.get('replacement', {})
        if op == 'replace' and str(p) in pending and type(v) == int and 0 <= v < 3:
            s['reserved'][str(1 - p)] = pending.pop(str(p))[v]
            return True
        if pending:
            return False
    if op == 'ready' and phase in ('ready', 'finished') and not s['ready'][p]:
        s['ready'][p] = True
        if all(s['ready']):
            new(s)
        return True
    if r['mode'] != 3:
        return False
    artist = p == r['lead']
    if phase == 'draw' and at < r['deadline']:
        if artist:
            return op == 'ink' and append(r, b)
        if op == 'shown' and type(v) == dict and len(r['lines']) < 4:
            t = v.get('t')
            text = v.get('text')
            lines = r['lines']
            if type(t) != int or not 0 <= t <= 45000 or (lines and t - lines[-1]['t'] < 6000):
                return False
            if type(text) != str or not 1 <= len(text) <= 180 or re.search('[<>\n]', text):
                return False
            voice, heat, cue, _ = safe_options(v)
            pair = ['', '']
            pair[p] = text
            lines.append(
                dict(
                    t=t,
                    text=pair,
                    cue=cue,
                    voice=voice,
                    heat=heat,
                    likes=[False, False],
                    beat=v.get('beat')
                    if v.get('beat') in ['clear', 'undo', 'clock', 'shape', 'pause', 'color', 'rush', 'erase']
                    else 'shape',
                )
            )
            return True
    if (
        op == 'laugh'
        and (phase == 'replay' or (phase == 'draw' and not artist))
        and type(v) == int
        and 0 <= v < len(r['lines'])
    ):
        line = r['lines'][v]
        if line['likes'][p]:
            return False
        line['likes'][p] = True
        if all(line['likes']):
            line['both'] = at
        return True
    if phase == 'rating' and op == 'rate' and type(v) == int and 0 <= v <= 10 and r['ratings'][p] is None:
        r['ratings'][p] = v
        if None not in r['ratings']:
            r.update(phase='judging', started=now_ms())
        return True
    if phase == 'failed' and op == 'retry':
        r.update(phase='judging', started=now_ms())
        return True
    if phase == 'category' and not artist and op == 'category' and type(v) == int and 0 <= v < 3:
        s['reserved'][str(r['lead'])] = r.pop('offers')[v]
        advance(s)
        return True
    return False


def job(s):
    r = s['r']
    phase = r['phase']
    if phase == 'prep':
        prepare(r, s['streak'][1 - r['lead']], s['ai'])
        r.update(phase='replay', replayAt=now_ms() + 1400)
    elif phase == 'judging':
        try:
            points = judge(r['ink'], r['opts'][r['key']]) if s['ai'] else None
        except Exception:
            # A second failure scores the round on the two human ratings, so a prompt the model refuses cannot stall a match.
            r['fails'] = r.get('fails', 0) + 1
            if r['fails'] < 2:
                r['phase'] = 'failed'
            else:
                finish_score(s, None)
        else:
            finish_score(s, points)
    elif phase == 'scores':
        r['verdict'] = verdict(r, s['ai'])
        r['shownAt'] = now_ms()
    elif phase == 'archive':
        archive(s)
        s['r'] = dict(mode=-2, phase='finished', nonce=secrets.token_hex(8))
    r.pop('claim', None)


def tick(s, at):
    r = s['r']
    phase = r['phase']
    if phase == 'draw' and at >= r['deadline']:
        freeze(s)
        return True
    if phase == 'replay' and at >= r['replayAt'] + 10000:
        r['phase'] = 'rating'
        return True
    if phase == 'scores' and 'verdict' in r:
        if at >= r['shownAt'] + 2500:
            advance(s)
            return True
    return False


def welcome(s, p, visit):
    # One shuffled bag per player across rooms. Polls, retries and multiple tabs
    # can revisit an existing page without consuming another greeting.
    key = 'duo:openers:' + str(p)
    if not isinstance(visit, str) or not re.fullmatch('[0-9a-f-]{36}', visit):
        visit = s['match']
    for _ in range(8):
        d = read(key) or dict(id=key, v=0, bag=[], recent={})
        if visit in d['recent']:
            return greetings[d['recent'][visit]][p]
        if not d['bag']:
            d['bag'] = list(range(len(greetings)))
            random.shuffle(d['bag'])
            # Avoid the previous visit, including the old six-line rotation on upgrade.
            last = d.get('last', int(s['match'][:8], 16) % 6)
            if d['bag'][-1] == last:
                d['bag'][0], d['bag'][-1] = d['bag'][-1], d['bag'][0]
        d['last'] = d['recent'][visit] = d['bag'].pop()
        if len(d['recent']) > 16:
            del d['recent'][next(iter(d['recent']))]
        if save(d):
            return greetings[d['last']][p]
    raise RuntimeError('greeting contention')


def view(s, p, visit=None):
    r = s['r']
    phase = r['phase']
    out = {k: s[k] for k in ['match', 'joined', 'score', 'ready', 'ai', 'v']}
    out.update(
        p=p,
        serverTime=now_ms(),
        total=8,
        round=r.get('round', len(s['gallery'])),
        guest=s['keys'][1] if not p and not s['joined'] else '',
        gallery=[],
        r=dict(mode=r['mode'], phase=phase, nonce=r['nonce']),
    )
    x = out['r']
    if r['mode'] == -1 and s['joined']:
        out['welcome'] = welcome(s, p, visit)
    if phase == 'finished':
        out.update(gallery=gallery(s), best=s['best'])
        chance = int(s['match'][:8], 16)
        if chance % 5 == 0:
            out['postcard'] = postcards[(chance // 5) % len(postcards)][p]
        out['record'] = profile()['counts']
    if r['mode'] != 3:
        votes = r.get('votes', [None, None])
        pending = r.get('replacement', {})
        x.update(
            decks=[dict(name=d['name'][p], icon=d['icon'], count=d['count']) for d in decks],
            mine=votes[p],
            winner=r.get('winner'),
            waiting=bool(pending),
        )
        if 'winner' in r:
            x['votes'] = votes
        if str(p) in pending:
            x['replacement'] = [categories[i].split('|')[0] for i in pending[str(p)]]
        return out
    deck = decks[s.get('group', 0)]
    x['group'] = deck['icon'] + ' ' + deck['name'][p]
    artist = p == r['lead']
    x.update(lead=r['lead'], prompt=r['prompt'], ink=r['ink'], done=phase != 'draw', deadline=r['deadline'])
    if phase == 'draw':
        x.update(opts=r['opts'], count=len(r['events']), last=r['events'][-1][0] if r['events'] else 0)
        if artist:
            x['key'] = r['key']
        else:
            x['locked'] = read('guess:' + r['nonce'], {}).get('pick')
            x['edit'] = next(([i, e[1]] for i, e in reversed(list(enumerate(r['events']))) if e[1] < 0), None)
    if phase in ('draw', 'replay') and (not artist or phase == 'replay'):
        x['lines'] = [
            dict(text=l['text'][p], t=l['t'], likes=l['likes'], voice=l['voice'], cue=l['cue']) for l in r['lines']
        ]
    if phase == 'replay':
        x.update(events=r['events'], replayAt=r['replayAt'])
    if phase in ('draw', 'prep', 'replay'):
        return out
    x.update(
        opts=r['opts'],
        key=r['key'],
        word=r['word'],
        reveal=r['reveal'][p],
        guess=r['guess'],
        timedOut=r['guess'] is None,
        streak=s['streak'][1 - r['lead']],
        rated=[v != None for v in r['ratings']],
        failed=phase == 'failed',
        judging=phase == 'judging',
    )
    if 'tribute' in r:
        x['aside'] = callbacks[r['tribute']][1 + p]
    x['ratings'] = r['ratings'][:]
    if 'aiScore' not in r:
        x['ratings'][1 - p] = None
    else:
        x.update(aiScore=r['aiScore'], verdict=r.get('verdict', ['', ''])[p])
        if phase == 'category' and not artist:
            x['offers'] = [categories[i].split('|')[0] for i in r['offers']]
    return out


def metrics(s, p, b):
    r = s['r']
    events = b.get('value')
    if r['mode'] != -2 or r['nonce'] != b.get('nonce') or not isinstance(events, list) or len(events) > 32:
        return {}
    for row in events:
        if type(row) != dict or set(row) != {'voice', 'heat', 'round', 'slot', 'ms', 'liked', 'source', 'cue'}:
            return {}
        if (
            row['source'] not in ('nova', 'typhoon', 'gemini', 'callback', 'story', 'local', 'backup', 'reserve')
            or type(row['liked']) != bool
        ):
            return {}
        for field, lo, hi in [
            ('voice', 0, 4),
            ('heat', 0, 2),
            ('round', 1, 8),
            ('slot', 1, 8),
            ('ms', -1, 8000),
            ('cue', 0, 11),
        ]:
            if type(row[field]) != int or not lo <= row[field] <= hi:
                return {}
        row['language'] = 'th' if p else 'en'
    claim = dict(id=f'metrics:{s["id"]}:{r["nonce"]}:{p}', expires=s['expires'], v=0)
    if db and save(claim):
        try:
            export_metrics(events)
        except Exception:
            pass
    return {}


def commentary(s, p, b, arrival):
    r = s['r']
    if (
        not s['ai']
        or r['phase'] != 'draw'
        or p == r['lead']
        or b.get('nonce') != r['nonce']
        or arrival >= r['deadline'] - 10000
    ):
        return {}
    opts = safe_options(b)
    key = 'budget:' + r['nonce']
    budget = read(key) or dict(id=key, v=0, expires=s['expires'], pixels=[], last=0)
    if budget['v'] >= 2 or arrival - budget['last'] < 6000:
        return {}
    use_thai = p and not budget['v']
    if not use_thai:
        pixels = set()
        pen = 0
        prev = None
        for x, y in r['ink']:
            if not x:
                pen = y
                prev = None
                continue
            a, b0 = prev or (x, y)
            steps = 1 + max(abs(a - x), abs(b0 - y)) // 20
            for j in range(1, steps + 1):
                k = int((a + (x - a) * j / steps) // 20) + 50 * int((b0 + (y - b0) * j / steps) // 40)
                if pen == 10:
                    pixels.discard(k)
                else:
                    pixels.add(k)
            prev = x, y
        if len(pixels.symmetric_difference(budget['pixels'])) < 6:
            return {}
        budget['pixels'] = list(pixels)
    budget['last'] = arrival
    if not save(budget):
        return {}
    try:
        h = profile()
        lore = h['lore'] + [f'Head to head wins {h["counts"][:2]}, ties {h["counts"][2]}']
        # Never interpolate the target, guessed choices or current round state into live prompts.
        lore = [
            line
            for line in lore
            if not any(
                w.casefold() in line.casefold() for w in re.findall(r'[a-zA-Z]{3,}|[ก-๙]{2,}', r['opts'][r['key']])
            )
        ]
        raw = typhoon(opts, 1) if use_thai else live(r['ink'], p, opts, budget['v'], lore)
        return dict(source='typhoon' if use_thai else 'nova', lines=valid_lines(raw, bool(p), opts, r['opts']))
    except Exception:
        return {}


def history(s, p, b):
    h = profile()
    op = b['op']
    key = b.get('value')
    if op == 'history':
        return dict(counts=h['counts'], matches=h['matches'][::-1])
    if op == 'entry' and key in h['matches']:
        return read('hall:' + key, {})
    if p or op not in ('forget', 'remove'):
        return {}
    if op == 'forget':
        h['lore'] = ['', '']
    elif key in h['matches']:
        h['matches'].remove(key)
    else:
        return {}
    if not save(h):
        return {}
    if op == 'remove':
        item = read('hall:' + key)
        if item:
            save(dict(id=item['id'], v=item['v'], expires=int(time.time())))
    return dict(ok=True)


def notify(s, only=None):
    if not socket_url:
        return
    from botocore.config import Config

    client = boto3.client(
        'apigatewaymanagementapi',
        config=Config(connect_timeout=1, read_timeout=1, retries={'total_max_attempts': 1}),
        endpoint_url=socket_url.replace('wss:', 'https:'),
    )
    for p in [only] if only is not None else [0, 1]:
        link = read('ws:' + s['id'] + str(p))
        if link:
            try:
                client.post_to_connection(
                    ConnectionId=link['connection'],
                    Data=json.dumps(dict(type='state.changed', v=s['v'], phase=s['r']['phase'])).encode(),
                )
            except Exception:
                pass


def run(b, arrival):
    op = b['op']
    if op == 'create':
        if not secrets.compare_digest(b['token'], os.environ['HOST_KEY']):
            raise ValueError()
        s = dict(
            id=secrets.token_hex(12),
            keys=[secrets.token_hex(24) for _ in range(2)],
            expires=int(time.time()) + 14400,
            v=0,
            joined=False,
        )
        lobby(s)
        if not save(s):
            raise ValueError()
        return dict(id=s['id'], token=s['keys'][0])
    if not re.fullmatch('[a-f0-9]{24}', b['id']):
        raise ValueError()
    for _ in range(8):
        s = read(b['id'])
        p = s['keys'].index(b['token'])
        if s['expires'] <= time.time():
            raise ValueError()
        if op in ('history', 'entry', 'forget', 'remove'):
            return history(s, p, b)
        if op == 'metrics':
            return metrics(s, p, b)
        r = s['r']
        if 'phase' not in r:
            if r['mode'] == 3:
                r.update(
                    phase='ready' if 'aiScore' in r else 'rating' if r['done'] else 'draw',
                    round=max(1, len(s['gallery']) + int('aiScore' not in r)),
                    events=[[0, x, y] for x, y in r['ink']],
                    lines=[],
                    word=['', '', '', ''],
                    reveal=['', ''],
                    correct=r['guess'] == r['key'],
                )
            for i, card in enumerate(s['gallery']):
                if isinstance(card, dict):
                    key = secrets.token_hex(8)
                    card.update(
                        number=i + 1,
                        total=sum(card['ratings']) + (card.get('aiScore') or 0),
                        caption=['', ''],
                        correct=False,
                    )
                    save(dict(id='card:' + key, v=0, card=card, expires=s['expires']))
                    s['gallery'][i] = key
            if r['mode'] != 3:
                r['phase'] = 'ready' if r['mode'] == -1 else 'finished'
            s.update(reserved={}, best=[0, 0], streak=[0, 0])
            if not save(s):
                continue
        if op == 'comment':
            return commentary(s, p, b, arrival)
        if (
            op == 'pick'
            and r['phase'] == 'draw'
            and p != r['lead']
            and b.get('nonce') == r['nonce']
            and r['deadline'] - 25000 <= arrival < r['deadline']
        ):
            v = b.get('value')
            if type(v) == int and 0 <= v < 10:
                record(s, 'guess', pick=v)
            return view(s, p, b.get('visit'))
        if tick(s, arrival):
            if not save(s):
                continue
            notify(s)
            return view(s, p, b.get('visit'))
        if r['phase'] in ('prep', 'judging', 'archive', 'scores') and (r['phase'] != 'scores' or 'verdict' not in r):
            if r['phase'] == 'scores' and (b.get('v') != s['v'] or arrival < r['started'] + 900):
                return view(s, p, b.get('visit'))
            if not r.get('claim') or now_ms() - r['claim'] > 22000:
                r['claim'] = now_ms()
                if not save(s):
                    continue
                job(s)
                if not save(s):
                    continue
                notify(s)
                return view(s, p, b.get('visit'))
        if op == 'poll' and b.get('v') == s['v']:
            if r['phase'] == 'draw' and p != r['lead'] and b.get('unlocked') and read('guess:' + r['nonce']):
                return view(s, p, b.get('visit'))
            return {}
        if op == 'poll' or not apply(s, p, b, arrival):
            return view(s, p, b.get('visit'))
        if save(s):
            if op not in ('shown', 'laugh') or r['phase'] == 'replay':
                notify(s, 1 - p if op == 'ink' else None)
            return view(s, p, b.get('visit'))
    raise RuntimeError('room busy')


def socket(event):
    if event['requestContext']['routeKey'] != '$default':
        return {'statusCode': 200}
    try:
        b = json.loads(event['body'])
        s = read(b['id'])
        p = s['keys'].index(b['token'])
        if b['op'] != 'session.resume' or s['expires'] <= time.time():
            raise ValueError()
        key = 'ws:' + s['id'] + str(p)
        save(
            dict(
                id=key,
                v=read(key, {}).get('v', 0),
                expires=s['expires'],
                connection=event['requestContext']['connectionId'],
            )
        )
        notify(s, p)
        return {'statusCode': 200}
    except Exception:
        return {'statusCode': 403}


def handler(event, context):
    if 'connectionId' in event['requestContext']:
        return socket(event)
    method = event['requestContext']['http']['method']
    headers = {
        'Cache-Control': 'no-store',
        'Referrer-Policy': 'no-referrer',
        'X-Content-Type-Options': 'nosniff',
        'Content-Security-Policy': "connect-src 'self' "
        + socket_url
        + "; default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'",
    }
    if method == 'GET':
        return dict(statusCode=200, headers={**headers, 'Content-Type': 'text/html; charset=utf-8'}, body=page)
    try:
        if method != 'POST' or event['headers'].get('x-game') != '1' or len(event['body']) > 50000:
            raise ValueError()
        body = json.loads(event['body'])
        if not isinstance(body, dict) or not isinstance(body.get('token'), str):
            raise ValueError()
        result = run(body, event['requestContext'].get('timeEpoch', now_ms()))
        status = 200
    except (KeyError, ValueError, TypeError, IndexError):
        result = {}
        status = 403
    return dict(
        statusCode=status,
        headers={**headers, 'Content-Type': 'application/json'},
        body=json.dumps(result, ensure_ascii=False),
    )
