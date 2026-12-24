# sky picture (8k EXR) -> hdri/fire_c.npy (8192 x 4096, half floats, the sunset in the middle, top row first) and hdri/fire_2k_c.npy (2048 x 1024), which lights the film.  src/r -s src/sky_small.py
import bpy,numpy as np
D='/tmp/vedra/film/hdri/'; im=bpy.data.images.load(D+'fire_8k.exr'); w,h=im.size; a=np.empty(w*h*im.channels,np.float32); im.pixels.foreach_get(a); a=a.reshape(h,w,-1)[::-1,:,:3]
a=np.roll(a,w//2-5434,1).astype(np.float16); np.save(D+'fire_c.npy',a); s=a.astype(np.float32).reshape(h//4,4,w//4,4,3).mean((1,3)); np.save(D+'fire_2k_c.npy',s); print(a.shape,s.shape,float(a.max()),s.mean((0,1)))
