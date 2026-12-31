"""Original bilingual drawing decks. Each row crosses subjects and details like the base game."""


def add_keepsakes(categories, words, offset):
    def pack(subjects, details):
        start = len(categories)
        assert len(subjects) == 10 and len(details) == 5
        for i, (name, _, _, _) in enumerate(details):
            row = [name]
            for j, pair in enumerate(subjects):
                a, b = pair.split('/')
                _, en, th, _ = details[(i + offset[j]) % 5]
                row.append(en.format(a) + ' ' + th.format(b))
            categories.append('|'.join(row))
        words.extend(d[3] for d in details)
        assert len(categories) == start + 5

    pack(
        [
            'Turtle/เต่า',
            'Shark/ฉลาม',
            'Whale/วาฬ',
            'Duck/เป็ด',
            'Dragonfly/แมลงปอ',
            'Cat/แมว',
            'Sheep/แกะ',
            'Rabbit/กระต่าย',
            'Elephant/ช้าง',
            'Koi/ปลาคาร์ป',
        ],
        [
            ('🛞 It had wheels! ก็บอกว่ามีล้อ', '{} on wheels', '{}ติดล้อ', 'wheels ล้อ lór วีลส์'),
            ('💐 Special delivery ของมาส่งแล้ว', '{} carrying roses', '{}ถือดอกกุหลาบ', 'roses กุหลาบ gù-làap โรสเซส'),
            ('👰 Opening night เปิดนิทรรศการ', '{} in a bridal veil', '{}สวมผ้าคลุมหน้าเจ้าสาว', 'veil ผ้าคลุม phâa-khlum เวล'),
            ('🥊 Tiny but dangerous ตัวเล็กแต่หมัดหนัก', '{} in boxing gloves', '{}ใส่นวมชกมวย', 'gloves นวม nuam กลัฟส์'),
            ('🍰 Quality control ฝ่ายชิมขนม', '{} eating cake', '{}กินเค้ก', 'cake เค้ก khéek เค้ก'),
        ],
    )
    pack(
        [
            'Banana/กล้วย',
            'Carrot cake/เค้กแครอต',
            'Mango/มะม่วง',
            'Fried egg/ไข่ดาว',
            'Pizza/พิซซ่า',
            'Prawn/กุ้ง',
            'Chocolate/ช็อกโกแลต',
            'Orange/ส้ม',
            'Cherries/เชอร์รี',
            'Chili/พริก',
        ],
        [
            ('🍌 Change the subject เปลี่ยนเรื่องกันเถอะ', '{} on a pillow', '{}บนหมอน', 'pillow หมอน mǎawn พิลโลว์'),
            ('🌶️ Kitchen crimes คดีในครัว', '{} in a frying pan', '{}ในกระทะ', 'pan กระทะ grà-thá แพน'),
            ('🛒 Lost in the snack aisle หลงโซนขนม', '{} in a shopping cart', '{}ในรถเข็น', 'cart รถเข็น rót-khěn คาร์ต'),
            (
                '🧳 Seven kilos only เจ็ดกิโลพอนะ',
                '{} in a suitcase',
                '{}ในกระเป๋าเดินทาง',
                'suitcase กระเป๋าเดินทาง grà-bpǎo-dern-thaang ซูตเคส',
            ),
            ('🎁 Edible souvenirs ของฝากกินได้', '{} in a gift box', '{}ในกล่องของขวัญ', 'box กล่อง glàwng บ็อกซ์'),
        ],
    )
    pack(
        [
            'Bus/รถบัส',
            'Submarine/เรือดำน้ำ',
            'Bakery/ร้านเบเกอรี',
            'Tent/เต็นท์',
            'Motorbike/มอเตอร์ไซค์',
            'Taxi/แท็กซี่',
            'Cottage/กระท่อม',
            'Snack stall/ร้านขนม',
            'Yacht/เรือยอชต์',
            'Castle/ปราสาท',
        ],
        [
            ('🐟 Pond life ชีวิตริมบ่อ', '{} by a koi pond', '{}ข้างบ่อปลาคาร์ป', 'pond บ่อ bàw พอนด์'),
            ('🏔️ Mountain air อากาศบนดอย', '{} on a mountain', '{}บนภูเขา', 'mountain ภูเขา phuu-khǎo เมาน์เทน'),
            ('🌊 Quiet escape หนีไปพักใจ', '{} on a beach', '{}บนชายหาด', 'beach ชายหาด chaai-hàat บีช'),
            ('🎆 Grand finale ฉากจบอลังการ', '{} under fireworks', '{}ใต้พลุ', 'fireworks พลุ phlú ไฟเออร์เวิร์กส์'),
            ('🌴 Lost together หลงทางด้วยกัน', '{} under a banana tree', '{}ใต้ต้นกล้วย', 'tree ต้น tôn ทรี'),
        ],
    )


# These lines are attached to authenticated views only. Never record them as model input.
greetings = [
    ('PRAEW I MISSED YOU', 'แพรว คิดถึงจังเลย'),
    ('Good morning, artists 🌷', 'อรุณสวัสดิ์ศิลปินทั้งสอง 🌷'),
    ('Wake up! Wake up! Wake up!', 'ตื่น ๆ ๆ ได้เวลาวาดแล้ว'),
    ('Have you eaten yet?', 'กินข้าวหรือยัง'),
    ('Ready to get lost together?', 'พร้อมหลงทางไปด้วยกันไหม'),
    ('One last game. For real this time.', 'ตาสุดท้ายแล้ว รอบนี้พูดจริงนะ'),
    ('Jasper, the koi saved you a seat.', 'แพรว ปลาคาร์ปเว้นที่ให้แล้ว มานั่งเร็ว'),
    ('Praew’s here. Try to act normal.', 'แจสเปอร์มาแล้ว เก็บอาการหน่อยลูก'),
    ('Two players, one very sleepy cat.', 'ผู้เล่นสองคน กับแมวง่วงหนึ่งตัว'),
    ('I brought roses. Who brought the frying pan?', 'เอากุหลาบมาแล้ว ใครถือกระทะมาเนี่ย'),
    ('If it has wheels, I’m calling it a bus.', 'เห็นล้อเมื่อไหร่ แมวตอบรถบัสไว้ก่อนเลย'),
    ('The turtle would like its wheels back.', 'เต่าฝากมาทวงล้อคืนจ้ะ'),
    ('Today we draw the fin FIRST.', 'วันนี้ขอครีบก่อนเลยนะ ค่อยวาดปลาทีหลัง'),
    ('I packed snacks. Where are we going?', 'ขนมเต็มกระเป๋าแล้ว ว่าแต่จะไปไหนกันดี'),
    ('Meet me by the koi pond. Bring cake.', 'เจอกันที่บ่อปลานะ อย่าลืมหิ้วเค้กมาด้วย'),
    ('Praew already answered. What was the question?', 'แพรวตอบไปแล้ว เมื่อกี้ถามว่าอะไรนะ'),
    ('Jasper, cake still counts as breakfast.', 'แจสเปอร์ เค้กก็นับเป็นมื้อเช้าได้แหละเนอะ'),
    ('The exhibition is accepting submissions.', 'นิทรรศการเปิดรับผลงานแล้วค่ะ'),
    ('The cat has already claimed the flower box.', 'ดอกไม้เอาไปเลย กล่องนี้แมวจอง'),
    ('That dragonfly deserves its own gallery.', 'แมลงปอตัวนั้นต้องได้ห้องจัดแสดงส่วนตัวแล้วนะ'),
    ('We’re one tiny boat away from a vacation.', 'ขาดแค่เรือลำเดียวก็หนีไปเที่ยวกันได้แล้ว'),
    ('Beach or market? Say it on three.', 'ทะเลหรือตลาด นับสามแล้วตอบพร้อมกันนะ'),
    ('I see mountains. You see tiramisu.', 'คนอื่นเห็นภูเขา คู่นี้เห็นทีรามิสุ'),
    ('Somewhere, a pencil just panicked.', 'ดินสอแท่งนึงที่ไหนสักแห่ง เริ่มสั่นแล้ว'),
    ('Your table for two is ready. The cat makes three.', 'จองโต๊ะสองที่เหรอ ขอเก้าอี้ให้แมวอีกตัวสิ'),
    ('I missed that laugh. Do the thing with the pen.', 'คิดถึงเสียงหัวเราะอะ ไหนลองจับปากกาซิ'),
    ('Jasper, the eraser asked for a day off.', 'แจสเปอร์ วันนี้ยางลบขอลาพักร้อนนะ'),
    ('Praew, save one of those nines for me.', 'แพรว เก็บเก้าแต้มไว้ให้แมวบ้างนะ'),
    ('Nothing says friendship like a brutally honest four.', 'สนิทกันนะ ถึงได้กล้าให้สี่คะแนนไง'),
    ('I washed my paws for this.', 'แมวล้างอุ้งเท้ามารอแล้วนะ'),
    ('One little line and we’re in trouble again.', 'ขีดเดียวเท่านั้นแหละ ได้เรื่องอีกแน่'),
    ('The submarine is here. We forgot the ocean.', 'เรือดำน้ำมาแล้ว ลืมเอาทะเลมาด้วย'),
    ('Pizza again? Nobody is complaining.', 'พิซซ่าอีกแล้วเหรอ ไม่เห็นมีใครบ่นสักคำ'),
    ('The ducks heard you two were back. They’re hiding.', 'เป็ดรู้ว่าคู่นี้กลับมาแล้ว พากันหลบหมดเลย'),
    ('I’ll trade you a perfect ten for a prawn.', 'ขอกุ้งตัวนึง เดี๋ยวแมวให้เต็มสิบ'),
    ('Someone tell the Hall of Shame to make room.', 'ฝากหอภาพพังขยับกรอบหน่อย แขกมาแล้ว'),
    ('Two artists. Still sharing one brain.', 'ศิลปินสองคน สมองก็ยังใช้ร่วมกันเหมือนเดิม'),
    ('Jasper and Praew, the world’s smallest art club.', 'ชมรมศิลปะของแจสเปอร์กับแพรว สมาชิกสองคน แมวหนึ่งตัว'),
    ('I put the kettle on. This could take eight rounds.', 'ตั้งน้ำชารอแล้ว กว่าจะจบแปดรอบน่าจะได้หลายกา'),
    ('No peeking. Yes, I mean you, Jasper.', 'ห้ามแอบดูนะ ใช่จ้ะ แจสเปอร์ พูดกับเธอนั่นแหละ'),
    ('Is it a whale? Sorry, force of habit.', 'วาฬใช่ไหม อุ๊ย ยังไม่เริ่มเลย ปากไวไปหน่อย'),
    ('Save me the corner piece of carrot cake.', 'เค้กแครอตชิ้นมุม ๆ นั่นของแมวนะ'),
    ('Your suitcase is going places. Probably sideways.', 'กระเป๋าพร้อมเดินทางแล้ว ล้อจะไปทางไหนอีกเรื่อง'),
    ('I zoomed in 500%. Still voting chocolate.', 'ซูมห้าร้อยเปอร์เซ็นต์แล้ว ยืนยันคำเดิม ช็อกโกแลต'),
    ('The pond is quiet. Suspiciously quiet.', 'บ่อปลาเงียบแปลก ๆ สองคนนี้คิดจะทำอะไรกัน'),
    ('You made it. My tail’s doing that thing again.', 'มาแล้วเหรอ หางแมวกระดิกเองอีกแล้วเนี่ย'),
    ('Praew, I kept your side of the pond warm.', 'แพรว แมวนอนอุ่นที่ริมบ่อไว้ให้แล้ว'),
    ('A medal for the artist. A helmet for the critic.', 'คนวาดได้เหรียญ คนวิจารณ์เอาหมวกกันน็อกไปนะ'),
    ('I’d recognize that crooked heart anywhere.', 'หัวใจเบี้ยว ๆ แบบนี้ เห็นที่ไหนก็จำได้'),
    ('There you are. Now it’s my favorite part of the day.', 'มากันครบแล้ว ถึงช่วงโปรดของแมวสักที'),
]
callbacks = [
    ('bus|turtle', 'The defense would like to point out the wheels.', 'ขอให้ศาลดูที่ล้อด้วยค่ะ เต่าอะไรมีล้อ'),
    ('shark|whale', 'Two seconds left. A fish finally hires a fin.', 'เหลือสองวิ เพิ่งติดครีบให้ปลา ตอนนี้เป็นฉลามแล้วจ้า'),
    ('submarine', 'Water sold separately.', 'เรือดำน้ำรุ่นนี้ น้ำต้องซื้อแยกนะ'),
    ('gloves', 'How did anyone guess those gloves?', 'ทายถุงมือถูกได้ไง ยังงงอยู่เลย'),
    ('veil', 'Save this one for the exhibition.', 'รูปนี้จองผนังนิทรรศการเลยนะ'),
    ('dragonfly', 'A dragonfly this good reveals the real artist.', 'เห็นแมลงปอตัวนี้ ก็รู้เลยว่าใครเป็นศิลปินตัวจริง'),
    ('banana', 'Objection withdrawn if it’s baked into a cake.', 'ค้านไว้ก่อน แต่ถ้าอบเป็นเค้กก็ยอมนะ'),
    ('pizza', 'Pineapple or no pineapple? Choose carefully.', 'ใส่สับปะรดหรือไม่ใส่ คิดดี ๆ ก่อนตอบ'),
    ('duck|sheep', 'Family meeting. Are we naming it or seasoning it?', 'ตกลงจะตั้งชื่อหรือจะหมักเครื่องแกง เอาให้แน่'),
    ('roses|bouquet', 'Beautiful. Now where’s the frying pan?', 'ช่อสวยขนาดนี้ ชุบแป้งทอดเลยไหม'),
    ('suitcase', 'Seven kilos, and six of them are snacks.', 'เจ็ดกิโล เป็นขนมไปแล้วหก'),
    ('cake|chocolate', 'Zoom in 500% before you call that cake.', 'ซูมอีกห้าร้อยเปอร์เซ็นต์ก่อน ค่อยตอบว่าเค้กหรือช็อกโกแลต'),
    ('koi', 'One pond, two people with the same idea.', 'บ่อเดียวกัน ฝันตรงกันสองคนเลย'),
    (
        'beach|market',
        'Both of you picked what you thought the other wanted.',
        'ต่างคนต่างเดาใจ สุดท้ายคนหนึ่งอยู่ตลาด อีกคนอยู่ทะเล',
    ),
    ('mountain', 'Mountains? We both saw tiramisu.', 'เห็นภูเขากันไหม คู่นี้เห็นแต่เค้ก'),
    ('pillow', 'The box said flowers. The cat had other plans.', 'หน้ากล่องเขียนว่าดอกไม้ เปิดมาเจอแมวซะงั้น'),
]


def remember_theme(s):
    r = s['r']
    seen = s.setdefault('tributes', [])
    if len(seen) >= 2:
        return
    answer = r['opts'][r['key']].lower().split()
    for i, (terms, en, th) in enumerate(callbacks):
        if i in seen or not any(t in answer for t in terms.split('|')):
            continue
        if i < 6 or (int(s['match'][:8], 16) + r['round']) % 2 == 0:
            seen.append(i)
            r['tribute'] = i
        break


postcards = [
    ('The roses wilted. We still have the drawings.', 'กุหลาบโรยแล้ว แต่รูปที่เราวาดด้วยกันยังอยู่นะ'),
    ('Two pens. The same laugh.', 'ปากกาคนละด้าม แต่เราหัวเราะพร้อมกัน'),
    ('The koi asked for a portrait. This one’s for you.', 'ปลาคาร์ปขอให้วาดรูปให้ รูปนี้ฝากเธอนะ'),
    ('Keep rowing. We can take turns.', 'พายไปเรื่อย ๆ นะ เหนื่อยก็ผลัดกันพาย'),
]
