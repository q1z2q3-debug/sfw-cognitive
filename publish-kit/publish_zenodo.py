#!/usr/bin/env python3
"""发布到 Zenodo — 创建 draft → 上传文件 → publish，零第三方依赖。
自动兼容 InvenioRDM(/api/records) 与 legacy(/api/deposit/depositions)。
凭据来自 ZENODO_TOKEN，由 run_with_creds.py 注入。
可用 ZENODO_API_BASE 覆盖基址（用于本地自检）。
"""
import os, sys, json, pathlib, urllib.request, urllib.error

TOKEN = os.environ.get('ZENODO_TOKEN', '')
BASE = os.environ.get('ZENODO_API_BASE', 'https://zenodo.org').rstrip('/')
ARCHIVE = pathlib.Path(os.environ.get('SFW_ARCHIVE',
    str(pathlib.Path(__file__).parent/'SFW_TCM_Cognitive_Engine_v1.zip')))

META = {
  'title': 'SFW-TCM Cognitive Engine v1.0: Ternary Syndrome Differentiation with Compatibility Conservation',
  'upload_type': 'software',
  'publication_date': '2026-12-14',
  'creators': [{'name': 'q1z2q3-debug'}],
  'description': ('<p>SFW-TCM applies the SFW-20 cognitive firmware to Traditional Chinese Medicine. '
    'Syndrome differentiation is encoded as a 9-dimensional ternary vector '
    '{Biao/Li, Han/Re, Xu/Shi, Shi, Yu, Zao} with values {-1,0,+1}; compatibility '
    'conservation is enforced by 25 hard rules (18 incompatible pairs + 19 mutual dreads x9). '
    'Includes 50 herb records, 12 classic formulas, Jun-Chen-Zuo-Shi role assignment, '
    'dosage bounds, pregnancy/toxicity filters, herb-drug interaction checks, SQLite case '
    'event sourcing, 26 unit tests and 41 real invariants. '
    '<b>Decision support only; not a substitute for a licensed TCM practitioner.</b></p>'),
  'license': 'Apache-2.0',
  'keywords': ['Traditional Chinese Medicine','ternary logic','cognitive architecture',
               'syndrome differentiation','compatibility conservation','SFW','knowledge system'],
  'related_identifiers': [{
      'identifier': 'https://github.com/q1z2q3-debug/sfw-cognitive/tree/sfw-tcm-v1',
      'relation': 'isSupplementTo', 'resource_type': 'software'}],
}
H = {'Authorization': f'Bearer {TOKEN}', 'User-Agent': 'sfw-tcm-publish/1.0'}

def call(method, path, body=None, raw=False):
    data = None
    hdr = dict(H)
    if body is not None:
        if raw: data = body; hdr['Content-Type'] = 'application/octet-stream'
        else: data = json.dumps(body).encode(); hdr['Content-Type'] = 'application/json'
    req = urllib.request.Request(BASE+path, data=data, method=method, headers=hdr)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            b = r.read()
            return r.status, (json.loads(b) if b and not raw else {})
    except urllib.error.HTTPError as e:
        b = e.read(800).decode(errors='replace')
        print(f'    HTTP {e.code} @ {method} {path}: {b[:200]}')
        return e.code, {}
    except Exception as e:
        print(f'    {type(e).__name__} @ {method} {path}: {str(e)[:160]}')
        return -1, {}

def ok(c): return 200 <= c < 300

if __name__ == '__main__':
    if not TOKEN: print('❌ 缺少 ZENODO_TOKEN'); sys.exit(2)
    if not ARCHIVE.exists(): print(f'❌ 归档不存在: {ARCHIVE}'); sys.exit(1)
    print(f'Zenodo 发布: {ARCHIVE.name} → {BASE}')

    # 1. 创建 draft
    st, d = call('POST', '/api/records', {'metadata': META})
    mode = 'rdm'
    if not ok(st):
        st, d = call('POST', '/api/deposit/depositions', {'metadata': META})
        mode = 'legacy'
    if not ok(st): print('❌ 创建 draft 失败'); sys.exit(1)
    rid = d.get('id'); print(f'  ✅ draft 创建 ({mode}) id={rid}')

    # 2. 上传文件
    key = ARCHIVE.name
    content = ARCHIVE.read_bytes()
    if mode == 'rdm':
        s, _ = call('POST', f'/api/records/{rid}/draft/files', [{'key': key}])
        if not ok(s): print('❌ 文件声明失败'); sys.exit(1)
        s, _ = call('PUT', f'/api/records/{rid}/draft/files/{key}/content', content, raw=True)
    else:
        # legacy multipart
        import uuid as _u
        b = '----sfw'+_u.uuid4().hex
        body = (f'--{b}\r\nContent-Disposition: form-data; name="name"\r\n\r\n{key}\r\n'
                f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{key}"\r\n'
                'Content-Type: application/octet-stream\r\n\r\n').encode() + content + f'\r\n--{b}--\r\n'.encode()
        h = dict(H); h['Content-Type'] = f'multipart/form-data; boundary={b}'
        req = urllib.request.Request(BASE+f'/api/deposit/depositions/{rid}/files',
                                     data=body, method='POST', headers=h)
        try:
            with urllib.request.urlopen(req, timeout=60) as r: s = r.status
        except urllib.error.HTTPError as e:
            print(f'    HTTP {e.code} @ legacy upload'); s = e.code
    if not ok(s): print('❌ 文件上传失败'); sys.exit(1)
    print(f'  ✅ 文件已上传 ({len(content)/1024:.1f} KB)')

    # 3. publish
    pub = (f'/api/records/{rid}/draft/actions/publish' if mode=='rdm'
           else f'/api/deposit/depositions/{rid}/actions/publish')
    s, res = call('POST', pub, {})
    if not ok(s): print('❌ publish 失败'); sys.exit(1)
    doi = res.get('doi') or res.get('metadata',{}).get('doi') or res.get('record_id')
    print(f'  ✅ 已发布 record={rid} doi={doi}')
    print('  ⚠️  Zenodo 发布后记录公开且不可删除，如需更正请新建版本')
