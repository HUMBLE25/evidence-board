"""Create a fresh demo, never edit the bundled originals."""
import argparse
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

home=Path(__file__).resolve().parents[1]


def prepare(mode, parent):
    work=Path(tempfile.mkdtemp(prefix="evidence-",dir=parent))
    demo=home/"examples"/("permissions" if mode=="permissions" else "research")
    project=work/"project"
    project.mkdir()
    shutil.copyfile(demo/"plan.json",project/"plan.json")
    options=[]
    if mode=="permissions":
        src=work/"average.py"
        shutil.copyfile(demo/"average.py",src)
        plan=json.loads((demo/"plan.json").read_text("utf-8-sig"))
        grants={t["id"]:dict(mode=t["permission"],owner=t["owner"],
                files=[] if t["permission"]=="web" else [str(src)]) for t in plan["tasks"]}
        target=work/"grants.json"
        target.write_text(json.dumps(grants,ensure_ascii=False,indent=2),"utf8")
        options=["--grants",str(target)]
    if mode!="preview":
        options+=["--agents","--auto"]
    return project,options


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["preview","research","permissions"],nargs="?",default="preview")
    parser.add_argument("--port",type=int,default=8765)
    args=parser.parse_args()
    project,options=prepare(args.mode,Path.home())
    print("Project:",project,flush=True)
    try:
        sys.exit(subprocess.call([sys.executable,"-X","utf8","-B",str(home/"scripts/board.py"),
                                  str(project),"--serve",str(args.port),*options]))
    except KeyboardInterrupt:
        pass
