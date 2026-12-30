"""Run without network access or credentials."""
import harness  # builds the game into a temporary folder and runs this test from there
import json,providers as p
from unittest.mock import patch
opts=(1,2,9,[1,2])
assert p.safe_options(dict(cue='test',persona='person',heat=-1,previous=['name',0]))==(0,2,8,[0])
assert p.safe_options(dict(heat=0))[1]==2
assert not p.valid_lines(['bad<script>','ok','wrong language'],True,opts,[])
assert not p.valid_lines(['That is an airplane!'],False,opts,['Airplane เครื่องบิน'])
assert not p.valid_lines(['What the hell?'],False,(1,0,0,[]),[])
assert not p.valid_lines(['เฮ้ย แม่งเจ๋ง'],True,(1,0,0,[]),[])
def mock(url,headers,body,timeout=2.5):
 if 'typhoon' in url:
  data=json.dumps(body,ensure_ascii=False)
  assert 'เพิ่งลบ' in data and 'ป้าข้างบ้าน' in data and 'image' not in data
  return {'choices':[{'message':{'content':'ป้าหาแว่นก่อนนะ'}}]}
 if 'gemini' in url:
  assert 'inline_data' in body['contents'][0]['parts'][1]
  return {'candidates':[{'content':{'parts':[{'text':'Joke one|Joke two'}]}}]}
 assert url=='https://us.cloud.langfuse.com/api/public/ingestion'
 assert [r['type'] for r in body['batch']]==['trace-create','score-create']
 assert body['batch'][1]['body']['value']==1
 assert 'ink' not in json.dumps(body)
with patch.object(p,'setting',lambda k:json.dumps(dict(host=p.LANGFUSE_HOSTS[1],public='test',secret='fake'))),patch.object(p,'post_json',mock),patch.object(p,'vision',lambda *a:1):
 assert p.comment([],True,2,opts)=={'nova':1,'typhoon':['ป้าหาแว่นก่อนนะ']}
 assert p.comment([],False,2,opts)['gemini']==['Joke one','Joke two']
 p.export_metrics([dict(source='gemini',voice=1,liked=True)])
print('Provider request shapes, response parsing and metadata-only export passed using mocks')
from types import SimpleNamespace
from io import BytesIO
import urllib.error
class Conflict(Exception):pass
class Table:
 meta=SimpleNamespace(client=SimpleNamespace(exceptions=SimpleNamespace(ConditionalCheckFailedException=Conflict)))
 next_ms=0
 def put_item(self,Item,ConditionExpression,ExpressionAttributeValues):
  if self.next_ms>ExpressionAttributeValues[':cut']:raise Conflict
  self.next_ms=Item['nextMs']
db=Table()
times=[t for t in range(60000) if p.reserve_call(db,t)]
assert len(times)<=120 and all(b-a>=510 for a,b in zip(times,times[1:]))
assert p.reserve_call(db,60000,60000)
assert not p.reserve_call(db,61000,16000)
assert not p.reserve_call(db,119999) and p.reserve_call(db,120000)
assert p.backoff_ms(urllib.error.HTTPError('test',429,'limit',{'Retry-After':'90'},BytesIO()))==90000
assert p.backoff_ms(urllib.error.HTTPError('test',429,'limit',{},BytesIO()))==60000
assert p.backoff_ms(TimeoutError())==16000
print('Shared throttle, timeout and 429 cooldown passed')
