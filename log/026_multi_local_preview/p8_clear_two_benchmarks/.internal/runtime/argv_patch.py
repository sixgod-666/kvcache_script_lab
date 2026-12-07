"""Literal argv patch utility; stdout is NUL-delimited, never Shell code."""
import json
import sys

def patch(argv, changes):
    result=list(argv)
    for key,value in changes.items():
        flag='--'+key
        hits=[i for i,x in enumerate(result) if x==flag or x.startswith(flag+'=')]
        if len(hits)>1:raise ValueError('Duplicate argument '+flag)
        tokens=[] if value is None else [flag] if value is True else [flag+'='+str(value[0]),*value[1:]] if isinstance(value,list) else [flag+'='+str(value)]
        if hits:
            i=hits[0];end=i+1
            while end<len(result) and not result[end].startswith('--'):end+=1
            result[i:end]=tokens
        else:result.extend(tokens)
    return result

if __name__=='__main__':
    changes=json.load(open(sys.argv[1],encoding='utf-8'))
    args=sys.argv[2:]
    if args[:1]==['--']:args=args[1:]
    result=patch(args,changes)
    sys.stdout.buffer.write(b''.join(x.encode()+b'\0' for x in result))
