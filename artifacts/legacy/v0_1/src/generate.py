"""Offline, intentionally narrow adapter for the archived Spark300B cookbook."""
import argparse
import configparser
import difflib
import hashlib
import json
import pathlib
import re
import shlex

ROOT = pathlib.Path(__file__).resolve().parents[1]
ROLES = ['master', 'store', 'prefill', 'decode_2node', 'decode_4node', 'router']
MAPPING = {
 'master': ('mooncake_master_global', 'mooncake_master', 'exec mooncake_master'),
 'store': ('mooncake_client_global', 'mooncake_client', 'exec env -u MC_FORCE_TCP -u LD_PRELOAD mooncake_client'),
 'prefill': ('global_prefill_common', 'sglang_prefill', 'SERVER_ARGS=('),
}
BEGIN = '# ==================== L4/DFS专属参数 ===================='

def sha(data):
    return hashlib.sha256(data).hexdigest()

def extract(text):
    blocks = re.findall(r'^```Bash\s*\n(.*?)^```\s*$', text, re.M | re.S)
    if len(blocks) != 6:
        raise ValueError('Expected exactly six reviewed Bash blocks')
    signatures = ['exec mooncake_master', 'mooncake_client', 'SGLANG_DEPLOY_ROLE=prefill',
                  'SGLANG_DEPLOY_ROLE=decode\n', 'SGLANG_DEPLOY_ROLE=decode-1m', 'sglang_router.launch_router']
    for block, signature in zip(blocks, signatures):
        if signature not in block:
            raise ValueError('Cookbook layout changed; review adapter first')
    return dict(zip(ROLES, blocks))

def load_profile(path, dfs_root=None):
    cfg = configparser.ConfigParser(interpolation=None, strict=True, inline_comment_prefixes=None)
    cfg.optionxform = str
    cfg.read_string(path.read_text(encoding='utf-8-sig'))
    result = {}
    for role, (env_section, cli_section, _) in MAPPING.items():
        env = dict(cfg.items(env_section)); cli = dict(cfg.items(cli_section))
        env.pop('MOONCAKE_EXT_DIR', None)
        for key in env:
            if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', key):
                raise ValueError('Invalid environment key')
            env[key] = env[key].replace('__DFS_CACHE_ROOT__', dfs_root or '__DFS_CACHE_ROOT__')
        for key in cli:
            if not re.fullmatch(r'[a-zA-Z0-9_-]+', key):
                raise ValueError('Invalid CLI key')
        result[role] = {'env': env, 'cli': cli}
    return result

def adapt(script, role, profile):
    if role not in MAPPING:
        return script
    if BEGIN in script:
        raise ValueError('Input must be original baseline, not generated output')
    marker = MAPPING[role][2]
    lines = script.splitlines(keepends=True)
    positions = [i for i, line in enumerate(lines) if line.strip() == marker or line.startswith(marker + ' ') ]
    if len(positions) != 1:
        raise ValueError('Expected one command/array anchor: ' + role)
    anchor = positions[0]
    new_env = []
    for key, value in profile['env'].items():
        matches = [i for i, line in enumerate(lines) if re.match(r'^export\s+' + re.escape(key) + r'=', line)]
        if len(matches) > 1:
            raise ValueError('Duplicate environment assignment: ' + key)
        if re.search(r'^\s*unset\s+.*\b' + re.escape(key) + r'\b', script, re.M):
            raise ValueError('unset conflicts with ' + key)
        rendered = 'export ' + key + '=' + shlex.quote(value) + '\n'
        if matches:
            if matches[0] >= anchor:
                raise ValueError('Assignment after launch anchor: ' + key)
            lines[matches[0]] = rendered
        else:
            new_env.append(rendered)
    # Target command span is explicit; never rewrite unrelated shell text.
    end = anchor + 1
    if role == 'prefill':
        while end < len(lines) and lines[end].strip() != ')':
            end += 1
    else:
        while end < len(lines) and lines[end - 1].rstrip().endswith('\\'):
            end += 1
    if end >= len(lines):
        raise ValueError('Unterminated launch structure')
    cli_add = []
    for key, value in profile['cli'].items():
        flag = '--' + key
        matches = [i for i in range(anchor + 1, end) if re.match(r'^\s*' + re.escape(flag) + r'(?:\s|=|$)', lines[i])]
        if len(matches) > 1:
            raise ValueError('Duplicate CLI argument: ' + flag)
        # Explicit =true matches the Mooncake/SGLang boolean CLI convention here.
        cli_token = flag if role == 'prefill' and value.lower() == 'true' else flag + '=' + shlex.quote(value)
        rendered = '  ' + cli_token + ('\n' if role == 'prefill' else ' \\\n')
        if matches:
            old = lines[matches[0]].strip()
            if role != 'prefill' and not old.endswith('\\'):
                raise ValueError('Refuse terminal-line argument replacement')
            lines[matches[0]] = rendered
        else:
            cli_add.append(rendered)
    # Insert CLI before the array close or before the first existing command argument.
    insert_cli = end if role == 'prefill' else anchor + 1
    lines[insert_cli:insert_cli] = ['  # L4/DFS CLI\n'] + cli_add if role == 'prefill' else cli_add
    lines[anchor:anchor] = [BEGIN + '\n'] + new_env + ['# ==================== L4/DFS环境结束 ====================\n']
    return ''.join(lines)

def generate(source, profile_path, output, dfs_root=None):
    raw = source.read_bytes(); profile_raw = profile_path.read_bytes()
    baseline = extract(raw.decode('utf-8-sig'))
    profile = load_profile(profile_path, dfs_root)
    output.mkdir(parents=True, exist_ok=True)
    manifest = {'adapter': 'spark300b-cookbook-v1', 'source_sha256': sha(raw),
                'l4_source_sha256': sha(profile_raw), 'status': 'PREVIEW_NOT_DEPLOYMENT_VALIDATED',
                'warnings': ['DFS root is unresolved' if not dfs_root else 'DFS root supplied; access/capacity not verified',
                 'Master/Store require external LOG_DIR', 'Router addresses differ from baseline P/D addresses',
                 'Choose ONE decode topology; both alternatives are included for review',
                 'MOONCAKE_EXT_DIR temporary package path intentionally excluded',
                 'Runtime package CLI compatibility and optional metrics not verified',
                 'No services launched, no cache cleanup performed'], 'files': {}}
    for role, original in baseline.items():
        result = adapt(original, role, profile.get(role, {}))
        b = result.encode('utf-8')
        (output / (role + '.sh')).write_bytes(b)
        diff = ''.join(difflib.unified_diff(original.splitlines(True), result.splitlines(True),
                        fromfile='baseline/' + role + '.sh', tofile='generated/' + role + '.sh'))
        (output / (role + '.diff')).write_bytes(diff.encode('utf-8'))
        manifest['files'][role] = {'baseline_sha256': sha(original.encode()), 'generated_sha256': sha(b),
                                   'changed': original != result}
    (output / 'manifest.json').write_bytes((json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode())
    return manifest

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=pathlib.Path, default=ROOT / 'baseline/cookbook.md')
    p.add_argument('--profile', type=pathlib.Path, default=ROOT / 'profiles/L4_source.conf')
    p.add_argument('--output', type=pathlib.Path, default=ROOT / 'output/300b_preview')
    p.add_argument('--dfs-root', default=None)
    args = p.parse_args()
    print(json.dumps(generate(args.source, args.profile, args.output, args.dfs_root), ensure_ascii=False, indent=2))
