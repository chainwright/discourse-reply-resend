"""Sends replies the way answerLoops' lib/discourse/send.ts does, sends them again, then counts what is in the topic. All cases run side by side; the longest waits 310 s."""
import concurrent.futures as cf, json, time, urllib.error, urllib.request
S = json.load(open('/work/seed.json')); B = 'http://127.0.0.1:3000'; T = iter(S['topics']); ACK = 'this question needs human review'
def call(user, path, body=None, key=None, timeout=60):
    h = {'Api-Key': S['keys'][key or user], 'Api-Username': user, 'Content-Type': 'application/json'}
    r = urllib.request.Request(B + path, json.dumps(body).encode() if body else None, h); t = time.time()
    try:
        with urllib.request.urlopen(r, timeout=timeout) as x: c, d = x.status, x.read()
    except urllib.error.HTTPError as e: c, d = e.code, e.read()
    try: d = json.loads(d)
    except ValueError: d = {'text': d[:200].decode('utf8', 'replace')}
    return {'status': c, 'id': d.get('id'), 'action': d.get('action'), 'errors': d.get('errors'), 'took': round(time.time() - t, 1)}
def post(user, topic, raw, key=None): return call(user, '/posts.json', {'topic_id': topic, 'raw': raw}, key)
def inside(topic, raw):
    r = urllib.request.Request(f'{B}/t/{topic}.json?include_raw=true', headers={'Api-Key': S['keys']['modbot'], 'Api-Username': 'modbot'})
    p = json.load(urllib.request.urlopen(r, timeout=60))['post_stream']['posts']
    return [q for q in p if q.get('raw') == raw]
def again(name, user, wait, key=None):
    t = next(T); raw = f'Open Settings, then Billing, and press Update card. Case {name}.'
    a = post(user, t, raw, key); time.sleep(wait); b = post(user, t, raw, key)
    return {'case': name, 'user': user, 'wait_s': wait, 'first': a, 'second': b, 'same_id': a['id'] == b['id'], 'replies_in_topic': len(inside(t, raw))}
def running(name, user):
    t = next(T); raw = f'Open Settings, then Billing, and press Update card. Case {name} hold5s.'
    with cf.ThreadPoolExecutor(2) as p:
        a = p.submit(post, user, t, raw); time.sleep(2); b = p.submit(post, user, t, raw); a, b = a.result(), b.result()
    return {'case': name, 'user': user, 'first': a, 'second': b, 'same_id': a['id'] == b['id'], 'replies_in_topic': len(inside(t, raw))}
def two_topics(name, user):
    t, u = next(T), next(T); raw = f'Open Settings, then Billing, and press Update card. Case {name}.'
    a = post(user, t, raw); time.sleep(8); b = post(user, u, raw)
    return {'case': name, 'user': user, 'first': a, 'second': b, 'replies_in_topic': [len(inside(t, raw)), len(inside(u, raw))]}
def acknowledgment(name, user):
    t, u = next(T), next(T); raw = 'Thanks for reaching out — a team member will follow up shortly.\n\n@lead ' + ACK
    a = post(user, t, raw); time.sleep(8); b = post(user, u, raw)
    return {'case': name, 'user': user, 'first': a, 'second': b, 'replies_in_topic': [len(inside(t, raw)), len(inside(u, raw))]}
def held(name, user):
    raw = f'Open Settings, then Billing, and press Update card. Case {name}.'; a = post(user, S['held'], raw); time.sleep(130); b = post(user, S['held'], raw)
    return {'case': name, 'user': user, 'first': a, 'second_after_130s': b, 'replies_in_topic': len(inside(S['held'], raw))}
def marker(name, user):
    t = next(T); raw = 'Open Settings, then Billing, and press Update card.\n\n<!-- answerloops:3f2a9c -->'
    a = post(user, t, raw); q = inside(t, raw)
    return {'case': name, 'first': a, 'marker_in_raw': bool(q) and '3f2a9c' in q[0]['raw'], 'marker_in_cooked': bool(q) and '3f2a9c' in q[0]['cooked'], 'cooked': q and q[0]['cooked']}
def refused(name, user):
    t = next(T); raw = 'Yes, v2.'; a = post(user, t, raw)
    q = urllib.request.Request(B + '/admin/site_settings/min_post_length', json.dumps({'min_post_length': 5}).encode(), {'Api-Key': S['keys']['lead'], 'Api-Username': 'lead', 'Content-Type': 'application/json'}, method='PUT')
    urllib.request.urlopen(q, timeout=60).read(); time.sleep(5); b = post(user, t, raw); time.sleep(125); c = post(user, t, raw)
    return {'case': name, 'user': user, 'first': a, 'after_the_fix_5s': b, 'after_the_fix_130s': c, 'replies_in_topic': len(inside(t, raw))}
def too_fast(name, user):
    t, u = next(T), next(T); a = post(user, t, 'Open Settings, then Billing, and press Update card. Case Q one.'); time.sleep(2); b = post(user, u, 'Your invoices are under Billing, History. Case Q two.')
    return {'case': name, 'user': user, 'first': a, 'second': b}
def later(s, f, *a): time.sleep(s); return f(*a)
def named(name, user):
    t, u = next(T), next(T); ack = 'Thanks for reaching out — a team member will follow up shortly.\n\n@lead ' + ACK
    x, y = ack + f'\n\n<!-- answerloops:topic-{t} -->', ack + f'\n\n<!-- answerloops:topic-{u} -->'
    a = post(user, t, x); time.sleep(8); b = post(user, u, y); time.sleep(5); c = post(user, t, x)
    return {'case': name, 'user': user, 'first_ticket': a, 'second_ticket': b, 'first_again': c, 'again_same_id': a['id'] == c['id'], 'replies_in_topic': [len(inside(t, x)), len(inside(u, y))]}
def gave_up(name, user, resend_at):
    t = next(T); raw = f'Open Settings, then Billing, and press Update card. Case {name} hold12s.'; s = time.time()
    try: call(user, '/posts.json', {'topic_id': t, 'raw': raw}, timeout=10); a = 'answered'
    except (TimeoutError, OSError) as e: a = f'gave up after {time.time() - s:.0f} s'
    time.sleep(max(0, resend_at - (time.time() - s))); b = post(user, t, raw); q = inside(t, raw)
    return {'case': name, 'user': user, 'first': a, 'resent_at_s': resend_at, 'second': b, 'replies_in_topic': len(q), 'second_is_the_first_reply': bool(q) and b['id'] == q[0]['id']}
jobs = [(again, 'A', 'bota', 5), (again, 'B', 'modbot', 5), (again, 'C', 'botc', 130), (again, 'D', 'modbot', 130), (again, 'E', 'bote', 310), (two_topics, 'G1', 'botg'), (two_topics, 'G2', 'modbot'), (held, 'H', 'both'),
        (again, 'I', 'boti', 5, 'topics_write'), (refused, 'J', 'botj'), (marker, 'K', 'botk'), (acknowledgment, 'L', 'botl'), (named, 'MN', 'botm'), (too_fast, 'Q', 'botq'),
        (later, 30, running, 'F1', 'botf'), (later, 32, running, 'F2', 'modbot'), (later, 45, gave_up, 'O1', 'boto', 40), (later, 47, gave_up, 'O2', 'modbot', 40), (later, 60, gave_up, 'P1', 'botp', 10), (later, 62, gave_up, 'P2', 'modbot', 10)]
out = []
with cf.ThreadPoolExecutor(len(jobs)) as p:
    fs = []
    for f, *a in jobs: fs.append(p.submit(f, *a)); time.sleep(.4)
    for f, j in zip(fs, jobs):
        try: r = f.result()
        except Exception as e: r = {'case': str(j[1:5]), 'broke': repr(e)}
        out.append(r); print(json.dumps(r, ensure_ascii=False), flush=True)
json.dump({'discourse': S['version'], 'unique_posts_mins': S['unique_posts_mins'], 'staff': S['staff'], 'cases': out}, open('/work/results.json', 'w'), indent=1, ensure_ascii=False)
