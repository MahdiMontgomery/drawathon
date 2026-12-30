const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path')
const file=(...parts)=>fs.readFileSync(path.join(__dirname,'..',...parts),'utf8')
vm.runInNewContext(file('web','comedy.js')+`
const variants=new Set()
for(let v=0;v<5;v++)for(let c=0;c<12;c++)
 for(const line of localLines(1,c,v)){
  assert(!line.includes('undefined'))
  variants.add(line)
 }
assert.equal(variants.size,600)
const stroke=[[0,0],[200,100],[750,150]]
assert.equal(inspectSketch(stroke,stroke),10)
assert.equal(inspectSketch([],stroke),9)
assert.equal(inspectSketch([...stroke,[0,10],[200,100]],stroke),9)
assert.equal(inspectSketch([...stroke,[0,2],[400,500]],stroke),5)
assert.equal(inspectSketch(Array(180).fill([50,60]),[]),11)
assert.equal(inspectSketch([],[]),0)
assert.equal(inspectSketch(stroke,[]),8)
console.log('Verified 600 Thai combinations and drawing events')
`,{assert:require('node:assert'),console})
// Drive four guesser rounds per player on a synthetic clock with no provider.
// A missed network deadline must still yield unique text and working reactions.
vm.runInNewContext(file('web','comedy.js').replace('/*reserve*/{}',file('content','reserve.json'))+`
let now=0,ink=[],state,dom,tick,notes
const performance={now:()=>now},document={hidden:false},el=k=>dom[k],cat=()=>'',localStorage={getItem(){},setItem(){}}
const setInterval=fn=>{tick=fn},clearInterval=()=>{},clearTimeout=()=>{}
function logEvent(op,value){if(op==='shown')notes.push(value)}
for(const p of [0,1]){
 const history=new Set()
 Object.assign(prefs(p),{heat:0,voice:2,last:2})
 assert.notEqual(autoVoice(prefs(p)),2)
 for(let i=0;i<4;i++){
  const span={},face={},label={}
  dom={laugh:{},banter:{isConnected:true,dataset:{},querySelector:s=>s==='span'?span:s==='b'?label:face}}
  state={match:'test',round:2*i+2-p,r:{nonce:String(i),lines:[]},p,endsAt:45000,ai:false}
  notes=[];ink=[];now=0
  startBanter()
  for(now=0;now<45000;now+=100){
   if(i&&now===9000)ink=[[0,0],[5,10],[200,300],[300,20],[300,500],[500,230],[750,560]]
   if(i===2&&now===16800){ink=[];state.r.edit=[7,-2]}
   if(i===3&&now===18100)ink.push([0,1],[230,170])
   tick()
   if(notes.at(-1)?.t===now){
    assert(span.textContent&&!history.has(span.textContent))
    assert.equal(/[ก-๙]/.test(span.textContent),!!p)
    history.add(span.textContent)
    dom.laugh.onclick();dom.laugh.onclick()
   }
  }
  assert(notes.every(n=>n.heat===2))
  assert(notes.length>=3&&notes.length<=4)
  assert(notes[0].t<=15000&&notes.at(-1).beat==='clock')
  assert(notes.slice(1).every((n,j)=>n.t-notes[j].t>=6000))
  stopBanter()
 }
 assert.equal(prefs(p).love.reduce((a,b)=>a+b),history.size)
}
console.log('Bilingual triggers, spacing, blank rounds, fallback uniqueness and reactions passed')
`,{assert:require('node:assert'),console,AbortController})
