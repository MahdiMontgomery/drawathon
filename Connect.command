#!/usr/bin/env python3
"""Optional key setup. Kept separate from the live game and its browser."""
import getpass,json,subprocess,os,sys,shutil
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,os.getcwd())
from providers import LANGFUSE_HOSTS
def secret(label):
 value=getpass.getpass(label+' (hidden) ').strip()
 if not value:sys.exit('No changes made.')
 return value

def store(name,value):
 result=subprocess.run(['aws','ssm','put-parameter','--region','us-east-1','--name','/drawathon/'+name,
    '--type','SecureString','--value','file:///dev/stdin','--no-cli-pager'],input=value.encode(),capture_output=True)
 if result.returncode:sys.exit('Could not save parameter. Existing parameters are never overwritten. Check AWS access and parameter names.')
 print('Saved in AWS. Allow three minutes for the game to pick it up.')

print('1   Gemini vision for selected English jokes (sends sketch images)')
print('2   Langfuse reaction metrics and optional Codex MCP setup (no sketches)')
print('3   Start Codex with an already configured Langfuse connection')
choice=input('Choose 1, 2 or 3. Anything else exits. ').strip()
if choice=='1':
 store('gemini',secret('Google AI Studio key'))
elif choice=='2':
 region=input('Project region (us, eu or jp) ').strip().lower()
 if region not in ('eu','us','jp'):sys.exit('Unknown region.')
 host=LANGFUSE_HOSTS[['eu','us','jp'].index(region)]
 cfg=dict(host=host,public=secret('Langfuse project public key'),secret=secret('Langfuse project secret key'))
 store('langfuse',json.dumps(cfg))
 if input('Register the official Langfuse MCP server for this project in Codex? [y/N] ').lower()=='y':
  subprocess.run(['codex','mcp','add','drawathon-langfuse','--url',host+'/api/public/mcp',
                  '--bearer-token-env-var','DRAWATHON_LANGFUSE_TOKEN'],check=True)
  print('Choose 3 next time to start Codex with this connection.')
elif choice=='3':
 path=shutil.which('codex')
 if not path:sys.exit('Codex CLI unavailable.')
 result=subprocess.run(['aws','ssm','get-parameter','--name','/drawathon/langfuse','--with-decryption','--region','us-east-1',
   '--query','Parameter.Value','--output','text'],capture_output=True)
 if result.returncode:sys.exit('No accessible Langfuse configuration.')
 cfg=json.loads(result.stdout)
 os.environ['DRAWATHON_LANGFUSE_TOKEN']=cfg['secret']
 os.execv(path,[path])
