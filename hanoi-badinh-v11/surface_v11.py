"""Deterministic material-specific diffuse textures, not upscaled 4x4 swatches."""
import hashlib
import numpy as np
def surface(name,color):
    key=name.casefold()
    n=512 if any(x in key for x in ('grass','leaf','stone','pav','brick','trunk','wood','lang','carpet')) else 256
    rng=np.random.default_rng(int.from_bytes(hashlib.sha256(name.encode()).digest()[:8],'little'))
    y,x=np.mgrid[:n,:n].astype(np.float32)/n
    def noise(k):
        p=rng.normal(0,1,(k,k)).astype(np.float32)
        xx=x*k;yy=y*k; ix=xx.astype(int);iy=yy.astype(int);fx=xx-ix;fy=yy-iy
        fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy)
        return (1-fy)*((1-fx)*p[iy%k,ix%k]+fx*p[iy%k,(ix+1)%k])+fy*((1-fx)*p[(iy+1)%k,ix%k]+fx*p[(iy+1)%k,(ix+1)%k])
    low=noise(8);fine=noise(96);medium=noise(32)
    c=np.clip(np.asarray(color[:3],dtype=np.float32),.035,.95)
    c=np.where(c<=.0031308,c*12.92,1.055*np.power(c,1/2.4)-.055)
    tint=np.ones((n,n,3),dtype=np.float32)
    if 'grass' in key:
        grain=np.sin(2*np.pi*(x*127+y*59)+medium*2.1)
        q=.10*low+.095*medium+.065*fine+.04*grain
        tint[:,:,0]+=.035*medium;tint[:,:,2]-=.07*medium
    elif 'leaf' in key:
        q=.15*low+.16*medium+.07*fine
        tint[:,:,0]+=.05*medium;tint[:,:,2]-=.05*medium
    elif 'pav' in key or 'brick' in key:
        rows=y*4;cols=x*4+.5*(np.floor(rows)%2)
        dist=np.minimum(np.minimum(rows%1,1-rows%1),np.minimum(cols%1,1-cols%1))
        grout=np.clip((.035-dist)/.025,0,1)
        q=.045*low+.035*medium+.018*fine-.30*grout
    elif 'stone' in key or 'lang' in key:
        veins=np.exp(-((np.sin(2*np.pi*(x+y)+low*.55))/.13)**2)
        q=.04*low+.036*medium+.027*fine+.04*veins
    elif 'wood' in key or 'trunk' in key:
        q=.07*low+.05*medium+.035*fine+.075*np.sin(2*np.pi*x*18+noise(8)*1.5)
    else:
        q=.025*low+.018*medium+.012*fine
    rgb=np.clip(c[None,None,:]*(1+q[:,:,None])*tint,0,1)
    # quantize subtle noise, keep coherent grain; avoid large random texture allocations
    rgb=np.rint(rgb*127)/127
    return np.concatenate((rgb,np.ones((n,n,1),np.float32)),axis=2).astype(np.float32)
