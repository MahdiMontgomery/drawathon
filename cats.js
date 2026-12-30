// Two little studio partners. The pencil and brush point toward the title.
function cat(p,voice=-1,beat=0){
 const fur=p?'#fffdf5':'#ffb759'
 return `<svg aria-hidden="true" class="cat" viewBox="0 0 220 206" fill="${fur}" stroke="#312446" stroke-linecap="round" stroke-linejoin="round" stroke-width="4.6">
 <g transform="${p?'translate(220 0) scale(-1 1)':''}">
 <ellipse cx="106" cy="190" rx="81" ry="10" stroke="none" fill="#513575" opacity=".13"/>
 <path d="M61 182Q8 194 11 149Q13 128 28 137C41 146 20 165 60 158Z"/>
 <path d="M52 180Q44 111 104 110Q158 112 158 183Q102 197 52 180Z" fill="${p?'#ffa8c9':'#85c8ff'}"/>
 <path d="M64 142L76 178M142 141L132 178" fill="none" stroke="#fff" stroke-width="7"/>
 <g transform="rotate(-7 103 92)">
 <path d="M39 70L41 26Q42 15 51 20L81 42Q103 37 129 43L161 22Q170 19 169 30L167 74C198 135 145 147 104 147S9 131 39 70Z"/>
 <path d="M50 57L51 34L66 47M144 49L159 36L158 59" stroke="none" fill="#ff939a"/>
 ${p?'<g fill="#f9779f"><path d="M135 46Q105 18 112 64L138 57Q167 79 159 35Z"/><circle cx="136" cy="51" r="9" fill="#ffdc66"/></g>':'<path d="M88 48l3 13M103 46v21M119 48l-3 13M40 84l11 4M166 84l-11 4" stroke="#ce6937" stroke-width="7"/>'}
 <path d="M54 110h12M140 110h12" stroke="#ff9198" stroke-width="13"/>
 <path d="M19 100l19 4M19 120l20-4M168 103l18-5M167 116l19 4M90 109q7 13 14 0q7 13 14 0M101 104h6" fill="none"/>
 ${voice>=0?expression(voice,beat):p?'<path d="M62 94q10-17 20 0M126 94q9-17 19 0" fill="none"/>':'<g fill="#312446"><ellipse cx="72" cy="91" rx="6" ry="9"/><ellipse cx="135" cy="91" rx="6" ry="9"/></g><path d="M70 87h1M133 87h1" stroke="white"/>'}
 </g>
 <g transform="translate(173 128) rotate(20)">
 ${p?'<path d="M-10-28V55Q0 79 10 55V-28" fill="#8d71ef"/><path d="M-11-20Q-39-44 0-78Q-3-62 13-50Q27-32 10-20Z" fill="#fc739f"/><path d="M-14-28H14V-7H-14Z" fill="#9de6dd"/>':'<path d="M-12 52V-38L0-70L12-38V52Z" fill="#ffcf43"/><path d="M-12-38L0-70L12-38Z" fill="#ffdfb8"/><path d="M-4-59L0-70L4-59Z" fill="#312446"/><path d="M-12 44H12V59Q0 68-12 59Z" fill="#ff89a1"/><path d="M0-29V35" stroke="#ed8f32"/>'}
 </g>
 <path d="M49 190C25 182 39 158 59 162Q87 165 79 191ZM147 157C137 132 163 126 177 141Q192 156 170 166Q154 171 147 157Z"/>
 <path d="M82 165c-12-12-24 7 0 19c24-12 12-31 0-19Z" fill="#ff6788" stroke-width="3" transform="translate(25 -5)"/>
 <path fill="#ffda54" stroke-width="3" d="M193 13l5 13 13 5-13 5-5 13-5-13-13-5 13-5Z"/>
 </g></svg>`
}

function expression(voice,beat){
 const faces=[
 '<path d="M61 84l20 5m42 0 20-5M62 96h18m51-3v6"/>',
 '<circle cx="72" cy="93" r="15"/><circle cx="135" cy="93" r="15"/><path d="M87 91q16-8 33 0M72 91v5M135 91v5"/>',
 '<path d="M62 84l16 18m0-18-16 18M125 85l18 16m0-16-18 16"/><path d="M96 116q10 32 16 0" fill="#ff6988"/>',
 '<circle cx="133" cy="93" r="17"/><path d="M150 93q17 35-10 45M65 82l16-5M68 94h11M134 90v6"/>',
 '<path d="M61 83l18-7M125 76l18 7M73 90v8M136 90v8"/><path fill="#78d9ff" d="M65 100q-20 25 1 19q7-2-1-19"/>'
 ]
 return '<g fill="none" stroke-width="7">'+faces[voice]+(beat===2?'<path d="M58 72l18-6M125 66l18 6"/>':beat===3?'<path d="M162 61q-20 32 3 24q9-5-3-24" fill="#80cfff"/>':'')+(beat>=4?'<path stroke="#cb285b" d="M178 11v23m0 12v1m17-32-5 20m-3 12v1"/>':'')+'</g>'
}
