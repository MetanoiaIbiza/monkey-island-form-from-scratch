# gulls (yellow-legged gull, wingspan 1.4 m) and everything small in the air. Periodic: at 20 s all is as at 12 s
import sys; sys.path.insert(0,'/tmp/vedra/film/src'); from fx import *
from numpy import sin,cos,pi
def curve(x,xp,yp):
    """smooth line through points"""
    xp,yp=np.array(xp,float),np.array(yp,float); d=np.diff(yp)/np.diff(xp); m=np.zeros_like(yp); m[0],m[-1]=d[0],d[-1]; m[1:-1]=np.where(d[1:]*d[:-1]>0,2*d[1:]*d[:-1]/np.where(d[1:]+d[:-1]==0,1,d[1:]+d[:-1]),0)
    i=np.clip(np.searchsorted(xp,x,side='right')-1,0,len(xp)-2); h=xp[i+1]-xp[i]; s=(x-xp[i])/h; return (2*s**3-3*s*s+1)*yp[i]+(s**3-2*s*s+s)*h*m[i]+(-2*s**3+3*s*s)*yp[i+1]+(s**3-s*s)*h*m[i+1]
NS,NC=30,9; SP=np.linspace(0,1,NS)**.92; CH=np.linspace(0,1,NC)
LEN=.655; CHORD=curve(SP,[0,.18,.42,.62,.80,.92,1],[.165,.168,.150,.122,.086,.050,.008]); LEAD=curve(SP,[0,.2,.42,.55,.8,1],[.080,.112,.142,.128,.050,-.062])
Q=grid_quads(NS,NC); NB=12
BY=np.array([-.175,-.13,-.07,0,.06,.11,.155,.19,.225,.255,.275,.290,.318,.335]); BR=np.array([.020,.040,.060,.071,.072,.064,.050,.043,.042,.033,.017,.012,.010,.003]); BZ=np.array([.012,.004,-.002,-.006,-.006,-.001,.008,.015,.020,.019,.012,.010,.007,.001])
def body():
    a=np.linspace(0,2*pi,NB,endpoint=False); P=np.stack([BR[:,None]*cos(a)*.94,np.repeat(BY[:,None],NB,1),BZ[:,None]+BR[:,None]*sin(a)],-1).reshape(-1,3); i=np.arange(len(BY)*NB).reshape(len(BY),NB); j=np.roll(i,-1,1); q=np.stack([i[:-1],j[:-1],j[1:],i[1:]],-1).reshape(-1,4)
    c=np.ones((len(P),3))*[.86,.86,.86]; y=P[:,1]; back=np.clip((P[:,2]-.02)/.03,0,1)*((y<.12)&(y>-.12)); c=c*(1-back[:,None])+np.array([.30,.33,.37])*back[:,None]; c[y>.27]=[.85,.48,.05]; return P,q,c
BP,BQ,BC=body(); TY=np.linspace(0,1,6)[:,None]; TX=np.linspace(-1,1,9)[None]
TP=np.stack([(TX*(.026+.062*TY)),(-.145-.165*TY+.018*TX**2*TY),np.full((6,9),.012)-.010*TX**2],-1).reshape(-1,3); TQ=grid_quads(6,9); TC=np.ones((54,3))*.9
def wing_colours():
    s=np.repeat(SP[:,None],NC,1); c=np.repeat(CH[None],NS,0); grey=np.array([.27,.30,.34]); top=np.ones((NS,NC,3))*grey; k=np.clip((s-.76)/.05,0,1)[...,None]; top=top*(1-k)+.018*k; m=(np.exp(-((s-.955)/.018)**2)>.5)[...,None]; top=np.where(m,.8,top); e=np.clip((c-.90)/.05,0,1)[...,None]*(s<.74)[...,None]; top=top*(1-e)+.85*e
    bot=np.ones((NS,NC,3))*.82; h=np.clip((s-.45)/.25,0,1)[...,None]*np.clip((c-.4)/.3,0,1)[...,None]; bot=bot*(1-.45*h); bot=bot*(1-k)+.05*k; return top.reshape(-1,3),bot.reshape(-1,3)
WT,WB=wing_colours()
def wing(side,arm,hand,twist,fold=0.):
    """one wing: angle of arm and hand above the horizontal (radians), twist of the hand, fold = hand swept back"""
    w=1/(1+np.exp(-(SP-.42)/.045)); an=arm*(1-w)+hand*w; ds=np.gradient(SP)*LEN; x=np.cumsum(cos(an)*ds)-cos(an[0])*ds[0]; z=np.cumsum(sin(an)*ds)-sin(an[0])*ds[0]; sw=np.maximum(SP-.42,0)*fold; x=x*(1-.18*fold*w); le=LEAD-sw*.62; tw=twist*np.clip((SP-.3)/.7,0,1)
    c=CH[None]*CHORD[:,None]; camber=.055*CHORD[:,None]*4*CH[None]*(1-CH[None]); y=le[:,None]-c*cos(tw)[:,None]; zz=z[:,None]+camber*cos(an)[:,None]-c*sin(tw)[:,None]; xx=x[:,None]-camber*sin(an)[:,None]; return np.stack([side*(.030+xx),y,zz+.022],-1).reshape(-1,3)
FC=np.concatenate([BQ,TQ+len(BP),Q+len(BP)+len(TP),Q[:,::-1]+len(BP)+len(TP)+NS*NC]); CT=np.concatenate([BC,TC,WT,WT]); CB=np.concatenate([BC,TC,WB,WB])
def pose(ph,amp,glide=0.,asym=0.,look=0.,flex=0.):
    """vertices of a gull; ph = phase of the wing beat, amp = 0 glides .. 1 beats strongly"""
    a=sin(ph); b=sin(ph-.95); arm=(.40+.24*flex)*(1-amp*.6)+amp*(.10+.52*a)+glide; hand=-(.24+.16*flex)*(1-amp)+amp*(-.10+.80*b)-glide*.6; tw=-.10+amp*.42*cos(ph-.5); fold=.25+.35*flex*(1-amp)+amp*.55*np.clip(cos(ph),0,1); P=np.concatenate([BP,TP,wing(1,arm+asym,hand+asym*.5,tw,fold),wing(-1,arm-asym,hand-asym*.5,tw,fold)])
    if look: k=np.clip((P[:,1]-.14)/.06,0,1)*(np.abs(P[:,0])<.07); c,s=cos(look*k),sin(look*k); x,y=P[:,0].copy(),P[:,1]-.15; P[:,0]=c*x-s*y; P[:,1]=s*x+c*y+.15
    P[:,2]-=amp*.022*a; return P
def material():
    m=bpy.data.materials.new('gull'); m.use_nodes=True; nt=m.node_tree; N,L=nt.nodes,nt.links; N.clear(); o=N.new('ShaderNodeOutputMaterial'); a=N.new('ShaderNodeAttribute'); a.attribute_name='top'; b=N.new('ShaderNodeAttribute'); b.attribute_name='bot'; g=N.new('ShaderNodeNewGeometry'); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'
    L.new(g.outputs['Backfacing'],mx.inputs['Factor']); L.new(a.outputs['Color'],mx.inputs[6]); L.new(b.outputs['Color'],mx.inputs[7]); d=N.new('ShaderNodeBsdfDiffuse'); t=N.new('ShaderNodeBsdfTranslucent'); s=N.new('ShaderNodeMixShader'); L.new(mx.outputs[2],d.inputs[0]); L.new(mx.outputs[2],t.inputs[0]); w=N.new('ShaderNodeAttribute'); w.attribute_name='thin'; L.new(w.outputs['Fac'],s.inputs[0]); L.new(d.outputs[0],s.inputs[1]); L.new(t.outputs[0],s.inputs[2]); L.new(s.outputs[0],o.inputs[0]); return m
def gull(ctx,m,size=1.):
    me=mesh_np('gull',pose(0,0),quads=FC); [me.attributes.new(n,'FLOAT_COLOR','POINT').data.foreach_set('color',np.concatenate([c,np.ones((len(c),1))],1).astype(np.float32).ravel()) for n,c in (('top',CT),('bot',CB))]; th=np.zeros(len(CT)); th[len(BP):]=.42; me.attributes.new('thin','FLOAT','POINT').data.foreach_set('value',th.astype(np.float32)); me.materials.append(m); o=link(bpy.data.objects.new('gull',me)); o.scale=(size,)*3; o.rotation_mode='QUATERNION'; return o
def loop_path(K,n=960):
    """closed smooth path through points, same time between them"""
    K=np.array(K,float); k=len(K); u=np.arange(n)/n*k; i=u.astype(int); f=(u-i)[:,None]; p=lambda j:K[(i+j)%k]; q=lambda a,b,c,d:.5*(2*b+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3); P=q(p(-1),p(0),p(1),p(2)); d=np.linalg.norm(np.roll(P,-1,0)-P,axis=1); s=np.concatenate([[0],np.cumsum(d)]); t=np.linspace(0,s[-1],n,endpoint=False); Pc=np.vstack([P,P[:1]]); P=np.stack([np.interp(t,s,Pc[:,a]) for a in range(3)],1); w=np.exp(-.5*(np.arange(-40,41)/14)**2); w/=w.sum(); return np.stack([np.convolve(np.r_[P[-40:,a],P[:,a],P[:40,a]],w,'valid') for a in range(3)],1),s[-1]
def place(o,p,v,acc,wind,extra_roll=0.,nod=0.):
    """puts a gull at p: it looks along its way through the air, leans into turns"""
    a=v-wind; h=a/np.linalg.norm(a); side=np.cross(h,[0,0,1.]); side/=np.linalg.norm(side); roll=math.atan2(np.dot(acc,side),9.81)*1.25+extra_roll; up=np.cross(side,h); up2=up*math.cos(roll)+side*math.sin(roll); x=np.cross(h,up2); h2=h*math.cos(nod)+up2*math.sin(nod); up2=np.cross(x,h2); M=Matrix([[x[i],h2[i],up2[i]] for i in range(3)]); o.location=p; o.rotation_quaternion=M.to_quaternion()
B=[]
def build(ctx):
    m=material(); T,L=ctx.T0,ctx.LOOP; B.clear()
    # three gulls one after the other on the same way of 24 s: over the water, before the rock, up along the right side of the picture and round behind it
    P,l=loop_path([(58,150,27),(30,118,21),(6,92,17),(-16,84,20),(-34,104,29),(-30,150,40),(2,186,43),(38,184,36)]); print('gulls: way',round(l),'m, speed',round(l/24,1),'m/s'); B.append(('round',P,24.,[gull(ctx,m) for _ in range(3)],[(.02,.17,1.),(.43,.62,.8),(.80,.90,.6)]))
    # small ones far away at the wall of the rock, in groups
    a=math.radians(ctx.ROCK_AZ)
    for i,(az,d,z,r,h) in enumerate([(-3.2,980,150,34,10),(6.4,1040,205,42,14),(2.0,900,95,30,8)]):
        c=np.array([math.sin(math.radians(az))*d,math.cos(math.radians(az))*d,z]); g=np.random.default_rng(5+i); K=[c+np.array([math.cos(q)*r*g.uniform(.7,1.5),math.sin(q)*r,h*g.uniform(-1,1)]) for q in np.linspace(0,2*pi,7,endpoint=False)]; P,l=loop_path(K); B.append(('round',P,24.,[gull(ctx,m,1.15) for _ in range(3)],[(.1,.2,1.),(.55,.7,.9)]))
        P2,l=loop_path([k+np.array([9,-6,14.]) for k in K[::-1]]); B.append(('round',P2,24.,[gull(ctx,m,1.15) for _ in range(3)],[(.3,.45,1.),(.75,.8,.9)]))
    # one hangs in the wind on the left, nearly still, below the title; it comes in from the left between 7.5 and 10.5 s
    B.append(('hang',np.array([-8.1,21.6,14.4]),8.,[gull(ctx,m)],None))
def beat(u,L,T):
    """how strongly a gull beats its wings at the place u (0..1) of its way, and the phase; whole number of beats per round"""
    amp=0.
    for a,b,s in L: amp=max(amp,s*np.clip((u-a)/.018,0,1)*np.clip((b-u)/.03,0,1))
    return float(amp),2*pi*round(T*2.75)*u
def animate(ctx,t):
    for kind,P,T,os_,L in B:
        if kind=='round':
            n=len(P)
            for k,o in enumerate(os_):
                f=lambda q:np.array([np.interp((q/T%1)*n,np.arange(n+1),np.r_[P[:,a],P[0,a]]) for a in range(3)]); q=t+k*T/len(os_); e=.12; p,a,b=f(q),f(q-e),f(q+e); u=q/T%1; amp,ph=beat(u,L,T); place(o,p,(b-a)/2/e,(a+b-2*p)/e/e,np.array(ctx.WIND)*4.5,nod=.05+.05*amp); set_mesh(o,pose(ph,amp,glide=.03*sin(2*pi*3*u),flex=.35))
        else:
            o=os_[0]; w=2*pi/8.; f=lambda q:P+np.array([.42*sin(w*q)+.16*sin(2*w*q+1),.5*sin(w*q+2.1),.26*sin(w*q+.6)+.10*sin(3*w*q)])+((np.clip((10.6-q)/3.6,0,1)**2)*np.array([-13.,7.,2.2]) if q<10.6 else 0); e=.1; p,a,b=f(t),f(t-e),f(t+e); v=(b-a)/2/e; come=np.clip((10.6-t)/3.6,0,1); q=t%8.; flap=max(np.clip((q-5.2)/.25,0,1)*np.clip((6.5-q)/.35,0,1)*.55,0.) if t>=12 or t>=10.6 else 0.
            amp=max(flap,.75*np.clip((come-.25)/.2,0,1)); place(o,p,v*.6,(a+b-2*p)/e/e*.6,np.array([-.42-.16*sin(w*t+.5),-1.,.10])*7.,extra_roll=.22*sin(w*t+1.2)+.07*sin(3*w*t),nod=.16+.03*sin(2*w*t)); set_mesh(o,pose(2*pi*22/8.*t,amp,glide=.05*sin(w*t)+.03*sin(3*w*t+1),asym=.05*sin(2*w*t+.4),look=.35*np.clip(sin(w*t-1.),0,1),flex=.75+.25*sin(w*t+2.6)))
def set_mesh(o,P): o.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); o.data.update(); o.update_tag()
