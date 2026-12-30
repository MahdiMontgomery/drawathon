"""Generate an offline Typhoon reserve from abstract cues, never player drawings."""
from pathlib import Path
import json,subprocess,sys,time
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'server'))
from providers import TH_CUES,TH_VOICES,post_json,valid_lines
out=root/'content'/'reserve.json'
bank=json.loads(out.read_text()) if out.exists() else {}
key=subprocess.check_output(['aws','ssm','get-parameter','--region','us-east-1','--name','/drawathon/typhoon','--with-decryption','--query','Parameter.Value','--output','text']).decode().strip()
for i,voice in enumerate(TH_VOICES):
 if i:time.sleep(2)
 prompt=f"""รับบทแมว{voice} ดูเพื่อนวาดรูปแข่งกับเวลา แต่งมุกแซวภาพให้ขำเป็นภาษาไทยแบบเพื่อนคุยกัน ห้ามด่าคน ห้ามหยาบ ห้ามบอกว่าภาพคืออะไร
แต่งหนึ่งมุกต่อหนึ่งเหตุการณ์ตามลำดับ บรรทัดละมุก สั้นไม่เกิน 42 ตัวอักษร ใส่เลขกำกับ 1 ถึง 12
"""+'\n'.join(f'{j+1}. {c}' for j,c in enumerate(TH_CUES))
 try:
  t=time.monotonic()
  result=post_json('https://api.opentyphoon.ai/v1/chat/completions',{'Authorization':'Bearer '+key},
   dict(model='typhoon-v2.5-30b-a3b-instruct',messages=[dict(role='user',content=prompt)],max_tokens=650,temperature=.9),80)
  import re
  count=0
  for line in result['choices'][0]['message']['content'].splitlines():
   m=re.match(r'^\s*(\d{1,2})[.):\- ]+(.+)',line)
   if not m or not 1<=int(m[1])<=12:continue
   text=m[2].strip()
   if not valid_lines([text],True,(i,0),[]) or len(text)>60:continue
   bank[str(i)+':'+str(int(m[1])-1)]=text
   count+=1
  print('Voice',i,'drafts',count,'seconds',round(time.monotonic()-t,1),flush=True)
  out.with_suffix('.draft.json').write_text(json.dumps(bank,ensure_ascii=False,indent=2))
 except Exception as e:
  print('Voice',i,type(e).__name__,getattr(e,'code',0),flush=True)
  if getattr(e,'code',None)==429:break
