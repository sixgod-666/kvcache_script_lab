"""Explicit six-block Spark300B cookbook importer."""
import re
ROLES=['master', 'store', 'prefill', 'decode_2node', 'decode_4node', 'router']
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

