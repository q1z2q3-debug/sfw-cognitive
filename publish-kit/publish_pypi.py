#!/usr/bin/env python3
"""发布到 PyPI — 标准库 multipart 实现，零第三方依赖（无需 twine）。
凭据来自环境变量，由 run_with_creds.py 注入。
可用 PYPI_UPLOAD_URL 覆盖上传端点（用于本地自检）。
"""
import os, sys, hashlib, base64, pathlib, urllib.request, urllib.error, uuid

USER = os.environ.get('TWINE_USERNAME', '__token__')
TOKEN = os.environ.get('TWINE_PASSWORD', '')
URL = os.environ.get('PYPI_UPLOAD_URL', 'https://upload.pypi.org/legacy/')
DIST = pathlib.Path(os.environ.get('SFW_DIST_DIR',
                    str(pathlib.Path(__file__).parent/'dist')))
NAME, VER = 'sfw-tcm-cognitive-engine', '1.0.0'

if not TOKEN:
    print('❌ 缺少 TWINE_PASSWORD（PyPI token）'); sys.exit(2)

def multipart(fields, file_field, filename, content):
    b = '----sfw' + uuid.uuid4().hex
    out = bytearray()
    for k, v in fields.items():
        out += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
    out += (f'--{b}\r\nContent-Disposition: form-data; name="{file_field}"; '
            f'filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
    out += content + b'\r\n' + f'--{b}--\r\n'.encode()
    return bytes(out), f'multipart/form-data; boundary={b}'

def upload(path, filetype, pyversion):
    data = path.read_bytes()
    fields = {
        ':action': 'file_upload', 'protocol_version': '1',
        'metadata_version': '2.1', 'name': NAME, 'version': VER,
        'filetype': filetype, 'pyversion': pyversion,
        'md5_digest': hashlib.md5(data).hexdigest(),
        'sha256_digest': hashlib.sha256(data).hexdigest(),
        'blake2_256_digest': hashlib.blake2b(data, digest_size=32).hexdigest(),
    }
    body, ct = multipart(fields, 'content', path.name, data)
    auth = base64.b64encode(f'{USER}:{TOKEN}'.encode()).decode()
    req = urllib.request.Request(URL, data=body, method='POST', headers={
        'Content-Type': ct, 'Authorization': f'Basic {auth}',
        'User-Agent': 'sfw-tcm-publish/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print(f'  ✅ {path.name} → HTTP {r.status}'); return True
    except urllib.error.HTTPError as e:
        msg = e.read(600).decode(errors='replace')
        if e.code in (400, 409) and ('already exists' in msg.lower() or 'already been' in msg.lower()):
            print(f'  ⚠️ {path.name} → 该版本文件已存在（跳过）'); return True
        print(f'  ❌ {path.name} → HTTP {e.code}: {msg[:300]}'); return False
    except Exception as e:
        print(f'  ❌ {path.name} → {type(e).__name__}: {str(e)[:200]}'); return False

if __name__ == '__main__':
    files = sorted(DIST.iterdir())
    if not files: print('❌ dist/ 为空'); sys.exit(1)
    print(f'PyPI 发布: {NAME} {VER} → {URL}')
    ok = True
    for f in files:
        if f.suffix == '.whl': ok &= upload(f, 'bdist_wheel', 'py3')
        elif f.name.endswith('.tar.gz'): ok &= upload(f, 'sdist', 'source')
    print('  ✅ 全部完成' if ok else '  ❌ 存在失败项')
    sys.exit(0 if ok else 1)
