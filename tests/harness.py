"""Sets a test up the way the deployed function runs. Import it before anything from the game.

The function sees its modules and data as one flat set of names, so this builds the game
into a temporary folder laid out that way, puts the CloudFormation template beside it as
Drawathon.json, and makes that folder the working directory and the first place Python
looks for modules. Tests always use the repository as committed: stand-in names and
nothing private, whatever is on the machine running them.
"""
import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = Path(tempfile.mkdtemp(prefix='drawathon-test-'))
atexit.register(shutil.rmtree, RUNTIME, ignore_errors=True)

os.environ['DRAWATHON_PRIVATE'] = str(RUNTIME / 'no-private-files')
sys.path.insert(0, str(ROOT / 'scripts'))
import build  # noqa: E402  (the line above has to run first)

build.stage(RUNTIME)
build.write_template(RUNTIME / 'Drawathon.json')
os.chdir(RUNTIME)
sys.path.insert(0, str(RUNTIME))
