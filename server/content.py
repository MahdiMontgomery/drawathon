import random, re

# Original decks interleave four crossovers in positions 1,3,6,8.
offset = [0, 1, 0, 2, 0, 0, 3, 0, 4, 0]
groups = [
    'cat แมว|duck เป็ด|buffalo ควาย',
    'nose จมูก|foot เท้า|ear หู',
    'coffee กาแฟ|curry แกง|milk นม|soup ซุป',
    'burger เบอร์เกอร์|pizza พิซซ่า|taco ทาโก้|donut โดนัท',
    'tuk-tuk ตุ๊กตุ๊ก|train รถไฟ|boat เรือ|bus รถบัส',
    'helmet หมวกกันน็อก|boot รองเท้าบูต|sock ถุงเท้า',
    'hotel โรงแรม|mall ห้าง|temple วัด',
    'banana กล้วย|mango มะม่วง|durian ทุเรียน|pineapple สับปะรด',
    'giraffe ยีราฟ|mermaid นางเงือก|ghost ผี|robot หุ่นยนต์',
    'star ดาว|moon พระจันทร์|cloud เมฆ',
    'dragon มังกร|dinosaur ไดโนเสาร์|snake งู',
    'spoon ช้อน|fork ส้อม|knife มีด',
    'sleepy ง่วง|angry โมโห|sad เศร้า',
    'shark ฉลาม|crocodile จระเข้|octopus หมึกยักษ์',
]
types = [
    '1212133133',
    '5099462564',
    '2055236494',
    '5553551551',
    '5545150C51',
    '2556659520',
    '5055021500',
    '050982085D',
    '3333333333',
    '8030038848',
]
solo = {}


def choices(categories, words, i, j):
    row = categories[i].split('|')
    target = row[j + 1]
    if i in solo:
        # Hand-written categories. The ten answers are that category's own ten scenes.
        opts = row[1:]
        random.shuffle(opts)
        return row[0], opts, opts.index(target), words[solo[i] + j].rsplit(' ', 3)
    if i < 50 or i >= 60:
        d = (i + offset[j]) % 5
        base = i // 5 * 5

        def at(k):
            return categories[base + (d - offset[k]) % 5].split('|')[k + 1]

        subject = [c.split('|')[1 + j] for c in categories[base : base + 5] if c.split('|')[1 + j] != target]
        detail = [at(k) for k in range(10) if k != j]
        # The ten single decks between crossover packs use ten words each.
        word = words[base + d + (90 if i >= 60 else 0)].rsplit(' ', 3)
    else:
        word = words[50 + (i - 50) * 10 + j].rsplit(' ', 3)
        en, th = word[:2]
        subject = [
            f'{en.capitalize()} on a skateboard {th}บนสเกตบอร์ด',
            f'Winged {en} {th}ติดปีก',
            f'{en.capitalize()} in a cage {th}ในกรง',
            f'{en.capitalize()} under a rainbow {th}ใต้สายรุ้ง',
        ]
        detail = []
        for part in groups[int(types[i - 50][j], 16)].split('|'):
            a, b = part.split()
            if a in target.lower() or b in target:
                continue
            detail.append(
                re.sub(
                    r'\b' + en + r'\b', lambda m: a.capitalize() if m.start() == 0 else a, target, flags=re.I
                ).replace(th, b, 1)
            )
        if len(detail) < 3:
            detail.append(re.sub(r'\b' + en + r'\b', 'penguin', target, flags=re.I).replace(th, 'เพนกวิน', 1))
        special = {
            'Two clocks': 'Two watches นาฬิกาข้อมือสองเรือน|Two hourglasses นาฬิกาทรายสองอัน|Two suns พระอาทิตย์สองดวง',
            'Snoring on video': 'Snoring on a plane หลับกรนบนเครื่องบิน|Snoring at the airport หลับกรนที่สนามบิน|Snoring on a bus หลับกรนบนรถเมล์',
            'Sprinkler parade': 'Elephant parade ขบวนช้าง|Tuk-tuk parade ขบวนตุ๊กตุ๊ก|Cowboy parade ขบวนคาวบอย',
            'Split bill': 'Split passport ฉีกพาสปอร์ตครึ่งเล่ม|Split photo ฉีกรูปครึ่งใบ|Split menu ฉีกเมนูครึ่งแผ่น',
            'Ex at the window': 'Ex at the door แฟนเก่าที่ประตู|Ex at the bar แฟนเก่าที่บาร์|Ex at the altar แฟนเก่าที่แท่นแต่งงาน',
            'One missing shoe': 'One missing sock ถุงเท้าหายข้างหนึ่ง|One missing earring ต่างหูหายข้างหนึ่ง|One missing glove ถุงมือหายข้างหนึ่ง',
            'Fried egg taco': 'Fried shrimp taco ทาโก้กุ้งทอด|Fried rice taco ทาโก้ข้าวผัด|Fried chicken taco ทาโก้ไก่ทอด',
            'Kissing frogs': 'Kissing cats แมวจูบกัน|Kissing ducks เป็ดจูบกัน|Kissing sharks ฉลามจูบกัน',
            'Hot sauce IV': 'Milk IV น้ำเกลือนม|Coffee IV น้ำเกลือกาแฟ|Beer IV น้ำเกลือเบียร์',
            'Chili bouquet': 'Rose bouquet ช่อกุหลาบ|Shrimp bouquet ช่อกุ้ง|Bacon bouquet ช่อเบคอน',
            'Coffee in bed': 'Tea in bed ชาบนเตียง|Curry in bed แกงบนเตียง|Milk in bed นมบนเตียง',
        }
        title = target.split(' ' + re.search('[ก-๙]', target).group())[0]
        if title in special:
            detail = special[title].split('|')
        if title == 'Snoring on video':
            subject = ['Dancing on video เต้นในวิดีโอคอล', 'Eating on video กินในวิดีโอคอล', 'Kissing on video จูบในวิดีโอคอล']
        if en == 'drunk':
            subject = ['Drunk dancing เมาแล้วเต้น', 'Drunk cooking เมาแล้วทำกับข้าว', 'Drunk karaoke เมาแล้วร้องคาราโอเกะ']
    opts = [target] + random.sample(subject, 3) + random.sample(detail, 3)
    opts += random.sample([x for x in row[1:] if x not in opts], 3)
    random.shuffle(opts)
    return row[0], opts, opts.index(target), word


def add_groups(text, categories, words):
    # Keep the original 75 stable for existing rooms and old gallery cards.
    # Each later theme has 25 hand-written categories. A category is one line
    # =English title|Thai title, then ten lines English scene|Thai scene|word entry.
    decks = []
    for section in ('\n' + text.strip()).split('\n# ')[1:]:
        title, *packs = section.strip().split('\n=')
        icon, en, th = title.split('|')
        start = len(categories) if decks else 0
        if len(packs) != (25 if decks else 0):
            raise ValueError(title)
        for pack in packs:
            name, *rows = pack.strip().splitlines()
            cells = [row.split('|') for row in rows]
            if name.count('|') != 1 or len(cells) != 10 or any(len(c) != 3 for c in cells):
                raise ValueError(name)
            solo[len(categories)] = len(words)
            categories.append('|'.join([name.replace('|', ' ')] + [e + ' ' + t for e, t, _ in cells]))
            words.extend(c[2] for c in cells)
        decks.append(dict(icon=icon, name=[en, th], start=start, count=len(categories) - start))
    if len(decks) != 8:
        raise ValueError('Expected eight groups')
    return decks
