// Only explicitly bookmarked drawings leave the room, into this browser's IndexedDB.
const localText=(en,th)=>state.p?th:en
function pond(){
 return `<div class="pond"><svg aria-hidden="true" viewBox="0 0 240 56" width="220" height="52">
 <defs><g id="koi"><path fill="#fff" stroke="#34294b" stroke-width="2" d="M-23 0Q-6-17 17-9Q33 0 17 9Q-5 15-23 0L-35 7L-32 0L-35-8Z"/><path fill="currentColor" d="M-16 0Q-12-9-5-8L1 3L-4 9ZM7-8Q19-12 21-4L15 0L6-1Z"/><circle cx="18" cy="4" r="2"/></g></defs>
 <ellipse cx="120" cy="28" rx="106" ry="24" fill="#bdebe5"/><ellipse cx="120" cy="28" rx="91" ry="18" fill="none" stroke="white" stroke-width="2"/>
 <use href="#koi" transform="translate(83 24) rotate(-9)" color="#4574c5"/><use href="#koi" transform="translate(157 33) rotate(171)" color="#ed525f"/>
 <path fill="#518c69" d="M33 18l11-4a13 13 0 1 0 0 9Z"/><path fill="#ed719a" d="M199 19q-14 0-14-14l9 5 5-9 5 9 9-5q0 14-14 14"/></svg><br>${escapeText(state.welcome||'')}</div>`
}
function ribbon(card){
 const title=card.keyword.toLowerCase()
 if(/\b(bus|turtle)\b/.test(title))return localText('The windshield defense','รางวัลกระจกหน้ารถหรือหัวเต่า')
 if(/\b(shark|whale)\b/.test(title))return localText('Best supporting fin','ครีบสมทบยอดเยี่ยม')
 if(card.ratings[card.artist]===9)return localText('A completely impartial nine','เก้าเต็มสิบ ไม่ได้เข้าข้างตัวเองเลย')
 if(card.correct&&Math.min(...card.ratings)<=4)return localText('Mind readers','อ่านใจกันเก่งมาก')
 if(card.ratings.every(v=>v===10))return localText('Opening night masterpiece','ผลงานชิ้นเอกประจำค่ำคืน')
 if(card.correct&&card.ink.length<45)return localText('Just enough lines','น้อยเส้นแต่รู้เรื่อง')
 return ''
}
function studioStore(mode,fn){
 return new Promise((resolve,reject)=>{
  const open=indexedDB.open('drawathon-favorites',1)
  open.onupgradeneeded=()=>open.result.createObjectStore('prints',{keyPath:'id'})
  open.onerror=()=>reject(open.error)
  open.onsuccess=()=>{
   const db=open.result,tx=db.transaction('prints',mode)
   const op=fn(tx.objectStore('prints'))
   tx.oncomplete=()=>{db.close();resolve(op.result)}
   tx.onabort=()=>{db.close();reject(tx.error)}
  }
 })
}
function studioError(){
 alert(localText('Browser storage unavailable. Save a PNG instead.','บันทึกในเบราว์เซอร์ไม่ได้ ลองดาวน์โหลด PNG นะ'))
}
function studioButton(label,click){
 const b=document.createElement('button')
 b.className='mini';b.textContent=label;b.onclick=click
 return b
}
function mountPrints(){
 const match=state.match, date=state.gallery[0]?.date||Math.floor(Date.now()/1000)
 const buttons=Array.from(el('gallery').children,(wrap,i)=>{
  const card=state.gallery[i],id=match+'-'+i,award=ribbon(card)
  if(award){
   const badge=document.createElement('div')
   badge.className='award';badge.textContent='✦ '+award;wrap.prepend(badge)
  }
  const b=studioButton('',async()=>{
   b.disabled=true
   try{
    const remove=b.getAttribute('aria-pressed')==='true'
    await studioStore('readwrite',s=>remove?s.delete(id):s.put({id,date,card}))
    refresh(!remove)
   }catch{studioError()}finally{b.disabled=false}
  })
  function refresh(saved){
   b.setAttribute('aria-pressed',String(saved))
   b.textContent=saved?localText('♥ Saved','♥ เก็บแล้ว'):localText('♡ Favorite','♡ เก็บไว้')
  }
  refresh(false);wrap.append(b)
  return {id,refresh}
 })
 studioStore('readonly',s=>s.getAllKeys()).then(keys=>buttons.forEach(b=>b.refresh(keys.includes(b.id)))).catch(()=>{})
}
async function exhibition(){
 const modal=el('exhibition')
 let prints
 try{prints=await studioStore('readonly',s=>s.getAll())}catch{studioError();return}
 modal.replaceChildren(studioButton(localText('Close','ปิด'),()=>modal.close()))
 const heading=document.createElement('h2'),note=document.createElement('p')
 heading.textContent=localText('Jasper & Praew · The Exhibition','นิทรรศการของแจสเปอร์กับแพรว')
 heading.onclick=()=>heading.textContent=localText('Paintings by the Two Artists','นิทรรศการภาพวาดของสองศิลปิน')
 note.textContent=localText('Favorites stay in this browser. Anyone using this browser can see them here.','รูปโปรดอยู่ในเบราว์เซอร์นี้เท่านั้น ใครที่ใช้เบราว์เซอร์นี้ก็เปิดดูได้')
 modal.append(heading,note)
 if(prints.length)modal.append(studioButton(localText('Print collection','พิมพ์ภาพชุดนี้'),printExhibition))
 else note.textContent+=' '+localText('Choose ♡ after a match.','กด ♡ เมื่อจบเกม')
 prints.sort((a,b)=>b.date-a.date||a.card.number-b.card.number)
 for(const {id,date,card} of prints){
  const section=document.createElement('section'),label=document.createElement('div')
  label.textContent=[new Date(date*1000).toLocaleDateString(state.p?'th-TH':'en-US',{dateStyle:'long'}),ribbon(card)].filter(Boolean).join(' · ')
  section.append(label,snapshot(card,card.number-1),studioButton(localText('Remove favorite','เอาออกจากรูปโปรด'),async()=>{
   try{await studioStore('readwrite',s=>s.delete(id))}catch{studioError();return}
   if(el('gallery'))mountRefresh(id)
   exhibition()
  }))
  modal.append(section)
 }
 if(!modal.open)modal.showModal()
}
function mountRefresh(id){
 if(!id.startsWith(state.match+'-'))return
 const btn=el('gallery').children[Number(id.split('-').at(-1))]?.querySelector('[aria-pressed]')
 if(btn){btn.setAttribute('aria-pressed','false');btn.textContent=localText('♡ Favorite','♡ เก็บไว้')}
}
function printExhibition(){
 const modal=el('exhibition'),wall=document.createElement('div')
 wall.id='printWall'
 const pages=[...modal.querySelectorAll('section')]
 const restore=()=>{
  document.body.classList.remove('printing')
  modal.append(...pages);wall.remove()
  if(!modal.open)modal.showModal()
 }
 modal.close()
 wall.append(modal.querySelector('h2').cloneNode(true),...pages)
 document.body.append(wall);document.body.classList.add('printing')
 window.addEventListener('afterprint',restore,{once:true})
 window.print()
}
