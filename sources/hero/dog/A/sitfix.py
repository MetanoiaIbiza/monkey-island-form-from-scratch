"""small corrections of three shared clips (only in this export, the shared file stays as it is). In the shared clips the shoulder blades stay upright while the sitting trunk leans back by 55 degrees, so the elbows slide
22 cm back along the ribs and the skin of the breast folds over itself like a bag.
  sit: trunk, neck, blades and front paws take an upright stance, the dog looks up a little to its person.
  sit and pet: the hind legs lie closer to the trunk, knees and paws point more to the front.
  pet: otherwise only blades and front paws change. Hips, back, neck and head keep exactly the places of the shared clip, because the stroking hand of the person is fitted to them.
  run: the front paws are lifted later. In the shared clip the elbow rises up to 3.7 cm above the shoulder joint while the legs gather (no dog can do that, the upper arm then lies on the flank like a thin tube); now it stays below. The hind paws overtake a little outside of the front paws.
Off with SITFIX=0; it also switches itself off when the shared clips get other values."""
import os
OLD = dict(spine=-61, chest=-55, neck=-5, front=(.078, -.092)); NEW = dict(spine=-52, chest=-44, neck=-27, head=-8, front=(.076, -.160)); SCAP = (27, 27)
PET = dict(front=(.078, -.138)); PET_SCAP = (21, 17); HIND = dict(paw=(.122, .000), yaw=14, out=22); RUN = dict(lift=[(0, 0), (.12, .014), (.34, .040), (.62, .080), (.82, .045), (1., 0)], front=.046, hind=.072)
def add(m, rig):
    """m = module of the shared clips"""
    m.add_clips(rig); s = getattr(m, 'SIT', None)
    if os.environ.get('SITFIX', '1') == '1' and hasattr(m, 'G_F') and abs(m.G_F['lift'](.40) - .125) < 1e-6:
        lift, fl, hl = m.G_F['lift'], m.fore_leg, m.hind_leg; m.G_F['lift'] = m.Curve(RUN['lift']); o = lambda sd: 1 if sd == 'L' else -1
        m.fore_leg = lambda p, sd, paw, *a, **k: fl(p, sd, (o(sd) * RUN['front'], *paw[1:]), *a, **k); m.hind_leg = lambda p, sd, paw, *a, **k: hl(p, sd, (o(sd) * RUN['hind'], *paw[1:]), *a, **k)
        m.add_clips(rig, only=('run',)); m.G_F['lift'], m.fore_leg, m.hind_leg = lift, fl, hl; print('run: front paws lifted later, hind paws pass outside')
    if os.environ.get('SITFIX', '1') != '1' or not s or not all(s.get(k) == v for k, v in OLD.items()): print('sitfix: not used'); return
    keep = dict(s); base = m.sit_base; hl = m.hind_leg
    def hind(p, sd, paw, yaw=0., meta=0., out=0., toe=0., air=False): o = 1 if sd == 'L' else -1; return hl(p, sd, (o * HIND['paw'][0], HIND['paw'][1] + .008 * o, paw[2]), o * HIND['yaw'], meta, HIND['out'], toe, air)
    m.hind_leg = hind
    for clip, new, sc in (('sit', NEW, SCAP), ('pet', PET, PET_SCAP)):
        s.update(new); m.sit_base = lambda p, T, *a, **k: base(p, T, *a, **{**k, 'scap': sc}); m.add_clips(rig, only=(clip,)); s.clear(); s.update(keep); m.sit_base = base; print(clip + ': corrected stance')
    m.hind_leg = hl
