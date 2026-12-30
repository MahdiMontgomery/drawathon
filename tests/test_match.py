import harness  # builds the game into a temporary folder and runs this test from there
import json,os
from pathlib import Path
os.environ.pop('TABLE',None)
os.environ['HOST_KEY']='a'*48
ns={}
exec(json.loads(Path('Drawathon.json').read_text())['Resources']['Game']['Properties']['Code']['ZipFile'],ns)
ns["AI_ENABLED"]=True
clock=100000
ns['now_ms']=lambda:clock
def api(at=None,**body):
 response=ns['handler']({'requestContext':{'timeEpoch':clock if at is None else at,'http':{'method':'POST'}},'headers':{'x-game':'1'},'body':json.dumps(body)},None)
 if response['statusCode']==403:return None
 return json.loads(response['body'])
assert api(op='create',token='wrong')==None
h=api(op='create',token=os.environ['HOST_KEY'])
g=dict(id=h['id'],token=api(**h,op='poll')['guest'])
assert api(id=h['id'],token='bad',op='poll')==None
assert api(**g,op='join')['joined']
def step(p=0,op='poll',value=None):
 return api(**[h,g][p],op=op,nonce=nonce,value=value)
categories=ns['categories']
assert len(categories)==250 and all(len(c.split('|'))==11 for c in categories)
assert len(set(w for c in categories for w in c.split('|')[1:]))==2500
nonce=''
import random,re
for i in range(250):
 for j in range(10):
  for _ in range(6):
   cat,opts,k,word=ns['choices'](categories,ns['words'],i,j)
   assert opts[k]==categories[i].split('|')[j+1]
   assert word[0].lower() in opts[k].lower() and word[1] in opts[k]
   for idx in [0,1]:
    assert len({re.split('(?=[ก-๙])',o,maxsplit=1)[idx].strip().lower() for o in opts})==10,(i,j,opts)
print('2500 bilingual answers and vocabulary checked')
calls=[]
def score(ink,keyword):
 calls.append(keyword)
 if len(calls)==1:raise ValueError()
 return 9
ns.update(AI_ENABLED=True,judge=score,produce=lambda *a:{},live=lambda *a:['Looks wobbly'],typhoon=lambda *a:['วาดอะไรเนี่ย'])
nonce=api(**h,op='poll')['r']['nonce']
expected={}
for match in range(2):
 assert not any(step(0,'ready')['ready'])
 assert step(0,'vote',8)['r']['mine'] is None
 assert step(0,'vote',6)['r']['mine']==6
 assert step(0,'vote',1)['r']['mine']==6
 assert 'votes' not in step(1)['r'] and step(1)['r']['mine'] is None
 assert step(1,'vote',6)['r']['winner']==6
 for i in range(8):
  p=i%2;q=1-p
  step(0,'ready');step(1,'ready')
  a=step(p);r=a['r'];nonce=r['nonce'];key=r['key']
  if p in expected:assert r['prompt']==expected.pop(p)
  assert 'key' not in step(q)['r']
  assert step(q,'pick',key)['r']['locked']==None
  ev=[[0,0,1],[50,10,10],[100,700,700],[150,-1,0],[200,-2,0],[220,0,3],[250,100,100],[300,800,800]]
  for _ in range(2):assert api(**[h,g][p],op='ink',nonce=nonce,start=0,value=ev)['r']['count']==8
  clock+=6000
  if i:
   assert step(q,'comment',1)['lines']
   assert not step(q,'comment',1)
  step(q,'shown',dict(t=6000,text='มุกแมว' if q else 'Cat joke'))
  step(q,'laugh',0)
  clock+=14000
  version=step(p)['v']
  if i:
   assert step(q,'pick',key)['r']['locked']==key
   assert step(q,'pick',(key+1)%10)['r']['locked']==key
  a=step(p)
  assert a['v']==version and 'locked' not in a['r'] and 'guess' not in a['r']
  clock+=25000
  assert step()['r']['phase']=='prep'
  x=step(q)['r']
  assert x['phase']=='replay' and x['events']==ev and 'key' not in x
  clock+=7500
  assert step(p,'laugh',0)['r']['lines'][0]['likes']==[True,True]
  assert step(p,'rate',2)['r']['phase']=='replay'
  clock+=4000
  assert step()['r']['phase']=='rating'
  step(0,'rate',i)
  assert step(1)['r']['ratings']==[None,None]
  assert not any(step(0,'ready')['ready'])
  assert step(1,'rate',4)['r']['ratings']==[None,4]
  x=step()
  if x['r']['phase']=='failed':
   step(0,'retry');x=step()
  assert x['r']['ratings']==[i,4] and x['r']['aiScore']==9
  clock+=1100
  x=api(**h,op='poll',v=x['v'])
  assert x['r']['verdict']
  clock+=2600
  x=step(q)
  if i:
   assert len(x['r']['offers'])==3
   expected[p]=x['r']['offers'][1]
   x=step(q,'category',1)
  if i==7:
   x=step()
   print(x["r"]["phase"],x.get("best"),len(x["gallery"]))
   assert len(x['gallery'])==8 and x['best']==[4,3]
   assert x['score']==[64,68]
   assert x['gallery'][0]['caption'][1]=='มุกแมว'
   nonce=x['r']['nonce']
   hst=step(1,'history')
   assert hst==step(0,'history') and step(1)['record']==x['record']
   assert len(hst['matches'])==match+1
   assert step(1,'entry',hst['matches'][0])['card']['total']==13
assert not step(1,'remove',hst['matches'][0])
assert step(0,'remove',hst['matches'][0])['ok']
assert step(0,'history')==step(1,'history')
assert not step(1,'forget')
print('Two full matches, replay, privacy, scores, judge recovery, category carryover and history passed')
for value in (-1,11,True,2.5,'8'):
 try:ns['parse_score']({'output':{'message':{'content':[{'toolUse':{'name':'score','input':{'points':value}}}]}}})
 except ValueError:pass
 else:raise AssertionError('Invalid AI score accepted')
# Test budget and privacy with the deployed model wrappers, without network calls.
import studio
prompts=[]
def sample(system,data,ink=None,*a,**kw):
 prompts.append((system,data))
 if 'fields' not in kw:return 'Wobbly!'
 if 'memory' in kw['fields']:return dict(memory=['A'*1200,'ก'*900])
 if 'replay' in kw['fields']:return dict(replay=['ชักจะวุ่นแล้วนะ'],reveal=['Oh wow.','อ้าวเหรอ'])
 return dict(verdict=['Sharp judge!','กรรมการโหดจัง'])
studio.model=sample
studio.live([],0,(0,1,8,[]),1,[])
assert 'keyword' not in prompts[0][1] and not prompts[0][1]['memory']
drawing=dict(key=0,opts=['Donut โดนัท'],lead=1,ink=[],correct=True,ratings=[0,3],aiScore=10,lines=[dict(text=['Wobbly!',''],beat='shape',cue=8,t=9000,voice=1,heat=1)])
studio.prepare(drawing,2,True)
assert drawing['lines'][0]['text']==['Wobbly!','ชักจะวุ่นแล้วนะ']
assert 'Wobbly!' not in str(prompts[-1]) and 'Donut' in str(prompts[-1])
assert 'Jasper gave 0' in studio.verdict(drawing,True)[0]
assert all(len(x.encode())<=480 for x in studio.summarize({'lore':['',''],'counts':[0,0,0]},[]))
assert len(prompts)==4
print('Blind commentary, native sibling generation, structured verdict and capped lore passed')
for a in range(11):
 for b in range(11):
  for c in range(11):
   result=studio.verdict(dict(ratings=[a,b],aiScore=c,lead=0),True)
   for line in result:
    digits=set(map(int,re.findall('[0-9]+',line)))
    assert digits and digits<={a,b,c}
    if c-min(a,b)>=4:assert {min(a,b),c}<=digits
print('All 1,331 score combinations covered with off-topic model output')
