"""Erfundene Demo-Daten für Screenshots (Dienst mit FACENDIA_INGRESS_PORT=18100, Benutzer „demo“).

Aufruf: python seed.py <pfad>/facendia_dienst/web/catalog_de.json
"""
import json,sys,urllib.request,datetime as dt,itertools
B='http://127.0.0.1:18100/ui/api/'
def call(m,p,d=None):
    q=urllib.request.Request(B+p,method=m,data=json.dumps(d).encode() if d is not None else None,headers={'Content-Type':'application/json','X-Remote-User-Name':'demo','Sec-Fetch-Site':'same-origin'})
    return json.load(urllib.request.urlopen(q))
c=itertools.count(1)
def put(t,i,**f): return call('PUT',f'{t}/{i}',f)
T=dt.date.today(); D=lambda n:(T+dt.timedelta(n)).isoformat()
ms=lambda n,h=9:int(dt.datetime.combine(T+dt.timedelta(n),dt.time(h)).timestamp()*1000)
kat=json.load(open(sys.argv[1],encoding='utf-8'))
put('shopping_lists','l1',name='Einkaufsliste',sortOrder=0); put('shopping_lists','l2',name='Drogerie',sortOrder=1); put('shopping_lists','l3',name='Baumarkt',sortOrder=2)
import re
flat={}
def geh(o,k=''):
    if isinstance(o,dict):
        n=o.get('name'); 
        if isinstance(n,str) and any(x in o for x in('symbol','emoji','icon')): flat[n]=(o.get('symbol') or o.get('emoji') or o.get('icon'),o.get('category') or k)
        for a,b in o.items(): geh(b,o.get('name') if isinstance(o.get('name'),str) else k)
    elif isinstance(o,list):
        for b in o: geh(b,k)
geh(kat); print(len(flat),list(flat.items())[:6])
def art(l,n,q='',ok=False,note='',**x):
    s=flat.get(n) or {'Nudeln':('🍝','')}.get(n,('',''))
    if not s[0]: print('ohne Symbol',n)
    put('list_items',f'i{next(c)}',listId=l,name=n,quantity=q,note=note,symbol=s[0] or '',category=s[1] or '',checked=ok,**x)
for a in [('Milch','2 l'),('Haferflocken','500 g'),('Äpfel','1 kg'),('Tomaten','800 g'),('Vollkornbrot','1'),('Rote Linsen','250 g'),('Karotten','500 g'),('Zwiebeln','3'),('Naturjoghurt','500 g'),('Walnüsse','200 g'),('Olivenöl','1'),('Kaffee','500 g')]: art('l1',*a)
for a in [('Bananen','6'),('Butter','250 g'),('Eier','10'),('Kartoffeln','2 kg'),('Mineralwasser','1 Kasten'),('Nudeln','500 g'),('Paprika','3'),('Käse','200 g')]: art('l1',*a,ok=True)
for a in [('Zahnpasta','1'),('Shampoo','1'),('Toilettenpapier','1')]: art('l2',*a)
for i,(t,n,d,r,ok) in enumerate([('Filter der Dunstabzugshaube reinigen','',0,'MONTHLY',False),('Papiertonne rausstellen','Abholung am nächsten Morgen',1,'WEEKLY',False),('Balkonpflanzen gießen','',2,'WEEKLY',False),('Heizkörper entlüften','Schlüssel liegt im Werkzeugkasten',5,'',False),('Regal im Flur anbringen','',None,'',False),('Glühlampe im Keller tauschen','',-1,'',True)]):
    put('todos',f't{i}',title=t,note=n,dueAt=ms(d,18) if d is not None else None,repeat=r,done=ok)
R=[('r1','Rote-Linsen-Suppe',4,35,[(250,'g','Rote Linsen'),(500,'g','Karotten'),(2,'','Zwiebeln'),(400,'g','Tomaten'),(1,'l','Gemüsebrühe'),(2,'EL','Olivenöl'),(1,'TL','Kreuzkümmel')],'1. Zwiebeln würfeln und im Öl glasig braten.\n2. Karotten in Scheiben schneiden und kurz mitbraten.\n3. Linsen, Tomaten und Brühe zugeben und 20 Minuten köcheln lassen.\n4. Mit Kreuzkümmel, Salz und Pfeffer abschmecken.'),
('r2','Ofengemüse mit Kräuterquark',2,45,[(600,'g','Kartoffeln'),(2,'','Paprika'),(1,'','Zucchini'),(250,'g','Magerquark'),(1,'Bund','Schnittlauch'),(2,'EL','Olivenöl')],'1. Gemüse in Stücke schneiden und mit Öl mischen.\n2. Bei 200 °C etwa 35 Minuten backen.\n3. Quark mit Schnittlauch verrühren und dazu reichen.'),
('r3','Haferbrei mit Apfel und Nüssen',1,10,[(60,'g','Haferflocken'),(250,'ml','Milch'),(1,'','Apfel'),(20,'g','Walnüsse')],'1. Haferflocken in der Milch aufkochen und quellen lassen.\n2. Apfel würfeln, mit den Nüssen darübergeben.'),
('r4','Vollkornnudeln mit Tomatensoße',3,25,[(300,'g','Nudeln'),(800,'g','Tomaten'),(1,'','Zwiebeln'),(2,'EL','Olivenöl')],'1. Zwiebel anbraten, Tomaten zugeben, 15 Minuten köcheln.\n2. Nudeln kochen und mit der Soße mischen.'),
('r5','Kichererbsen-Salat',2,15,[(1,'Dose','Kichererbsen'),(1,'','Gurke'),(200,'g','Tomaten'),(100,'g','Feta')],'Alles klein schneiden, mischen und mit Öl und Zitrone anmachen.')]
for i,t,s,m,z,a in R:
    put('recipes',i,title=t,servings=s,totalMinutes=m,instructions=a)
    for k,(n,u,x) in enumerate(z): put('recipe_ingredients',f'{i}z{k}',recipeId=i,text=' '.join(str(y) for y in(n,u,x) if y!=''),amount=n,unit=u,name=x,sortOrder=k)
P=[(-1,'FRUEH','r3',''),(-1,'ABEND','r4',''),(-2,'MITTAG','r5',''),(-2,'ABEND',None,'Kartoffelsuppe'),(-3,'FRUEH',None,'Müsli'),(-3,'ABEND','r2',''),(0,'FRUEH','r3',''),(0,'MITTAG','r5',''),(0,'ABEND','r1',''),(1,'FRUEH','r3',''),(1,'ABEND','r2',''),(2,'MITTAG','r5',''),(2,'ABEND','r4',''),(3,'FRUEH','r3',''),(3,'ABEND','r5',''),(4,'ABEND','r4',''),(5,'MITTAG','r1',''),(6,'ABEND','r2','')]
for k,(n,s,rz,x) in enumerate(P): put('meal_plan',f'p{k}',date=D(n),slot=s,recipeId=rz,text=x,servings=2)
for k,(n,st,ct,q,u,d) in enumerate([('Milch','Markt am Eck',115,1,'l',-20),('Milch','Markt am Eck',109,1,'l',-6),('Haferflocken','Markt am Eck',89,500,'g',-12),('Butter','Supermarkt Nord',219,250,'g',-15),('Butter','Markt am Eck',199,250,'g',-3),('Kaffee','Supermarkt Nord',649,500,'g',-9),('Walnüsse','Supermarkt Nord',299,200,'g',-9)]): put('price_entries',f'pr{k}',name=n,store=st,priceCents=ct,quantity=q,unit=u,date=D(d))
put('foods','EIGEN:1',name='Müslimischung ohne Zucker',brand='',kcal=372,proteinG=12,fatG=9,sfaG=1.4,carbsG=56,sugarG=4,fiberG=11,saltG=0.02,portionG=60)
for k,(s,n,g,v) in enumerate([('FRUEH','Haferbrei mit Apfel und Nüssen',380,(520,17,20,5,54,24,8,12,0.3)),('MITTAG','Kichererbsen-Salat',320,(430,18,19,7,42,8,12,25,1.4)),('SNACK','Naturjoghurt',150,(98,5,5,3.2,7,7,0,17,0.15))]):
    put('diary_entries',f'd{k}',recipeId={'FRUEH':'r3','MITTAG':'r5'}.get(s),date=D(0),meal=s,name=n,grams=g,**dict(zip(('kcal','proteinG','fatG','sfaG','carbsG','sugarG','fiberG','cholesterolMg','saltG'),v)))
for k,(n,w) in enumerate([(-60,80.4),(-45,80.1),(-30,79.6),(-18,79.7),(-8,79.1),(-1,78.8)]): put('body_measurements',f'b{k}',type='GEWICHT',value=w,unit='kg',at=ms(n,7))
