#!/usr/bin/env python3
"""What does your own Discourse do when the same reply is sent twice? Standard library only.

  export DISCOURSE_API_KEY=...        # the key your bot uses
  python3 own_forum.py --url https://forum.example.com --user your-bot --topic 1234          # prints the plan, sends nothing
  python3 own_forum.py --url https://forum.example.com --user your-bot --topic 1234 --yes    # about 3 minutes

It writes 3 to 6 short test replies into that topic and leaves them there, so make a fresh topic only your team can see.
"""
import argparse, concurrent.futures as cf, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument('--url', required=True); p.add_argument('--user', required=True); p.add_argument('--topic', required=True, type=int)
p.add_argument('--yes', action='store_true', help='really send the replies')
a = p.parse_args(); base = a.url.rstrip('/'); run = time.strftime('%H%M%S'); key = os.environ.get('DISCOURSE_API_KEY')
if not key: sys.exit('Set DISCOURSE_API_KEY first.')
if not re.match(r'https://|http://(localhost|127\.0\.0\.1)(:|/|$)', base): sys.exit('Use https, the key travels in a header.')


class NoRedirect(urllib.request.HTTPRedirectHandler):          # a redirect would carry the key to another address
    def redirect_request(self, *_): return None


web = urllib.request.build_opener(NoRedirect)


def call(path, body=None):
    r = urllib.request.Request(base + path, json.dumps(body).encode() if body else None,
                               {'Api-Key': key, 'Api-Username': a.user, 'Content-Type': 'application/json', 'User-Agent': 'own-forum-resend-check'})
    try:
        with web.open(r, timeout=60) as x: c, d = x.status, x.read()
    except urllib.error.HTTPError as e:
        c, d = e.code, e.read()
        if 300 <= c < 400:
            to = urllib.parse.urlsplit(urllib.parse.urljoin(base + path, e.headers.get('Location') or ''))
            return c, {'errors': [f'the forum redirects to {to.scheme}://{to.netloc}, if that is yours put it in --url']}
    except OSError as e: return 0, {'errors': [f'no answer: {e}']}
    try: d = json.loads(d)
    except ValueError: d = {'errors': [d[:150].decode('utf8', 'replace')]}
    return c, d if isinstance(d, dict) else {'errors': [str(d)[:150]]}


def send(text):
    c, d = call('/posts.json', {'topic_id': a.topic, 'raw': text})
    return {'status': c, 'id': d.get('id'), 'action': d.get('action'), 'error': (d.get('errors') or [None])[0]}


def copies(text):
    c, d = call(f'/t/{a.topic}.json?include_raw=true')
    return sum((q.get('raw') or '').strip() == text for q in d['post_stream']['posts']) if c == 200 else None


def show(r): return f"{r['status']} id {r['id']}" + (f" {r['action']}" if r['action'] else '') + (f" ({r['error']})" if r['error'] else '')


def verdict(x, y, n):
    if 429 in (x['status'], y['status']): return 'stopped by the posting limit, says nothing about repeats'
    if 'enqueued' in (x['action'], y['action']): return 'waiting for approval, look in the review queue for copies'
    if (n and n > 1) or (x['id'] and y['id'] and x['id'] != y['id']): return 'POSTED TWICE'
    if 0 in (x['status'], y['status']):
        return 'a request got no answer, ' + ('look in the topic for copies' if n is None else f'the topic has {n} cop{"y" if n == 1 else "ies"}')
    if x['status'] != 200 and y['status'] != 200: return 'neither was accepted'
    if x['id'] and x['id'] == y['id']: return 'second request got the original reply back'
    return 'one of the two was refused'


c, d = call(f'/t/{a.topic}.json')
blind = c == 403                                               # a "topics -> write" key can post but may not read
if blind:
    print(f'Discourse will not show topic {a.topic} to this key (403). That is normal for a granular key with only "topics: write". A wrong key or username looks the same.')
    print(f'The script will go by post ids instead of counting. Open {base}/t/{a.topic} yourself first and check it is the right, fresh topic.')
elif c != 200: sys.exit(f'Cannot read topic {a.topic}: {c} {(d.get("errors") or [""])[0]}')
elif 'post_stream' not in d: sys.exit(f'{base} answered, but not the way Discourse does. A login or protection page may be in front of it.')
else:
    print(f'Topic {a.topic}: "{d["title"]}", {d["posts_count"]} posts, as {a.user}')
    if d['posts_count'] > 12: sys.exit('Use a fresh topic. A long one is served in pages, and the count at the end would be wrong.')
if not a.yes: sys.exit('Would send the same reply twice, 5 s apart, then another pair 130 s apart, then a pair at the same moment. Add --yes to do it.')
rows = []
for n, wait in ((1, 5), (2, 130), (3, 0)):
    if n > 1: time.sleep(31)                                   # new accounts may post once every 30 s
    t = f'Resend check {run}, pair {n}. This is a test reply, please ignore it.'
    if wait:
        x = send(t); print(f'pair {n}: sent, resending in {wait} s', flush=True); time.sleep(wait); y = send(t)
    else:
        with cf.ThreadPoolExecutor(2) as pool: x, y = pool.map(send, (t, t))
    k = None if blind else copies(t); rows.append({'pair': n, 'apart_s': wait, 'first': x, 'second': y, 'copies_in_topic': k})
    print(f'pair {n}, {wait} s apart: {show(x)} | {show(y)} | copies in topic: {"not counted" if k is None else k} | {verdict(x, y, k)}', flush=True)
    json.dump(rows, open('own_forum_results.json', 'w'), indent=1)   # after every pair, so a broken run keeps what it has
print('Saved to own_forum_results.json (no key inside).')
