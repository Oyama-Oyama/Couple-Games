import json, os, glob, re
root='app/src/main/assets/content'
langs=['en','zh','zh_tw','ja','ko','es','fr','pt']
files=['decks.json','couple_quiz.json','date_planner.json','draw_words.json','extreme_modes.json','fate_cubes.json','generator_templates.json','intimate_modes.json','party_duel.json','roleplay_scenarios.json','scratch_cards.json','sealed_letter.json','depth_pack.json','growth_hub.json','board_themes.json']
def walk(o,path=''):
    if isinstance(o,dict):
        for k,v in o.items(): yield from walk(v,path+'.'+k)
    elif isinstance(o,list):
        for i,v in enumerate(o): yield from walk(v,path+f'[{i}]')
    elif isinstance(o,str):
        yield path,o
for f in files:
    print('==',f)
    for lang in langs:
        p=os.path.join(root,lang,f)
        try:
            d=json.load(open(p,encoding='utf-8'))
        except Exception as e:
            print(' ',lang,'BAD',e); continue
        empt=sum(1 for path,s in walk(d) if s.strip()=='')
        total=sum(1 for _ in walk(d))
        # count dict nodes with 'id'
        def cnt(o):
            n=0
            if isinstance(o,dict):
                if 'id' in o: n+=1
                for v in o.values(): n+=cnt(v)
            elif isinstance(o,list):
                for v in o: n+=cnt(v)
            return n
        print(f'  {lang}: ids={cnt(d)} empties={empt}/{total} top={list(d.keys()) if isinstance(d,dict) else type(d)}')
