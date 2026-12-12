"""CLI: python -m fvb.render examples/bank_loan.json out.mp4 [--engine pil|remotion|hyperframes]"""
import json, sys, time
from .backends import render, parse_engine
if __name__ == '__main__':
    args = sys.argv[1:]; engine = None
    if '--engine' in args:
        i = args.index('--engine'); engine = args[i+1] if i+1 < len(args) else sys.exit('--engine needs a value'); del args[i:i+2]
    if len(args) != 2: sys.exit('usage: python -m fvb.render spec.json out.mp4 [--engine pil|remotion|hyperframes]')
    t0 = time.time(); render(json.load(open(args[0])), args[1], engine, progress=lambda f: print(f'\r{f*100:5.1f}%', end='', flush=True))
    print(f'\ndone in {time.time()-t0:.0f}s -> {args[1]}')
