# Sources of the sky
- "The Sky Is On Fire" by Greg Zaal, Poly Haven, licence CC0 (public domain): https://polyhaven.com/a/the_sky_is_on_fire
  - light and reflections: 8k version, made smaller by src/sky_small.py to hdri/fire_2k_c.npy (colours unchanged)
  - picture for the camera: 16k EXR (245 390 723 bytes) from dl.polyhaven.org, loaded to parts/sky/src16/, cut by crop16.py to crop16.npy, finished by bake.py to view.npy, sharpened less by bake2.py to view2.npy
- haze.npy: colours of the same picture along the horizon (haze.py)
- everything else is own code
