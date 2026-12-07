"""CLI: generate is offline; run/bench execute only with --execute."""
import argparse
import json
import pathlib
import sys
if __package__ in (None,''):
    sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from kvcache_lab.catalog import ROOT,read_json
from kvcache_lab.generation import generate

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for name in ['generate','run','bench']:
        p=sub.add_parser(name)
        p.add_argument('--config','--experiment',dest='config',type=pathlib.Path,required=True,help='Absolute or project-root-relative input')
        p.add_argument('--output-dir','--output',dest='output',type=pathlib.Path,help='Custom new/empty directory, relative to cwd')
        p.add_argument('--script-mode', choices=['inline','env-package'], default='inline')
        if name!='generate':p.add_argument('--execute',action='store_true',help='Actually launch local-host processes; omit to generate plan only')
    p=sub.add_parser('batch')
    p.add_argument('--config',type=pathlib.Path,required=True)
    p.add_argument('--output-dir',dest='output',type=pathlib.Path,required=True)
    p.add_argument('--execute',action='store_true')
    p.add_argument('--controller',help='Controller host IP, required for actual distributed execution')
    p.add_argument('--container',help='Verified same-name target container on each host')
    p=sub.add_parser('compact-batch',help='Public config references and executable compact packages')
    p.add_argument('--config',type=pathlib.Path,required=True)
    p.add_argument('--state-dir',type=pathlib.Path,required=True)
    p.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.command=='compact-batch':
        from kvcache_lab.compact import prepare,execute
        report=prepare(ROOT/args.config,args.state_dir)
        if args.execute:report=execute(args.state_dir)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return 0 if report['status'] in ['prepared','completed'] else 2
    if args.command=='batch':
        from kvcache_lab.batch import prepare as prepare_batch, execute as execute_batch
        report=prepare_batch(ROOT/args.config,args.output)
        if args.execute:
            if not args.controller or not args.container:parser.error('batch --execute requires controller/container')
            from kvcache_lab.distributed import Backend
            backend=Backend(args.controller,args.container,args.output,'/mnt/DFS_test4/yb_space/dfs_300B_14' if report['policy']['cache']=='clear' else None)
            report=execute_batch(args.output,backend)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return 0 if report['status'] in ['prepared','completed'] else 2
    if args.output is None:
        import datetime
        args.output=ROOT/'log'/datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    config=ROOT/args.config
    from kvcache_lab.workflow import prepare,execute
    if args.script_mode == 'env-package':
        if args.command != 'generate':
            parser.error('env-package currently supports generate only; execution/restart integration pending')
        from kvcache_lab.env_package import generate as generate_package
        report = generate_package(config,args.output)
    elif 'test' in read_json(config):
        report=prepare(config,args.output)
        if args.command!='generate' and args.execute:
            report=execute(report,args.output,args.command)
            if report['status']!='completed':
                print(json.dumps(report,ensure_ascii=False,indent=2));return 2
    else:
        if args.command!='generate':parser.error('run/bench requires test configuration')
        report=generate(config,args.output)
    print(json.dumps({'output_dir':str(args.output.resolve()),'report':report},ensure_ascii=False,indent=2))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
