"""Generate retaining wall geometry from existing encrypted V09 collision input."""
from pathlib import Path
import csv,json,math,sys
import numpy as np
from collections import Counter
OUTLINE=np.array([(183.5,-152),(183.5,-15),(91,-15),(91,3),(100,3),(100,11),(91,11),(91,12),(23,12),(23,30),(-23,30),(-23,12),(-91,12),(-91,11),(-100,11),(-100,3),(-91,3),(-91,-15),(-183.5,-15),(-183.5,-152)],float)
A=np.array([-1200.,-35.]);th=math.radians(140.5);R=np.array([[math.cos(th),-math.sin(th)],[math.sin(th),math.cos(th)]])
GRADE=49.57;BASE=49.6;WIDTH=.30;GUARD=1.0;OPEN=(-100.5,-97.5)
def generate(root,out):
    root=Path(root);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    tri=np.concatenate([np.load(p,allow_pickle=False)['triangles_local_xyz'] for p in sorted((root/'collision_source').glob('*.npz'))]);lo=tri.min(1);hi=tri.max(1)
    survey=list(csv.DictReader((root/'survey_collision_crosscheck.csv').open()));assert len(survey)==589
    xy=(np.array([[float(q['x']),float(q['y'])] for q in survey])-A)@R;zs=np.array([float(q['survey']) for q in survey])
    def ground(x,y):
        ids=np.flatnonzero((lo[:,0]<=x+1e-6)&(hi[:,0]>=x-1e-6)&(lo[:,1]<=y+1e-6)&(hi[:,1]>=y-1e-6));a=tri[ids];v=a[:,1]-a[:,0];w=a[:,2]-a[:,0];det=v[:,0]*w[:,1]-v[:,1]*w[:,0];ok=np.abs(det)>1e-10;a=a[ok];v=v[ok];w=w[ok];det=det[ok];dx=x-a[:,0,0];dy=y-a[:,0,1];u=(dx*w[:,1]-dy*w[:,0])/det;t=(v[:,0]*dy-v[:,1]*dx)/det;ok=(u>=-1e-5)&(t>=-1e-5)&(u+t<=1+1e-5);h=(a[:,0,2]+u*v[:,2]+t*w[:,2])[ok]
        assert len(h),(x,y,'missing boundary ground');target=zs[np.argmin(np.sum((xy-[x,y])**2,axis=1))];return float(h[np.argmin(abs(h-target))])
    d=np.roll(OUTLINE,-1,axis=0)-OUTLINE;length=np.linalg.norm(d,axis=1);norm=np.column_stack((d[:,1],-d[:,0]))/length[:,None];profiles=[]
    for e,(a,b) in enumerate(zip(OUTLINE,np.roll(OUTLINE,-1,axis=0))):
        n=math.ceil(length[e]/.5);p=np.linspace(a,b,n+1);h=np.array([ground(*(v+norm[e]*.025)) for v in p]);inner=p-norm[e]*WIDTH;inner[0]=p[0]-(norm[e-1]+norm[e])*WIDTH;inner[-1]=p[-1]-(norm[e]+norm[(e+1)%len(norm)])*WIDTH
        profiles.append((p,inner,h))
    for e,(p,q,h) in enumerate(profiles):
        prior=profiles[e-1][2][-1];assert abs(h[0]-prior)<.5,('corner ground discontinuity',e,h[0],prior)
    rows=[];meshes={};opening=[]
    for e,(p,q,h) in enumerate(profiles):
        prev=profiles[e-1][2][-1];nxt=profiles[(e+1)%len(profiles)][2][0];upper=np.maximum(h,GRADE)+GUARD;lower=np.minimum(h,GRADE)-.35
        upper[0]=max(upper[0],prev+GUARD);lower[0]=min(lower[0],prev-.35);upper[-1]=max(upper[-1],nxt+GUARD);lower[-1]=min(lower[-1],nxt-.35)
        spans=[];start=0
        for i in range(len(p)-1):
            omit=e==19 and p[i,0]>=OPEN[0]-1e-6 and p[i+1,0]<=OPEN[1]+1e-6
            if omit:
                opening.append((float(p[i,0]),float(h[i]-GRADE),float(h[i+1]-GRADE)))
                if i>start:spans.append((start,i))
                start=i+1
            elif i-start>=64:spans.append((start,i));start=i
        if start<len(p)-1:spans.append((start,len(p)-1))
        for k,(a,b) in enumerate(spans):
            name=f'bd9_ret_{e:02}_{k:02}';verts=[];faces=[]
            for i in range(a,b+1):
                verts += [[*p[i],lower[i]-BASE],[*q[i],lower[i]-BASE],[*p[i],upper[i]-BASE],[*q[i],upper[i]-BASE]]
            for j in range(b-a):
                l=j*4;r=l+4
                for x,y,z,w in [(l,r,r+2,l+2),(l+1,l+3,r+3,r+1),(l+2,r+2,r+3,l+3),(l,l+1,r+1,r)]:faces += [[x,y,z],[x,z,w]]
            last=(b-a)*4;faces += [[0,2,3],[0,3,1],[last,last+1,last+3],[last,last+3,last+2]]
            v=np.array(verts);f=np.array(faces);cross=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);assert np.min(np.linalg.norm(cross,axis=1))>1e-6
            edges=Counter(tuple(sorted((i,j))) for face in f for i,j in zip(face,np.roll(face,-1)));assert set(edges.values())=={2}
            center=np.array([(v[:,0].min()+v[:,0].max())/2,(v[:,1].min()+v[:,1].max())/2,0]);local=v-center
            np.savez_compressed(out/(name+'.npz'),vertices=local,faces=f,origin=center)
            rows.append(dict(name=name,edge=e,vertices=len(v),triangles=len(f),origin=center.tolist(),local_bounds=[v.min(0).tolist(),v.max(0).tolist()]))
        for i in range(len(p)):meshes[e,i]=[float(p[i,0]),float(p[i,1]),float(h[i])]
    assert len(opening)==6 and max(abs(v) for row in opening for v in row[1:])<.08,opening
    result=dict(status='SOURCE_ONLY_DO_NOT_INSTALL',ground_samples=len(meshes),wall_modules=len(rows),wall_triangles=sum(r['triangles'] for r in rows),max_fill_m=GRADE-min(v[2] for v in meshes.values()),max_cut_m=max(v[2] for v in meshes.values())-GRADE,opening_local_x=list(OPEN),opening_local_y=-152,opening_max_grade_delta_m=max(abs(v) for r in opening for v in r[1:]),guard_height_m=GUARD,wall_width_m=WIDTH,models=rows)
    assert result['ground_samples']==2288 and result['wall_modules']==48 and result['wall_triangles']==18288
    (out/'seam_report.json').write_text(json.dumps(result,indent=2));print('SEAM SOURCE VERIFIED',flush=True);return result
if __name__=='__main__':generate(sys.argv[1],sys.argv[2])
