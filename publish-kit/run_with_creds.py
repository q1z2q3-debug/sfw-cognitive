#!/usr/bin/env python3
"""凭据执行器：优先用已有环境变量；否则从加密凭据目录解密注入。
输出自动脱敏，命令行不出现任何明文凭据。
用法: python3 run_with_creds.py <command> [args...]
"""
import os, sys, json, subprocess, pathlib, re

MAP = {'pypi_token':'TWINE_PASSWORD','twine_username':'TWINE_USERNAME',
       'github_token':'GITHUB_TOKEN','zenodo_token':'ZENODO_TOKEN'}

def load_from_env():
    return {k: os.environ.get(k) for k in set(MAP.values()) if os.environ.get(k)}

def load_from_vault():
    d = pathlib.Path(os.environ.get('SFW_CREDS_DIR',
                     str(pathlib.Path(__file__).parent/'.secrets')))
    enc, key = d/'credentials.enc', d/'master.key'
    if not (enc.exists() and key.exists()):
        return {}
    mode = (d/'mode').read_text().strip() if (d/'mode').exists() else 'fernet'
    if mode == 'fernet':
        from cryptography.fernet import Fernet
        raw = json.loads(Fernet(key.read_bytes()).decrypt(enc.read_bytes()))
    else:
        p = subprocess.run(['openssl','enc','-d','-aes-256-cbc','-pbkdf2',
                            '-pass','stdin','-in',str(enc)],
                           input=(key.read_text()+'\n').encode(), capture_output=True)
        if p.returncode: return {}
        raw = json.loads(p.stdout)
    return {MAP[k]: v for k, v in raw.items() if k in MAP}

def redact(text, vals):
    for v in vals:
        if v and len(v) > 8:
            text = text.replace(v, '***REDACTED***')
    return re.sub(r'(https://)[^/@\s]+@', r'\1***@', text)

def main(argv):
    creds = load_from_env()
    creds.update({k:v for k,v in load_from_vault().items() if k not in creds})
    env = os.environ.copy(); env.update(creds)
    p = subprocess.run(argv, env=env, capture_output=True, text=True)
    sys.stdout.write(redact(p.stdout, list(creds.values())))
    sys.stderr.write(redact(p.stderr, list(creds.values())))
    return p.returncode

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('用法: run_with_creds.py <command> [args...]'); sys.exit(2)
    sys.exit(main(sys.argv[1:]))
