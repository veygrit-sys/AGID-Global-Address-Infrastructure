"""Synthetic grid experiment. Only the standard library is needed."""
import json,sys
from pathlib import Path
from random import Random
from hashlib import sha256

def H(b):return sha256(b).digest()

def cell(x,y):
    return sum((((y>>j)&1)*2+((x>>j)&1))<<(2*j) for j in range(6))

def pyramid(data,b):
    L=[{j:H(b'L'+v) for j,v in enumerate(data)}]
    while len(L[-1])>1:
        row=L[-1]
        assert len(row)%b==0
        L.append({i:H(b'N'+b''.join(row[i*b+j] for j in range(b)))
                  for i in range(len(row)//b)})
    return L

def proof(L,b,keys):
    a=set(keys)
    side={}
    for d,row in enumerate(L[:-1]):
        parents={i//b for i in a}
        for p in parents:
            for j in range(b):
                k=p*b+j
                if k not in a:side[d,k]=row[k]
        a=parents
    return side

def verify(L,b,chosen,side):
    row={i:H(b'L'+x) for i,x in chosen.items()}
    seen=0
    counts=[]
    for d in range(len(L)-1):
        parents={i//b for i in row}
        counts.append(b*len(parents)-len(row))
        for i in list(parents):
            for j in range(i*b,(i+1)*b):
                if j not in row:
                    row[j]=side[d,j]
                    seen+=1
        row={p:H(b'N'+b''.join(row[p*b+i] for i in range(b))) for p in parents}
    assert seen==len(side)==sum(counts) and row==L[-1]
    return counts

def run():
    assert {cell(x,y) for x in range(64) for y in range(64)}==set(range(4096))
    data=[i.to_bytes(4,'big') for i in range(4096)]
    edited=data[:]
    for y in range(24,32):
        for x in range(24,32):edited[cell(x,y)]=b'v2'+data[cell(x,y)]
    rng=Random(124)
    groups=[]
    for w in [1,2,4,8,16]:
        for pattern in ['aligned','shift','scattered']:
            for n in range(8):
                s=(5*n)%(64//w)*w
                t=(n*3)%(64//w)*w
                if pattern=='scattered':Q=rng.sample(range(4096),w*w)
                else:
                    dx=int(pattern=='shift')
                    Q=[cell((x+s+dx)%64,(y+t+dx)%64) for x in range(w) for y in range(w)]
                groups.append((w,pattern,n,Q))
    results=[]
    for b in (2,4,8,16,64):
        L=pyramid(data,b)
        R=pyramid(edited,b)
        changed=sum(sum(h!=L[d][i] for i,h in row.items()) for d,row in enumerate(R[1:],1))
        for w,pat,n,Q in groups:
            old=proof(L,b,Q)
            new=proof(R,b,Q)
            verify(L,b,{i:data[i] for i in Q},old)
            cnt=verify(R,b,{i:edited[i] for i in Q},new)
            assert len(new)==b-len(Q)+(b-1)*sum(len({i//(b**d) for i in Q})
                         for d in range(1,len(R)-1))
            results.append(dict(arity=b,pattern=pat,width=w,trial=n,siblings=len(new),
                    payload_B=32*len(new),fresh=sum(v!=old[k] for k,v in new.items()),
                    updated_internal=changed,depth=len(cnt)))
    assert len(results)==600
    for idx in range(120):
        costs=[r['siblings'] for r in results[idx::120]]
        assert costs[0]==min(costs)
    return results

if __name__=='__main__':
    r=run()
    for b in (2,4,8,16,64):
        print(b,[sum(x['siblings'] for x in r if x['width']==8 and x['arity']==b and x['pattern']==p)/8
                  for p in ('aligned','shift','scattered')],next(x['updated_internal'] for x in r if x['arity']==b))
    out=Path(__file__).with_name('results.json')
    raw=json.dumps(r,separators=(',',':'),sort_keys=True)+'\n'
    if '--write' in sys.argv:out.write_text(raw)
    assert out.read_text()==raw
    print('PASS',len(r))
