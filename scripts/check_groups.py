"""Lint content/groups.txt before building. Run: python3 scripts/check_groups.py [file]

Each theme after the Classics heading has 25 hand-written categories:
  =English title|Thai title
  English scene|Thai scene|english thai romanization thai-sound   (ten lines)
A file that holds a single theme can be checked on its own the same way."""
import json,re,sys,collections
from pathlib import Path
content=Path(__file__).resolve().parent.parent/'content'
path=Path(sys.argv[1]) if len(sys.argv)>1 else content/'groups.txt'
text=path.read_text()
thai=re.compile('[ก-๙]')
errors=[];warnings=[]
seen=collections.defaultdict(list)
# The 750 Classics answers must stay unique alongside the new ones.
if (content/'cards.json').exists():
 for row in json.loads((content/'cards.json').read_text()):
  for target in row.split('|')[1:]:seen[target.lower()].append('classics')
titles=collections.Counter();themes=[];frames=0;total=0
for section in ('\n'+text.strip()).split('\n# ')[1:]:
 head,*packs=section.strip().split('\n=')
 if head.count('|')!=2:errors.append(f'Bad heading: {head}')
 themes.append((head,len(packs)))
 for pack in packs:
  name,*rows=pack.strip().splitlines()
  where=name.split('|')[0]
  if name.count('|')!=1:errors.append(f'{where}: title needs English|Thai');continue
  a,b=name.split('|')
  if thai.search(a) or not thai.match(b.strip()[:1] or 'x'):errors.append(f'{where}: title languages are mixed up')
  titles[a.lower()]+=1
  if len(rows)!=10:errors.append(f'{where}: has {len(rows)} scenes, needs 10')
  english=collections.Counter();local=collections.Counter()
  for row in rows:
   cells=row.split('|')
   if len(cells)!=3:errors.append(f'{where}: "{row}" needs 3 fields');continue
   en,th,word=cells
   total+=1
   if not en or thai.search(en):errors.append(f'{where}: English side has Thai or is empty: {row}')
   if not thai.match(th):errors.append(f'{where}: Thai side must start with a Thai letter: {row}')
   if re.search('[<>&]',row):errors.append(f'{where}: avoid < > & in: {row}')
   if en!=en.strip() or th!=th.strip() or '  ' in row:errors.append(f'{where}: stray spaces in: {row}')
   parts=word.rsplit(' ',3)
   if len(parts)!=4 or not all(parts):errors.append(f'{where}: word entry needs 4 parts: {row}')
   else:
    if parts[0].lower() not in en.lower():errors.append(f'{where}: "{parts[0]}" is not in "{en}"')
    if parts[1] not in th:errors.append(f'{where}: "{parts[1]}" is not in "{th}"')
    if thai.search(parts[0]) or not thai.search(parts[1]) or thai.search(parts[2]) or not thai.search(parts[3]):errors.append(f'{where}: word entry order is english thai romanization thai-sound: {word}')
   english[en.lower()]+=1;local[th]+=1
   seen[(en+' '+th).lower()].append(where)
   if len(en)>38:warnings.append(f'{where}: long English ({len(en)}): {en}')
   if len(th)>34:warnings.append(f'{where}: long Thai ({len(th)}): {th}')
   if re.search(r'\b\w+ing (a|an|the) ',en):frames+=1
  for counter in (english,local):
   for value,count in counter.items():
    if count>1:errors.append(f'{where}: repeated answer "{value}"')
for key,places in seen.items():
 if len(places)>1:errors.append(f'Answer appears {len(places)} times ({", ".join(places)}): {key}')
for title,count in titles.items():
 if count>1:errors.append(f'Category title used {count} times: {title}')
full=len(themes)>1 or (themes and themes[0][1]==0)
if full:
 if len(themes)!=8:errors.append(f'Expected 8 headings, found {len(themes)}')
 for i,(head,count) in enumerate(themes):
  if count!=(25 if i else 0):errors.append(f'{head}: {count} categories, expected {25 if i else 0}')
else:
 for head,count in themes:
  if count!=25:errors.append(f'{head}: {count} categories, expected 25')
for line in warnings:print('note',line)
for line in errors:print('ERROR',line)
print(f'{path.name}: {len(themes)} headings, {sum(c for _,c in themes)} categories, {total} scenes, {len(errors)} errors, {len(warnings)} notes')
if total:print(f'Scenes shaped like "...ing a/an/the ...": {frames} of {total} ({100*frames//total}%)')
sys.exit(1 if errors else 0)
