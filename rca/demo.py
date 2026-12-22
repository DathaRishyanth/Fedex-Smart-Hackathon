"""One-command local demo. Independent simulator writes only a fresh temp database."""
import argparse, tempfile, threading, webbrowser
from pathlib import Path
from .platform import generate, SCENARIOS
from .dashboard import serve

def main():
    p=argparse.ArgumentParser(); p.add_argument('--scenario',choices=SCENARIOS,default='schema'); p.add_argument('--seed',type=int,default=7); p.add_argument('--port',type=int,default=8000); p.add_argument('--no-browser',action='store_true'); a=p.parse_args()
    with tempfile.TemporaryDirectory(prefix='signaltrace-') as d:
        db=Path(d)/'demo.sqlite'
        t=threading.Thread(target=generate,args=(db,a.scenario,a.seed,True,.8,16),daemon=True); t.start()
        if not a.no_browser: threading.Timer(.8,lambda:webbrowser.open(f'http://127.0.0.1:{a.port}')).start()
        try: serve(db,a.port)
        except KeyboardInterrupt: pass
        finally: t.join()
if __name__=='__main__': main()
