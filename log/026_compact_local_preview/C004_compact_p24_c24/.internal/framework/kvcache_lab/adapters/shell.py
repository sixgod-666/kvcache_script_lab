"""Finite shell adapter, not a general-purpose shell parser."""
import re
import shlex
MAPPING = {
 'master': ('mooncake_master_global', 'mooncake_master', 'exec mooncake_master'),
 'store': ('mooncake_client_global', 'mooncake_client', 'exec env -u MC_FORCE_TCP -u LD_PRELOAD mooncake_client'),
 'prefill': ('global_prefill_common', 'sglang_prefill', 'SERVER_ARGS=('),
}
BEGIN = '# ==================== L4/DFS专属参数 ===================='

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

