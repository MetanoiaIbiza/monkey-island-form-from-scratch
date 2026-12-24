# reads the 16k picture once and keeps the part the camera can see: 110 degrees wide (62 left to 48 right of the sunset), 4 below to 58 degrees above the horizon, float16, 45.5 px per degree. Run: src/r -s parts/sky/crop16.py
import bpy,numpy as np,time
D='/tmp/vedra/film/parts/sky/'; t=time.time()
im=bpy.data.images.load(D+'src16/sky16k.exr'); w,h=im.size; print(w,h,im.channels,im.is_float,flush=True)
a=np.empty(w*h*im.channels,np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); a=a.reshape(h,w,-1); print(round(time.time()-t,1),flush=True)
c=5434*2; p=w/360; hz=h//2; x=(np.arange(c-round(62*p),c+round(48*p)))%w
s=a[::-1][hz-round(58*p):hz+round(4*p)][:,x][:,:,:3]; s=np.clip(s,0,6e4).astype(np.float16); np.save(D+'crop16.npy',s); print(s.shape,s.nbytes/1e6,float(s.max()),round(time.time()-t,1),flush=True)
