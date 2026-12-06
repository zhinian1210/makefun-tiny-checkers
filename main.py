# Tiny checkers engine (<=4,096 bytes): alpha-beta + capture extensions.
# Plays the house ladder through the env at MAKEFUN_ENV_URL:
# POST /game {} serves the game in play, POST /move {game, move} answers.
# Fixed node budget per move, never a clock: the same position always
# gets the same move, so a replay plays the same games.
import json,os,sys,urllib.request as R
U=os.environ["MAKEFUN_ENV_URL"].rstrip("/")
D=[(-1,-1),(-1,1),(1,-1),(1,1)]
N=[0]
BUD=13000
def post(p,b):
 q=R.Request(U+p,data=json.dumps(b).encode(),headers={"Content-Type":"application/json"})
 with R.urlopen(q) as r:return json.load(r)
def parse(pos):
 f=pos.split()[0];b={}
 for i,ch in enumerate(f):
  if ch!=".":b[(i//4)*8+(i%4)*2+(i//4)%2]=ch
 return b
def jumps(b,side,s,p,path,out):
 r,c=divmod(s,8);fwd=1 if side=="b" else -1
 for dr,dc in D:
  if dr!=fwd and not p.isupper():continue
  r1,c1,r2,c2=r+dr,c+dc,r+2*dr,c+2*dc
  if 0<=r2<8 and 0<=c2<8:
   j=r1*8+c1;k=r2*8+c2;q=b.get(j)
   if q and q.lower()!=side and k not in b:
    b2=dict(b);del b2[j];del b2[s]
    np="B" if p=="b" and r2==7 else "W" if p=="w" and r2==0 else p
    b2[k]=np
    if np!=p:out.append(path+[k])
    else:
     sub=[];jumps(b2,side,k,np,path+[k],sub)
     out.extend(sub if sub else [path+[k]])
def moves(b,side):
 caps=[]
 for s,p in list(b.items()):
  if p.lower()==side:
   o=[];jumps(b,side,s,p,[],o)
   for t in o:caps.append([s]+t)
 if caps:return caps
 out=[]
 for s,p in b.items():
  if p.lower()==side:
   r,c=divmod(s,8)
   ds=D if p.isupper() else [(1,-1),(1,1)] if side=="b" else [(-1,-1),(-1,1)]
   for dr,dc in ds:
    r1,c1=r+dr,c+dc
    if 0<=r1<8 and 0<=c1<8 and r1*8+c1 not in b:out.append([s,r1*8+c1])
 return out
def do(b,m):
 b=dict(b);p=b.pop(m[0])
 for a,z in zip(m,m[1:]):
  if abs(z-a)>9:b.pop((a+z)//2)
 e=m[-1]
 b[e]="B" if p=="b" and e>=56 else "W" if p=="w" and e<8 else p
 return b
def ev(b,side):
 s=0
 for q,p in b.items():
  r,c=divmod(q,8)
  if p.isupper():v=300
  else:
   v=100+(r if p=="b" else 7-r)*6
   if 2<=c<=5 and 3<=r<=4:v+=5
   if p=="b" and r==0 or p=="w" and r==7:v+=7
  s+=v if p.lower()=="b" else -v
 return s if side=="b" else -s
def search(b,side,d,a,be):
 N[0]+=1
 if N[0]>BUD:return ev(b,side)
 ms=moves(b,side)
 if not ms:return -100000+d
 cap=abs(ms[0][1]-ms[0][0])>9
 if d==0 and not cap:return ev(b,side)
 ms.sort(key=lambda m:-len(m))
 o="w" if side=="b" else "b";best=-10**9
 for m in ms:
  v=-search(do(b,m),o,d-1 if d>0 else 0,-be,-a)
  if v>best:best=v
  if best>a:a=best
  if a>=be:break
 return best
def seq(name):
 return [(int(name[i+1])-1)*8+ord(name[i])-97 for i in range(0,len(name),2)]
def best(b,side,legal):
 o="w" if side=="b" else "b";bm=legal[0];N[0]=0;order=list(legal)
 for depth in (3,4,5,6,7,8,9,10,12,14,16):
  bb=-10**9;cb=None;sc={}
  for name in order:
   v=-search(do(b,seq(name)),o,depth-1,-10**9,10**9)
   sc[name]=v
   if v>bb:bb=v;cb=name
   if N[0]>BUD:break
  if N[0]>BUD:break
  bm=cb;order.sort(key=lambda n:-sc[n])
 return bm
while True:
 g=post("/game",{})
 if g.get("status")=="done":break
 while g.get("status")=="your_move":
  pos=g["position"]
  g=post("/move",{"game":g["game"],"move":best(parse(pos),pos.split()[1],g["legal_moves"])})
print("done",file=sys.stderr)
