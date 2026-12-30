"""Checks for the Fast Words test. Run: python3 experiments/fastwords/test.py"""
import json,os,re
os.environ.pop('TABLE',None)
os.environ['KEY_A']='a'*32;os.environ['KEY_B']='b'*32
import server as g

# The deck: 150 short prompts in ten packs of fifteen.
assert len(g.WORDS)==150 and len(g.PACKS)==10
for l in (0,1):assert len({w['t'][l][0] for w in g.WORDS})==150
for i,w in enumerate(g.WORDS):
 en,th=w['t'][0][0],w['t'][1][0]
 assert sum(1 for x in g.WORDS if x['pack']==w['pack'])==15
 assert 1<=len(en.split())<=3 and not re.search('[ก-๙]',en),en
 assert re.match('[ก-๙]',th) and ' ' not in th,th
 assert w['roman'] and w['sound'] and ' ' not in w['roman']+w['sound'],en
 for l,word in ((0,en),(1,th)):
  t=g.tiles(word,l)
  assert sum(g.shape(word,l))==len(t) and g.norm(''.join(t))==g.norm(word),word
  assert all(re.match('[A-Zก-ฮเแโใไะาๅ]',x) for x in t),(word,t)  # no tile is a bare vowel mark or tone mark
 # Every listed answer is accepted for its own word, and no other word's answer is.
 for l in (0,1):
  for a in w['t'][l]:assert g.judge(i,l,a)=='yes',a
  for form,owners in g.KNOWN[l].items():
   if i not in owners:assert g.judge(i,l,form)!='yes',(en,form)
print('150 prompts, tiles and accept-lists checked')

word=lambda en:next(i for i,w in enumerate(g.WORDS) if w['t'][0][0]==en)
for en,text,want in [('durian','Durain','yes'),('durian','durians','yes'),('watermelon','watermellon','yes'),('toilet paper','toiletpaper','yes'),
  ('tuk-tuk','Tuk Tuk','yes'),('butt','but','close'),('butt','butts','yes'),('fart','cart','close'),('crab','lobster','no'),('toilet','toilet paper','no'),('pillow','body pillow','no')]:
 assert g.judge(word(en),0,text)==want,(en,text,g.judge(word(en),0,text))
for en,text,want in [('durian','ทุเรยน','yes'),('bra','เสือใน','yes'),('fart','ตต','close'),('butt','ตูด','yes'),('ghost','ผ','close'),('crab','กุ้ง','no'),
  ('mosquito','ยุง ','yes'),('lottery ticket','หวย','yes'),('pillow','หมอนข้าง','no')]:
 assert g.judge(word(en),1,text)==want,(en,text,g.judge(word(en),1,text))
print('Typos forgiven by length, known words never forgiven')

clock=[1000000]
g.now_ms=lambda:clock[0]
KEY=['a'*32,'b'*32]
def call(p,method='POST',**body):
 event={'requestContext':{'http':{'method':method}},'headers':{'x-game':'1'},'body':json.dumps({'token':KEY[p],**body})}
 r=g.handler(event,None)
 return json.loads(r['body']) if r['statusCode']==200 and method=='POST' else r['statusCode']
assert g.handler({'requestContext':{'http':{'method':'GET'}},'headers':{}},None)['statusCode']==200
assert g.handler({'requestContext':{'http':{'method':'POST'}},'headers':{'x-game':'1'},'body':json.dumps({'token':'nope'})},None)['statusCode']==403

def start(mode):
 call(0,op='pref',value=mode)
 call(0,op='ready');v=call(1,op='ready')
 assert v['phase']=='draw' and v['mode']==mode
 return v
def answer(v,lang):return g.WORDS[g.read_room()['r']['word']]['t'][lang][0]

assert call(0)['phase']=='lobby'
# Round 1, keyboard. Jasper (player 0) draws first; Praew guesses in Thai.
v=start('keys');rid=v['rid'];lead=v['lead'];gs=1-lead
assert lead==0
a=call(lead,rid=rid,since=0);b=call(gs,rid=rid,since=0)
right=[answer(v,0),answer(v,1)]
assert a['word']==right[0] and 'word' not in b and 'answer' not in b and 'tiles' not in b and 'opts' not in b
assert right[1] not in json.dumps(b,ensure_ascii=False) and b['shape']==g.shape(right[1],1)
assert call(gs,op='guess',rid=rid,value=right[1])['guesses']==[]          # the 3-second countdown is still running
assert not call(lead,op='ink',rid=rid,start=0,pts=[0,0,10,10])['ok']                 # nor can the artist draw yet
clock[0]+=g.LEAD_MS+1000
assert call(lead,op='ink',rid=rid,start=0,pts=[0,3,10,10,20,20])=={'ok':True,'len':6}
assert call(lead,op='ink',rid=rid,start=0,pts=[0,3,10,10,20,20])=={'ok':False,'len':6}  # a repeated batch is not applied twice
assert not call(gs,op='ink',rid=rid,start=6,pts=[30,30])['ok']                    # only the artist draws
assert call(gs,rid=rid,since=2)['ink']==[10,10,20,20]
wrong=next(w['t'][1][0] for i,w in enumerate(g.WORDS) if i!=g.read_room()['r']['word'])
v=call(gs,op='guess',rid=rid,value=wrong)
assert v['phase']=='draw' and v['guesses'][-1]['r']=='no' and v['guesses'][-1]['k']   # the artist is told what a wrong word means
assert call(lead,op='guess',rid=rid,value=right[0])['phase']=='draw' and len(call(lead,rid=rid)['guesses'])==1  # the artist cannot guess
clock[0]+=8000
v=call(gs,op='guess',rid=rid,value=right[1])
assert v['phase']=='reveal' and v['answer']==right and v['end']['by']=='guess' and v['end']['ms']==9000 and v['end']['pts']==g.points(9000)==82
assert v['score']==82 and v['stats']['keys']==[1,1,9000] and v['roman'] and v['sound']
print('Keyboard round, live ink, privacy and speed scoring passed')

# Round 2, tiles. Praew draws; Jasper rebuilds the English word from tiles.
v=start('tiles');rid=v['rid'];lead=v['lead'];gs=1-lead
assert lead==1
clock[0]+=g.LEAD_MS+2000
b=call(gs,rid=rid);en=answer(v,0)
need=g.tiles(en,0)
assert all(b['tiles'].count(t)>=need.count(t) for t in need)
assert len(b['tiles'])==len(need)+4 and b['shape']==g.shape(en,0)
it=iter(need);built=' '.join(''.join(next(it) for _ in range(n)) for n in b['shape'])
v=call(gs,op='guess',rid=rid,value=built)
assert v['phase']=='reveal' and v['end']['by']=='guess'
print('Tile round passed')

# Round 3, buttons. Twelve choices from one pack, a pause after a wrong tap, and time running out.
v=start('buttons');rid=v['rid'];lead=v['lead'];gs=1-lead
clock[0]+=g.LEAD_MS+1000
b=call(gs,rid=rid);th=answer(v,gs)
assert len(b['opts'])==len(set(b['opts']))==12 and th in b['opts']
miss=[o for o in b['opts'] if o!=th]
assert len(call(gs,op='guess',rid=rid,value=miss[0])['guesses'])==1
assert len(call(gs,op='guess',rid=rid,value=th)['guesses'])==1       # too soon after a wrong tap
clock[0]+=g.ROUND_MS
before=call(0)['score']
v=call(gs,rid=rid)
assert v['phase']=='reveal' and v['end']=={'by':'timeout','ms':g.ROUND_MS,'pts':0} and v['score']==before
# After a timeout the artist may still count an earlier guess.
assert call(gs,op='counts',rid=rid,value=0)['end']['by']=='timeout'   # not the guesser
v=call(lead,op='counts',rid=rid,value=0)
assert v['end']['by']=='counts' and v['score']==before+g.points(1000) and v['stats']['buttons']==[1,1,1000]
print('Button round, timeout and the artist override passed')

# The artist can also overrule the matcher during a round.
v=start('keys');rid=v['rid'];lead=v['lead'];gs=1-lead
clock[0]+=g.LEAD_MS+5000
call(gs,op='guess',rid=rid,value='zzzz')
v=call(lead,op='counts',rid=rid,value=0)
assert v['phase']=='reveal' and v['end']=={'by':'counts','ms':5000,'pts':g.points(5000)}

# Rotation gives each input two rounds in a row. Prompts do not repeat until the deck runs out.
assert call(0,op='reset')['score']==0
call(0,op='pref',value='rotate')
seen=[];modes=[]
for n in range(12):
 call(0,op='ready');v=call(1,op='ready');modes.append(v['mode']);seen.append(g.read_room()['r']['word'])
 assert v['lead']==n%2
 clock[0]+=g.LEAD_MS+g.ROUND_MS+10;call(0)
assert modes==['keys','keys','tiles','tiles','buttons','buttons']*2 and len(set(seen))==12
print('Rotation, alternating artists and no repeated prompts passed')
