// Each row is one visible drawing cue. Pair its five setups with five
// punchlines from each character. Keep the raw punchline fresh too.
const reserve=/*reserve*/{}
const cues=['blank','line','loop','shake','mess','color','tiny','clean','odd','erase','pause','rush']
const scenes=[
 ['a blank page','a long line','a circle','a wobble','a tangle','a color change','a tiny detail','a clean stroke','a mystery','an erasure','a pause','a scribble'],
 ['หน้ากระดาษว่าง','เส้นยาว','วงกลม','เส้นสั่น','เส้นพันกัน','สีใหม่','รูปจิ๋ว','เส้นสวย','ภาพปริศนา','รอยลบ','จังหวะเงียบ','ลายมือหมอ']
]
const setups=[
 'กระดาษโล่งขนาดนี้|ขาวจั๊วะเลย|พื้นที่ว่างนี่|มองจนตาแฉะแล้ว|เงียบกริบเลย',
 'เส้นยาวขนาดนี้|เส้นนี้ไปไกลนะ|ลากมาแต่ไกลเลย|เส้นนี้สุดลูกหูลูกตา|ดูความยาวนั่นสิ',
 'วงนี้นะ|เห็นโค้งนี้แล้ว|โค้งได้ใจมาก|วนมาอีกที|เจ้าวงกลมนี่',
 'เส้นสั่นขนาดนี้|ดูเส้นหยักนั่น|โยกซ้ายทีขวาที|เส้นเต้นเก่งนะ|สั่นเป็นเจ้าเข้าเลย',
 'ยุ่งขนาดนี้|เส้นพันกันแล้ว|ดูปมตรงนั้นสิ|มองไปมองมา|เส้นตีกันยับ',
 'สีนี้มาแรง|เปิดตัวสีใหม่|พอเติมสีปุ๊บ|สีนี้เด่นมาก|เห็นสีนี้แล้ว',
 'รูปจิ๋วขนาดนี้|ชิ้นนี้เล็กมาก|จุดแค่นั้นเอง|เล็กกว่าที่คิด|หรี่ตาดูดี ๆ',
 'เส้นสวยอยู่นะ|เอ้า ฝีมือดี|โอ้โห เส้นคม|เป๊ะเกินคาด|เส้นนี้มือโปรเลย',
 'เห็นภาพนี้แล้ว|เริ่มมีเบาะแส|ปริศนามาอีกละ|ดูทรงแล้ว|มีเงื่อนงำอยู่นะ',
 'อ้าว ลบซะงั้น|หายไปแล้ว|เพิ่งเห็นแวบ ๆ|ยางลบออกโรง|ลบอีกแล้ว',
 'นิ่งไปแล้ว|เงียบไปนานนะ|หยุดวาดเฉย|พักก่อนสินะ|ปากกานิ่งสนิท',
 'มือไวขนาดนี้|ขีดรัว ๆ เลย|เร่งเครื่องแล้ว|มาเป็นชุดเลย|วาดไวมาก'
].map(row=>row.split('|'))
// One line per cue per voice, plus a second set with different punchlines.
const thPunch=[
 'เผื่อที่ให้เราวาดเองเหรอ|ไปส่งถึงบ้านด้วยสิ|กลับมารับด้วยนะ|เรานั่งรถมาด้วยกันเหรอ|สายชาร์จในกระเป๋าเราเลย|สีอื่นน้อยใจแล้ว|ส่งพิกัดมาหน่อย|แอบไปเรียนตอนไหน|เรารักกันแค่ไหนก็เดายาก|อันนั้นเราชอบนะ!|แอบตอบแชตใครอยู่|เหลือมือไว้กดส่งด้วย',
 'ป้าจะปล่อยเช่าแล้วนะ|ยาวกว่าคิวหวยหน้าวัดอีกลูก|ป้าว่าน่าเอาไปตีเลข|ป้าหยิบยาดมแป๊บ|ป้าจะแกะให้ยังไงไหว|สีถูกโฉลกป้าเลยลูก|หยิบแว่นให้ป้าที|รับงานวาดป้ายร้านป้ามั้ย|ป้าจะถามไลน์กลุ่มหมู่บ้าน|หายไวกว่าเงินเดือนป้าอีก|ป้าไปตั้งหม้อข้าวทันไหม|ป้าฝากจดหวยด้วย',
 'สงสัยหมึกติด ตม.|รถทัวร์ขอจอดพักก่อน|เวียนหัวแทนยุงแล้ว|แผ่นดินไหวหรือเปิดหมอลำ|สายไฟสุขุมวิทขอคารวะ|ไฟผับเพิ่งเปิดเหรอ|มดต้องซูมดูนะเนี่ย|แมวตกงานแล้ว ไม่มีอะไรให้แซว|ขอใช้ตัวช่วยโทรหาแม่|ผีหลอกยังอยู่นานกว่า|เน็ตหรือสมอง หมุนติ้วเลย|เครื่องปั่นยังขอยอมแพ้',
 'งานนี้ชื่อ “ว่างให้สุด”|ใช้เส้นเดียวคุ้มค่าเข้าชม|นี่คือวัฏจักรแห่งความงง|ศิลปะแนวรถเมล์เบรก|ชื่อผลงาน “กรุงเทพฯ หกโมงเย็น”|ภัณฑารักษ์ขอแว่นกันแดด|เชิญชมผ่านกล้องจุลทรรศน์|ขอจองผนังแกลเลอรีเลย|ตั้งชื่อว่า “ถามคนวาดเถอะ”|ศิลปะชั่วพริบตา|นี่คือการแสดงสดใช่ไหม|ศิลปะสายด่วนของแท้',
 'รอจนหนวดหงอกแล้ว|ปลายเส้นอยู่จังหวัดไหน|วนกลับมางงที่เดิม|จับเก้าอี้ไว้ก่อนนะ|ตาแมวลายหมดแล้ว|ต้องหรี่แสงจอแล้ว|ซูมจนหน้าติดจอ|น้ำตาจะไหล ในที่สุด!|ขอเดาด้วยพลังจิต|กำลังจะทายได้แล้วเชียว|ฮัลโหล ยังอยู่มั้ย|ช้าก่อน ตายังโหลดไม่ทัน',
 'เก็บหมึกไว้เซ็นทะเบียนเหรอ|ไปกันยาว ๆ แบบนี้เลยนะ|กลมกว่าข้ออ้างเรานิดนึง|ตื่นเต้นเหมือนเดตแรกเลย|ปมเยอะกว่าซีรีส์ที่เราดูอีก|จำสีโปรดเราได้มั้ย|ใจเรายังใหญ่กว่านี้นะ|มือคู่นี้ขอจอง|นี่ซ้อมเซอร์ไพรส์เราอยู่ปะ|ย้อนเวลาไปเอาคืนได้มั้ย|แอบมองหน้าเราอยู่ล่ะสิ|พิมพ์ตอบเราขอไวแบบนี้นะ',
 'แบ่งปลูกผักให้ป้าหน่อย|ป้าเดินตามจนเข่าเสื่อม|วนหาที่จอดในห้างอยู่เหรอ|รถตุ๊กตุ๊กป้ายังนิ่งกว่า|ป้าว่าต้องเรียกช่างไฟ|เข้ากับผ้าถุงป้าพอดี|ป้าขอแว่นอีกอัน|ป้าจะอวดข้างบ้านแล้ว|ป้าขอเปิดไพ่ก่อน|ป้ายังไม่ได้แคปเลยลูก|ป้าไปชงชาเย็นก่อนนะ|ลายมือเหมือนลูกหมอป้าเลย',
 'หมึกหนีไปบวชแล้ว|ถึงเชียงใหม่ยัง|มิเตอร์แท็กซี่ขึ้นรัว ๆ|เปิดโหมดถนนลูกรังเหรอ|เอากรรไกรมาเลย|สงกรานต์นี้สาดสีแทนน้ำ|ฝุ่นยังบอกว่าตัวเล็ก|ใครแอบเข้าสิงเนี่ย|หมอดูยังคืนเงิน|โดนดูดไปอีกมิติแล้ว|แมวเดินทับปุ่มหยุดแน่เลย|ปากกามีเทอร์โบด้วย',
 'ให้ความรู้สึกเหมือนบัญชีสิ้นเดือน|เส้นแบ่งระหว่างศิลป์กับหลงทาง|จัดแสดงแบบไม่มีวันจบ|ทุกคลื่นคือความในใจ|นี่แหละลายเซ็นของความวุ่นวาย|งานนี้ใช้สีแทนเหตุผล|ศิลปะฉบับพกพา|ขอลายเซ็นก่อนดังนะ|คำอธิบายภาพขอสามหน้าพอ|งานนี้เน้นคุณค่าของสิ่งที่หายไป|เวลาหยุดนิ่ง แต่นาฬิกาไม่หยุด|ลัทธิหาเวลาว่างไม่ได้',
 'เปิดโหมดประหยัดหมึกอีกแล้ว|ต้องเลื่อนจอตามไหม|มึนแทนคนวาดแล้ว|เราขอถุงเมารถใบหนึ่ง|หาทางออกไม่เจอแล้ว|ตาเพิ่งปรับแสงทันเอง|มองจนจะเข้าไปในจอ|เกือบหมดศรัทธาแล้วเชียว|ขอคำใบ้จากจักรวาลที|หายไปต่อหน้าต่อตา|ลุ้นจนลืมหายใจ|กะพริบตาไม่ได้เลย'
].map(row=>row.split('|'))
const enPunch=[
 'Saving room for my signature?|That line has a longer commute than we do.|Rounder than your excuses.|First date nerves again?|Even our charging cables look better.|That color wants all the attention.|Send the GPS coordinates.|Who taught you that move?|I love you, but I need subtitles.|I was getting attached to that!|Texting your other cat?|Please text back this fast.',
 'Auntie could rent this space out.|Longer than the lottery queue.|Auntie sees lucky numbers in that loop.|Pass the smelling salts, dear.|Auntie knows an electrician.|That matches my best outfit.|Get Auntie her reading glasses.|Paint my shop sign next.|Asking the family group chat now.|Gone faster than payday.|Enough time to cook rice?|Save some energy for the wedding.',
 'Ink stuck at customs?|That line needs a passport.|The taxi meter is still running.|Is the pen on a tuk-tuk?|Sukhumvit power lines entered the chat.|Who turned the club lights on?|Even the ants are zooming in.|My roast just got cancelled.|Phone a friend. Any friend.|Even ghosts stay longer.|Someone unplugged the artist.|Does that pen have turbo?',
 'A brave portrait of my bank balance.|An exploration of excessive mileage.|A study in going nowhere.|Ah, the pothole period.|Bangkok at rush hour, in ink.|The curator requests sunglasses.|Please use the museum microscope.|Reserve a gallery wall immediately.|The title needs a three-page explanation.|A moving tribute to loss.|Performance art, I presume?|Express delivery, gallery edition.',
 'I grew whiskers waiting.|Where does that line even end?|Back where we started, great.|Grab the seat belt.|My eyes need a rescue team.|Let me dim the screen.|My nose is touching the screen.|Finally, a reason to believe.|Even my psychic wants a refund.|I almost had it!|Hello? Is this thing on?|Wait, my eyes are buffering.'
].map(row=>row.split('|'))
const voices=[['Best friend','Thai auntie','Wild card','Art critic','Nervous fan'],['เพื่อนซี้','ป้าข้างบ้าน','สายปั่น','นักวิจารณ์','กองเชียร์ขี้ลุ้น']]
const choose=a=>a[Math.floor(Math.random()*a.length)]
const keyFor=p=>'drawathon.cats.v3.'+p
const cache={}
function prefs(p){
 if(cache[p])return cache[p]
 let data
 try{data=JSON.parse(localStorage.getItem(keyFor(p)))}catch{}
 if(data){delete data.voice;delete data.heat}
 return cache[p]=data||{love:[0,0,0,0,0],seen:[],history:[],events:[]}
}
function remember(p){
 try{localStorage.setItem(keyFor(p),JSON.stringify(prefs(p)))}catch{}
}
function autoVoice(d){
 const weights=d.love.map((likes,i)=>i===d.last?0:1+Math.min(6,likes))
 let n=Math.random()*weights.reduce((a,b)=>a+b,0)
 return weights.findIndex(w=>(n-=w)<0)
}
function inspectSketch(points,last){
 if(!points.length)return last.length?9:0
 if(points.length<last.length||points.slice(last.length).some(([x,y])=>!x&&y===10))return 9
 if(points.length===last.length&&JSON.stringify(points)===JSON.stringify(last))return 10
 const fresh=points.slice(last.length)
 if(fresh.length>145||fresh.filter(z=>!z[0]).length>7)return 11
 const inks=a=>a.filter(z=>!z[0]).map(z=>z[1])
 if(last.length&&inks(fresh).some(c=>!inks(last).includes(c)))return 5
 const path=points.filter(z=>z[0])
 if(path.length<2)return 6
 const xs=path.map(z=>z[0]),ys=path.map(z=>z[1])
 if(Math.max(...xs)-Math.min(...xs)<170&&Math.max(...ys)-Math.min(...ys)<200)return 6
 const width=Math.max(...xs)-Math.min(...xs),height=Math.max(...ys)-Math.min(...ys)
 if(width<40||height<40)return 1
 if(inks(points).length<=2&&Math.hypot(xs[0]-xs.at(-1),ys[0]-ys.at(-1))<95)return 2
 return inks(points).length>=7?4:8
}
function localLines(p,c,v){
 if(!p)return [enPunch[v][c],...enPunch.map(row=>row[c])]
 return [v,v+5].sort(()=>Math.random()-.5).flatMap(i=>setups[c].map(a=>a+' '+thPunch[i][c]))
}
const enReserve=[
 "This is why the pen needs adult supervision.",
 "Can we get a translator for the doodle?",
 "My last brain cell just turned off read receipts.",
 "Blink twice if the sketch is holding you hostage.",
 "I would frame it. For what, I can't say.",
 "What do you mean, it's still loading?",
 "Auntie's group chat has gone suspiciously quiet.",
 "The family is praying for a plot twist.",
 "My aunt has already sent this to three cousins.",
 "At least the neighbors can't see us.",
 "I'm putting this on the fridge. Facing the fridge.",
 "Quick, distract the relatives with dessert!",
 "Is there a warranty on this imagination?",
 "What if the real drawing was the friends we made?",
 "We need a second opinion. And possibly a third.",
 "The museum just changed its locks.",
 "If confusion burned calories, we'd be shredded.",
 "My whiskers picked up a disturbance.",
 "An intriguing use of our limited time on Earth.",
 "I see the vision. I just misplaced my glasses.",
 "I shall call it 'Untitled for Legal Reasons.'",
 "The composition raises questions. Many, many questions.",
 "The gallery is accepting apologies until six.",
 "A bold choice to make the viewer do all the work.",
 "I picked the wrong day to give up coffee.",
 "Even the stopwatch is sweating.",
 "I've aged three years since we started.",
 "We're one plot twist away from greatness.",
 "I'm rooting for you with all nine lives.",
 "I didn't come emotionally prepared for this.",
 "Is it too soon to ask for a hint?",
 "Someone get that pen an agent.",
 "The plot thickens. My patience thins.",
 "My last guess has left the building.",
 "The answer is somewhere in the room with us.",
 "This is going to be a very long elevator ride."
]

const arc=[
 ['That’s how it starts.','Now it wants its own postcode.','It’s getting a sequel.','Someone call its lawyer.','Five seconds. Trust nobody.'],
 ['เริ่มเรื่องแล้ว','ชักจะเอาใหญ่แล้ว','ภาคสองมาแล้ว','งานนี้ต้องมีคนรับผิดชอบ','ห้าวิสุดท้าย เชื่อแมวสิ']
]
function followUp(p,topic,slot,heat,prior){
 const t=scenes[p][topic]
 if(prior)return p?['จำ'+t+'รอบก่อนได้ไหม ฝันร้ายกลับมาแล้ว','คิดถึง'+t+'รอบก่อนเลย','เทียบกับ'+t+'รอบก่อน อันไหนลุ้นกว่า']:['Remember '+t+' last round? I do.','Flashbacks to '+t+' already.','Even '+t+' from earlier looks nervous.']
 return p?[
  t+'เมื่อกี้เหมือนจะมีชีวิตแล้วนะ',t+'นั่นเริ่มมีเพื่อนแล้ว','ใครอนุญาตให้'+t+'นั่นโตได้เนี่ย',
  t+'เมื่อกี้ยังอยู่ในใจเรา','รีบทายก่อน'+t+'นั่นหนีออกจากจอ'
 ]:['That '+t.replace(/^(an? )/,'')+' has a pulse now.','Our little '+t.replace(/^(an? )/,'')+' made friends.','Who let it grow legs?','I miss '+t+' already.','Guess before it escapes the screen.']
}
function normalize(s){return s.toLowerCase().replace(/[^a-z0-9ก-๙]/g,'')}
function startBanter(){
 const bubble=el('banter'),{p,endsAt,ai,r:{nonce},match,round}=state,d=prefs(p)
 if(d.match!==match){
  Object.assign(d,{match,seen:[],history:[],events:[],last:null})
 }
 let final=4
 const earlier=d.history.filter(x=>x.round<round),current=state.r.lines.map((l,i)=>({...l,slot:i+1,round,liked:l.likes[p]}))
 const persona=current[0]?.voice??autoVoice(d),heat=2
 d.last=persona
 const timers=[],pendingLines={},controller=new AbortController()
 let last=[],item
 const active=()=>bubble.isConnected&&!controller.signal.aborted&&performance.now()<endsAt&&!document.hidden
 stopBanter=()=>{timers.forEach(clearTimeout);clearInterval(loop);controller.abort()}
 const laugh=el('laugh')
 bubble.querySelector('b').textContent=voices[p][persona]
 function display(x){
  item=x
  bubble.querySelector('span').textContent=x.text
  bubble.querySelector('.face').innerHTML=cat(p,x.liked?2:persona,x.slot)
  bubble.dataset.source=x.source
  bubble.dataset.beat=x.slot
  laugh.disabled=x.liked
  laugh.textContent=x.liked?'💛':'😂'
 }
 laugh.onclick=()=>{
  if(!item||item.liked)return
  item.liked=true;logEvent('laugh',item.slot-1,nonce)
  d.love[item.voice]=Math.min(20,d.love[item.voice]+1)
  const ev=d.events.find(e=>e.round===round&&e.slot===item.slot)
  if(ev)ev.liked=true
  remember(p);display(item)
 }
 async function prepare(slot,cue){
  if(!active())return
  const t=performance.now()
  const pack=pendingLines[slot]={cue,prepared:localLines(p,cue,persona)}
  if(!ai)return
  try{
   const response=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json','X-Game':'1'},
    body:JSON.stringify({op:'comment',id,token,nonce,value:slot,persona,heat,cue,previous:current.map(x=>x.cue)}),signal:controller.signal})
   if(response.ok){pack.ai=await response.json();pack.ms=Math.round(performance.now()-t)}
  }catch{}
 }
 function show(slot,signal,beat,t){
  if(!active())return
  const existing=current.find(x=>x.slot===slot)
  if(existing){display(existing);return}
  const pack=pendingLines[slot]||{},data=pack.ai||{}
  const recent=signal
  last=ink.slice()
  const changed=[0,5,9,10,11].includes(recent)
  const cue=recent
  const topic=current.find(x=>x.cue!==0)?.cue??current[0]?.cue
  const prior=earlier.filter(x=>x.liked).at(-1)||earlier.at(-1)
  const pool=[]
  function add(lines,source){for(const text of lines)if(text)pool.push({text,source})}
  // At most one personal beat per eligible round, independent of the answer.
  if(slot===2 && parseInt(nonce.slice(-2),16)%3===0 && beat!=='clock'){
   const quips={
    0:['Still packing? The taxi is downstairs.','ยังจัดกระเป๋าอยู่เหรอ แท็กซี่รอแล้วนะ'],
    5:['Red or green? Watch them pick neither.','แดงหรือเขียว สุดท้ายไม่เอาสักสี'],
    9:['New topic. What fruit do you like?','เปลี่ยนเรื่องดีกว่า ชอบกินผลไม้อะไร'],
    10:['A quick sticky rice nap, apparently.','ข้าวเหนียวออกฤทธิ์แล้ว หลับเฉย'],
    11:['Someone just heard the delivery guy at the gate.','ไรเดอร์มาถึงหน้าประตูแล้วเหรอ รีบเชียว']
   }
   if(quips[cue])add([quips[cue][p]],'callback')
  }
  if(beat==='clock')add(p?['สิบวิแล้วนะ วาดต่อหรือโทรตามหมอดี','อีกสิบวิ แมวยังดูไม่ออกเลยลูก','สิบวิสุดท้าย เติมตาแล้ววิ่งเลย','เหลือสิบวิ ขอขาอีกข้างก่อน']:['Ten seconds. Give it a face and run.','Ten seconds left. Is it insured?','Ten seconds to explain those feet.','Ten seconds. It still needs a lawyer.'],'story')
  if(beat==='clear')add(p?['อ้าว ล้างบางยันความหวัง','หายเกลี้ยงเหมือนเงินหลังหวยออก']:['Witness protection for the whole drawing.','Well, there goes the evidence.'],'story')
  if(beat==='undo')add(p?['นั่นไง ตัดสินใจถูกสักที','ย้อนเส้นได้ ย้อนเวลาไม่ได้นะ']:['Finally, some accountability.','One less crime on the record.'],'story')
  if(prior&&slot===3&&![5,9,11].includes(cue))add(followUp(p,prior.cue,slot,heat,true),'callback')
  if(topic!=null&&(!changed||cue===10)&&(slot===final||(slot===2&&(!data.lines?.length||item?.liked)))){
   const a=followUp(p,topic,slot,heat,false)
   add(slot===final?[a[4],a[3]]:[a[slot-1],a[slot]],'story')
  }
  if(pack.cue===cue&&beat!=='clock')add(data.lines||[data.line],data.source||'nova')
  if(p&&reserve[persona+':'+cue])add([reserve[persona+':'+cue]],'reserve')
  const source=data.cue===cue?'nova':'local'
  add(pack.cue===cue?pack.prepared:localLines(p,cue,persona),source)
  if(topic!=null)add(followUp(p,topic,slot,heat,false),'story')
  if(p)for(let i=0;i<5;i++)add(localLines(p,8,i),'backup')
  else add([...enReserve.slice(persona*6),...enReserve.slice(0,persona*6)],'backup')
  const fresh=x=>!d.seen.includes(normalize(x.text))&&(heat>0||!/วะ|ว่ะ|เห้ย|เมา|เบียร์|damn|shit|hell/i.test(x.text))
  const sameEnd=x=>d.history.some(y=>{
   const a=normalize(x.text),b=normalize(y.text)
   return a.slice(-12)===b.slice(-12)||a.slice(0,14)===b.slice(0,14)
  })
  let selected=pool.find(x=>fresh(x)&&!sameEnd(x))||pool.find(fresh)
  if(!selected)selected={text:arc[p][(slot-1)%5]+' '+(p?'รอบที่ ':'Round ')+round+' • '+slot,source:'backup'}
  let {text,source:origin}=selected
  d.seen.push(normalize(text))
  if(origin!=='typhoon'&&origin!=='gemini'&&!(origin==='nova'&&!p)){
   const sharp=heat===2&&[2,4].includes(slot)
   const prefix=sharp?(p?choose(['เชี่ย','โอ๊ย แม่ง','โคตรลุ้น']):choose(['Oh shit.','What the hell.','Damn.'])):beat==='clock'&&origin!=='story'?(p?'สิบวิ!':'Ten seconds!'):''
   if(prefix&&text.length+prefix.length<78)text=prefix+' '+text
  }
  const x={text,source:origin,round,slot,voice:persona,cue,liked:false,t}
  logEvent('shown',{t,text,cue,persona,heat,beat},nonce)
  d.history.push(x);current.push(x)
  d.events.push({round,slot,voice:persona,heat,cue,source:origin,ms:pack.ms??-1,liked:false})
  d.seen.push(normalize(text))
  remember(p);display(x)
 }
 if(current.length)display(current.at(-1))
 let seen=[],activity=0,edit=-1,waiting=null,calls=0,paused=false,lastCall=-6000
 const loop=setInterval(()=>{
  if(!active()||current.length>=4)return
  const t=Math.floor(45000+performance.now()-endsAt),since=t-(current.at(-1)?.t??-6000)
  const changed=JSON.stringify(ink)!==JSON.stringify(seen)
  const change=state.r.edit
  if(changed||change&&change[0]>edit){
   let c=inspectSketch(ink,seen)
   if(change&&change[0]>edit){edit=change[0];waiting=[9,change[1]===-2?'clear':'undo']}
   else{
    const tail=ink.slice(seen.length),color=a=>a.findLast(z=>!z[0])?.[1]
    if(color(ink)===10&&tail.length>7)c=9
    else if(seen.length&&color(ink)!==color(seen))c=5
    else if(tail.length>=45&&t-activity<1200)c=11
    if([5,9,11].includes(c)||!waiting&&[2,4,8].includes(c)&&ink.length>6)
     waiting=[c,({5:'color',9:'erase',11:'rush'})[c]||'shape']
   }
   seen=ink.slice();activity=t;paused=false
  }
  if(t-activity>=6000&&!paused){waiting=[ink.length?10:0,'pause'];paused=true}
  if(since<6000)return
  if(paused&&t-activity>=17000&&current.length===1)waiting??=[ink.length?10:0,'pause']
  const slot=current.length+1
  if(t>=35000){
   if(!current.some(x=>x.t>=35000)){final=slot;show(slot,inspectSketch(ink,last),'clock',t)}
   return
  }
  if(t>28900||slot===4)return
  if(!current.length&&t>=14700)waiting??=[inspectSketch(ink,last),'shape']
  if(!waiting||t<1800)return
  const [cue,beat]=waiting
  if(ai&&calls<2&&!pendingLines[slot]&&t-lastCall>=6000&&beat!=='pause'&&ink.length>5){
   calls++;lastCall=t;prepare(slot,cue);pendingLines[slot].at=t
  }
  const pack=pendingLines[slot]
  if(pack&&!pack.ai&&t-pack.at<(p?4000:2600)&&t<28700&&(current.length||t<14700))return
  show(slot,cue,beat,t);waiting=null
 },100)
}
let stopBanter=()=>{}
