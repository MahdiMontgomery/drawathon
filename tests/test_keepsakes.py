import harness  # builds the game into a temporary folder and runs this test from there
import os
os.environ.pop('TABLE',None)
import game
assert len(game.categories)==250 and len(game.words)==1915
assert all(text not in game.page for text in ('PRAEW I MISSED YOU','The defense would like to point out','_chat.txt'))
s=dict(joined=True,v=1,expires=2000000000)
game.lobby(s)
s['match']='0000000000000000'
assert len(game.greetings)==50
for p in (0,1):
 lines=[]
 for i in range(150):
  visit=f'{i:036x}'
  line=game.view(s,p,visit)['welcome']
  assert game.view(s,p,visit)['welcome']==line
  if i:assert line!=lines[-1]
  lines.append(line)
  if i==22:game.lobby(s)
  if len(lines)%50==0:assert len(set(lines[-50:]))==50
 assert set(lines)=={pair[p] for pair in game.greetings}
s['match']='0000000000000000'
for index,expected in [(60,True),(60,False),(61,True),(62,False)]:
 s['reserved'][str(len(s['gallery'])%2)]=index
 s['targets'][str(index)]=[index-60]
 game.new(s)
 r=s['r']
 assert 'aside' not in game.view(s,1-r['lead'])['r']
 game.freeze(s)
 assert 'aside' not in game.view(s,0)['r']
 game.job(s)
 assert 'aside' not in game.view(s,1)['r']
 r['phase']='rating'
 for p in range(2):
  assert ('aside' in game.view(s,p)['r'])==expected
 s['gallery'].append(r['nonce'])
game.lobby(s)
assert not s['tributes']
print('Room greetings, hidden callbacks, repeat limit and rematch reset passed')
from unittest.mock import patch
assert [d['count'] for d in game.decks]==[75]+7*[25]
for a in range(8):
 for b in range(8):
  for pick in (0,1):
   s=dict(joined=True,v=1,expires=2000000000)
   game.lobby(s)
   s['r']['mode']=-2;s['r']['phase']='finished'
   s['reserved']={'0':0,'1':1}
   def act(p,op,v=None):
    return game.apply(s,p,dict(op=op,nonce=s['r']['nonce'],value=v),game.now_ms())
   with patch.object(game.secrets,'choice',side_effect=lambda votes:votes[pick]) as coin:
    assert act(1,'vote',b) and act(0,'vote',a)
    assert coin.call_count==int(a!=b)
    group=[a,b][pick]
    assert s['r']['winner']==group and not act(0,'vote',0)
   if group:
    assert not act(0,'ready')
    assert all(len(s['r']['replacement'][str(p)])==3 for p in (0,1))
    assert act(1,'replace',0) and act(0,'replace',0)
   for n in range(8):
    assert act(1,'ready') and act(0,'ready')
    assert s['group']==group and s['used'][-1] in game.pool_for(group)
    assert len(set(s['used']))==n+1
    game.record(s,'guess',pick=s['r']['key'])
    game.freeze(s)
    assert len(set(s['r']['offers']))==3 and set(s['r']['offers'])<=game.pool_for(group)
    s['gallery'].append(s['r']['nonce'])
    s['r']['phase']='category'
    assert act(1-n%2,'category',1)
    if n==7:break
print('All 64 vote pairs, both coin outcomes, eight rounds and rematch rewards passed')
# A judge that keeps refusing a prompt must not stall the round.
s=dict(id='stall',joined=True,v=1,expires=2000000000)
game.lobby(s);game.new(s);game.freeze(s);game.job(s)
r=s['r'];r.update(phase='judging',ratings=[5,6]);s['ai']=True
def refuse(*a):raise ValueError('refused')
with patch.object(game,'judge',refuse):
 game.job(s)
 assert r['phase']=='failed'
 r['phase']='judging';game.job(s)
assert r['phase']=='scores' and r['aiScore'] is None and s['score'][r['lead']]==11
print('A judge that fails twice falls back to the two human ratings')
