"""publish_ig.py - dang bai Instagram The P (@thepcapital) tu hang doi queue/ig_queue.json.

Chay tren GitHub Actions moi 15 phut (D-054, 30/11/2026). Chi dung thu vien chuan Python.
Bien moi truong: IG_TOKEN (page token The P Capital, app "The P Content"), IG_USER_ID.
Moi muc trong hang doi:
  {"id": "...", "at_utc": "2026-12-03T03:00:00Z", "type": "IMAGE|CAROUSEL|REELS",
   "media": ["https://..."], "caption": "...", "status": "pending|done|error|cancel",
   "ig_media_id": "", "permalink": "", "note": ""}
Muc toi gio (at_utc <= bay gio) va status=pending thi dang; ket qua ghi nguoc vao file.
Che do kiem token: python publish_ig.py --check-token
"""
import json, os, sys, time, datetime, urllib.request, urllib.parse, urllib.error

G = 'https://graph.facebook.com/v21.0'
TOKEN = os.environ.get('IG_TOKEN', '')
IG = os.environ.get('IG_USER_ID', '')
QUEUE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'queue', 'ig_queue.json')
MAX_PER_RUN = 3


def call(method, path, params=None):
    params = dict(params or {})
    params['access_token'] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    if method == 'GET':
        req = urllib.request.Request(f'{G}/{path}?{data.decode()}')
    else:
        req = urllib.request.Request(f'{G}/{path}', data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors='replace').replace(TOKEN, '***') if TOKEN else ''
        raise RuntimeError(f'HTTP {e.code} {path}: {body[:500]}')


def wait_ready(cid, minutes):
    end = time.time() + minutes * 60
    while time.time() < end:
        st = call('GET', cid, {'fields': 'status_code,status'})
        code = st.get('status_code')
        if code == 'FINISHED':
            return
        if code in ('ERROR', 'EXPIRED'):
            raise RuntimeError(f'container {cid} {code}: {st.get("status")}')
        time.sleep(15)
    raise RuntimeError(f'container {cid} chua FINISHED sau {minutes} phut')


def publish(item):
    t, media, cap = item['type'], item['media'], item.get('caption', '')
    if t == 'IMAGE':
        cid = call('POST', f'{IG}/media', {'image_url': media[0], 'caption': cap})['id']
        wait_ready(cid, 3)
    elif t == 'CAROUSEL':
        kids = []
        for u in media:
            p = {'is_carousel_item': 'true'}
            if u.lower().endswith('.mp4'):
                p.update(media_type='VIDEO', video_url=u)
            else:
                p['image_url'] = u
            k = call('POST', f'{IG}/media', p)['id']
            wait_ready(k, 10)
            kids.append(k)
        cid = call('POST', f'{IG}/media', {'media_type': 'CAROUSEL', 'children': ','.join(kids), 'caption': cap})['id']
        wait_ready(cid, 3)
    elif t == 'REELS':
        p = {'media_type': 'REELS', 'video_url': media[0], 'caption': cap, 'share_to_feed': 'true'}
        if len(media) > 1:
            p['cover_url'] = media[1]
        cid = call('POST', f'{IG}/media', p)['id']
        wait_ready(cid, 15)
    else:
        raise RuntimeError(f'type la: {t}')
    mid = call('POST', f'{IG}/media_publish', {'creation_id': cid})['id']
    link = call('GET', mid, {'fields': 'permalink'}).get('permalink', '')
    return mid, link


def main():
    if not TOKEN or not IG:
        sys.exit('Thieu IG_TOKEN hoac IG_USER_ID')
    if '--check-token' in sys.argv:
        r = call('GET', IG, {'fields': 'username,media_count'})
        print(f"Token OK - @{r.get('username')} - {r.get('media_count')} bai")
        return
    with open(QUEUE, encoding='utf-8') as f:
        q = json.load(f)
    now = datetime.datetime.now(datetime.timezone.utc)
    due = [i for i in q if i.get('status') == 'pending'
           and datetime.datetime.fromisoformat(i['at_utc'].replace('Z', '+00:00')) <= now]
    failed = False
    for item in sorted(due, key=lambda i: i['at_utc'])[:MAX_PER_RUN]:
        try:
            mid, link = publish(item)
            item.update(status='done', ig_media_id=mid, permalink=link,
                        note=f'dang {now.strftime("%Y-%m-%d %H:%M")}Z')
            print(f"[OK] {item['id']} -> {link}")
        except Exception as e:
            failed = True
            tries = item.get('tries', 0) + 1
            item['tries'] = tries
            item['note'] = str(e)[:600]
            if tries >= 3:
                item['status'] = 'error'
            print(f"[LOI] {item['id']} (lan {tries}): {e}")
    with open(QUEUE, 'w', encoding='utf-8') as f:
        json.dump(q, f, ensure_ascii=False, indent=2)
        f.write('\n')
    if not due:
        print('Khong co bai toi gio.')
    if failed:
        sys.exit(1)  # de GitHub gui email bao loi


if __name__ == '__main__':
    main()
