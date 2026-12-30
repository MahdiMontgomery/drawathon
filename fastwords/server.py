"""Fast Words: a throwaway test of typed guessing for Drawathon.
One permanent room and two secret links. No AI. Runs as a Lambda or locally.
The live Drawathon game does not import or depend on anything in this folder."""
import json,os,re,time,random,secrets,unicodedata
from pathlib import Path

db=None
memory={}
if os.getenv('TABLE'):
 import boto3
 db=boto3.resource('dynamodb').Table(os.environ['TABLE'])

def load(name):
 if 'FILES' in globals():return FILES[name]
 return Path(__file__).with_name(name).read_text()

MODES=['keys','tiles','buttons']
ROUND_MS=45000
LEAD_MS=3000
def now_ms():return time.time_ns()//1000000

# words.txt: "# English pack|Thai pack", then "english;alias|thai;alias|romanization|thai-sound".
# The first entry of each list is the one shown. Language 0 is English (Jasper), 1 is Thai (Praew).
WORDS=[];PACKS=[]
for line in load('words.txt').strip().splitlines():
 if line.startswith('# '):PACKS.append(line[2:].split('|'));continue
 en,th,roman,sound=line.split('|')
 WORDS.append(dict(pack=len(PACKS)-1,t=[en.split(';'),th.split(';')],roman=roman,sound=sound))

def norm(s):
 return re.sub("[\\s\\-_'’‘.,!?/ๆฯ\u200b-\u200d]",'',unicodedata.normalize('NFC',s).casefold())

KNOWN=[{},{}]
for i,w in enumerate(WORDS):
 for l in (0,1):
  for a in w['t'][l]:KNOWN[l].setdefault(norm(a),set()).add(i)

def dist(a,b,cap=4):
 # Edit distance where swapping two neighbouring letters counts as one slip.
 if abs(len(a)-len(b))>=cap:return cap
 prev2=None;prev=list(range(len(b)+1))
 for i,ca in enumerate(a,1):
  cur=[i]+[0]*len(b)
  for j,cb in enumerate(b,1):
   cur[j]=min(prev[j]+1,cur[j-1]+1,prev[j-1]+(ca!=cb))
   if prev2 and j>1 and ca==b[j-2] and a[i-2]==cb:cur[j]=min(cur[j],prev2[j-2]+1)
  prev2,prev=prev,cur
 return min(prev[-1],cap)

def slack(n,l):
 # Typos forgiven by length. Thai counts code points, so it needs longer words for the same slack.
 a,b=((5,9),(6,11))[l]
 return 0 if n<a else 1 if n<b else 2

def judge(i,l,text):
 g=norm(text)
 if not g:return 'no'
 if i in KNOWN[l].get(g,()):return 'yes'
 if g in KNOWN[l]:return 'no'  # a real word from the deck is never forgiven as a typo of another
 best=9
 for a in WORDS[i]['t'][l]:
  a=norm(a);d=dist(g,a);ok=slack(len(a),l)
  if d<=ok:return 'yes'
  if l==0 and len(a)<5 and (g==a+'s' or a==g+'s'):return 'yes'
  best=min(best,d-ok)
 return 'close' if best<=1 else 'no'

# A Thai tile is one consonant with the vowels and marks written on it, so no tile is a bare mark.
TH_TILE=re.compile('[เแโใไ]?[ก-ฮ][\u0e31\u0e34-\u0e3a\u0e47-\u0e4e]*ำ?|\\S')
def parts(s):return s.replace('-',' ').split()
def tiles(s,l):
 out=[]
 for w in parts(s):out+=TH_TILE.findall(w) if l else list(w.upper())
 return out
def shape(s,l):return [len(TH_TILE.findall(w)) if l else len(w) for w in parts(s)]
ALL_TILES=[sorted({t for w in WORDS for t in tiles(w['t'][l][0],l)}) for l in (0,1)]

def fresh():
 return dict(v=0,score=0,n=0,pref='rotate',ready=[False,False],bag=[],stats={m:[0,0,0] for m in MODES},r=dict(phase='lobby'))

def read_room():
 if db:
  item=db.get_item(Key={'id':'room'},ConsistentRead=True).get('Item')
  return json.loads(item['data']) if item else fresh()
 return json.loads(memory['room']) if 'room' in memory else fresh()

def save_room(s):
 old=s['v'];s['v']=old+1
 data=json.dumps(s,ensure_ascii=False,separators=(',',':'))
 if db:
  args={'ConditionExpression':'attribute_not_exists(id)'} if not old else {'ConditionExpression':'v = :v','ExpressionAttributeValues':{':v':old}}
  try:db.put_item(Item=dict(id='room',v=s['v'],data=data),**args)
  except db.meta.client.exceptions.ConditionalCheckFailedException:return False
 else:
  if 'room' in memory and json.loads(memory['room'])['v']!=old:return False
  memory['room']=data
 return True

# The drawing lives in its own item so the artist's strokes never collide with the guesser's guesses.
def ink_reset(rid):
 if db:db.put_item(Item=dict(id='ink',rid=rid,pts=[]))
 else:memory['ink']=dict(rid=rid,pts=[])

def ink_read(rid):
 item=db.get_item(Key={'id':'ink'},ConsistentRead=True).get('Item') if db else memory.get('ink')
 if not item or item['rid']!=rid:return []
 return [int(x) for x in item['pts']]

def ink_append(rid,start,pts):
 if db:
  try:db.update_item(Key={'id':'ink'},UpdateExpression='SET pts = list_append(pts, :p)',ConditionExpression='rid = :r AND size(pts) = :n',
                     ExpressionAttributeValues={':p':pts,':r':rid,':n':start})
  except db.meta.client.exceptions.ConditionalCheckFailedException:return False
  return True
 item=memory.get('ink')
 if not item or item['rid']!=rid or len(item['pts'])!=start:return False
 item['pts'].extend(pts)
 return True

def new_round(s):
 n=s['n'];lead=n%2;g=1-lead
 if not s['bag']:s['bag']=random.sample(range(len(WORDS)),len(WORDS))
 i=s['bag'].pop();w=WORDS[i]
 # "rotate" gives each input two rounds in a row, so both players guess with it once.
 mode=s['pref'] if s['pref'] in MODES else MODES[(n//2)%3]
 start=now_ms()+LEAD_MS
 r=dict(id=secrets.token_hex(6),phase='draw',lead=lead,word=i,mode=mode,start=start,deadline=start+ROUND_MS,guesses=[])
 answer=w['t'][g][0]
 if mode=='tiles':
  pool=tiles(answer,g)
  extra=[t for t in ALL_TILES[g] if t not in pool]
  pool+=random.sample(extra,min(4,len(extra)))
  random.shuffle(pool);r['tiles']=pool
 if mode=='buttons':
  others=[x['t'][g][0] for j,x in enumerate(WORDS) if x['pack']==w['pack'] and j!=i]
  opts=random.sample(others,11)+[answer]
  random.shuffle(opts);r['opts']=opts
 s['r']=r;s['ready']=[False,False]
 ink_reset(r['id'])

def points(ms):return 10+round(90*max(0,ROUND_MS-ms)/ROUND_MS)

def finish(s,by,ms):
 r=s['r'];solved=by!='timeout'
 pts=points(ms) if solved else 0
 r.update(phase='reveal',end=dict(by=by,ms=ms,pts=pts))
 st=s['stats'][r['mode']];st[0]+=1;st[1]+=int(solved);st[2]+=ms if solved else 0
 s['score']+=pts;s['n']+=1;s['ready']=[False,False]

def act(s,p,b):
 op=b.get('op');r=s['r'];phase=r['phase'];v=b.get('value')
 if op=='ready' and phase!='draw' and not s['ready'][p]:
  s['ready'][p]=True
  if all(s['ready']):new_round(s)
  return True
 if op=='pref' and phase!='draw' and v in MODES+['rotate']:
  s['pref']=v;return True
 if op=='reset' and phase!='draw':
  s.update(score=0,n=0,stats={m:[0,0,0] for m in MODES});return True
 if phase=='lobby' or b.get('rid')!=r['id']:return False
 lead=r['lead'];g=1-lead;t=now_ms()-r['start'];guesses=r['guesses']
 if op=='guess' and phase=='draw' and p==g and t>=0 and type(v)==str and 0<len(v)<=48 and len(guesses)<80:
  if r['mode']=='buttons' and guesses and t-guesses[-1]['t']<1400:return False
  verdict=judge(r['word'],g,v)
  entry=dict(t=t,x=v.strip(),r=verdict)
  hit=KNOWN[g].get(norm(v))
  if hit and verdict!='yes':entry['k']=WORDS[min(hit)]['t'][lead][0]  # what it means, for the artist
  guesses.append(entry)
  if verdict=='yes':finish(s,'guess',t)
  return True
 if op=='counts' and p==lead and type(v)==int and 0<=v<len(guesses) and guesses[v]['r']!='yes':
  # The artist can overrule the matcher: during the round, or afterwards if time ran out.
  if phase=='draw':
   guesses[v]['r']='yes';finish(s,'counts',guesses[v]['t']);return True
  if phase=='reveal' and r['end']['by']=='timeout':
   ms=guesses[v]['t'];pts=points(ms);guesses[v]['r']='yes'
   r['end']=dict(by='counts',ms=ms,pts=pts)
   st=s['stats'][r['mode']];st[1]+=1;st[2]+=ms;s['score']+=pts
   return True
 return False

def tick(s):
 r=s['r']
 if r['phase']=='draw' and now_ms()>=r['deadline']:
  finish(s,'timeout',ROUND_MS);return True
 return False

def view(s,p,b):
 r=s['r']
 out=dict(p=p,now=now_ms(),score=s['score'],n=s['n'],pref=s['pref'],ready=s['ready'],stats=s['stats'],phase=r['phase'])
 if r['phase']=='lobby':return out
 lead=r['lead'];g=1-lead;w=WORDS[r['word']]
 pts=ink_read(r['id']);since=b.get('since')
 if b.get('rid')!=r['id'] or type(since)!=int or not 0<=since<=len(pts):since=0
 out.update(rid=r['id'],lead=lead,mode=r['mode'],start=r['start'],deadline=r['deadline'],ink=pts[since:],at=since,guesses=r['guesses'])
 if r['phase']=='draw':
  # Each player sees only their own language, and the guesser never receives the answer itself.
  if p==lead:out['word']=w['t'][p][0]
  else:
   out['shape']=shape(w['t'][g][0],g)
   for k in ('tiles','opts'):
    if k in r:out[k]=r[k]
 else:
  out.update(answer=[w['t'][0][0],w['t'][1][0]],roman=w['roman'],sound=w['sound'],end=r['end'],pack=PACKS[w['pack']])
 return out

KEYS=[os.environ.get('KEY_A') or secrets.token_hex(16),os.environ.get('KEY_B') or secrets.token_hex(16)]

def run(b):
 p=KEYS.index(b['token']);op=b.get('op','poll')
 if op=='ink':
  s=read_room();r=s['r'];pts=b.get('pts');start=b.get('start')
  ok=(r['phase']=='draw' and p==r['lead'] and b.get('rid')==r['id'] and type(pts)==list and type(start)==int
      and 0<len(pts)<=2000 and len(pts)%2==0 and 0<=start and start+len(pts)<=12000
      and r['start']-300<=now_ms()<r['deadline']+500 and all(type(n)==int and -2<=n<=1000 for n in pts))
  if ok:ok=ink_append(r['id'],start,pts)
  return dict(ok=ok,len=start+len(pts) if ok else len(ink_read(r.get('id',''))))
 for _ in range(8):
  s=read_room()
  changed=tick(s)
  if op!='poll':changed=act(s,p,b) or changed
  if not changed or save_room(s):return view(s,p,b)
 raise RuntimeError('room busy')

PAGE=load('page.html')
def handler(event,context):
 method=event['requestContext']['http']['method']
 headers={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff',
          'Content-Security-Policy':"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"}
 if method=='GET':return dict(statusCode=200,headers={**headers,'Content-Type':'text/html; charset=utf-8'},body=PAGE)
 try:
  if method!='POST' or event['headers'].get('x-game')!='1' or len(event['body'])>60000:raise ValueError()
  body=json.loads(event['body'])
  if not isinstance(body,dict) or not isinstance(body.get('token'),str):raise ValueError()
  result=run(body);status=200
 except (KeyError,ValueError,TypeError,IndexError):result={};status=403
 return dict(statusCode=status,headers={**headers,'Content-Type':'application/json'},body=json.dumps(result,ensure_ascii=False))
