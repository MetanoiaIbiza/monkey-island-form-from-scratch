// tools for the rock of the film: noise, erosion, volume with beds and blocks -> mesh (surface nets), rasteriser for visibility, shadows and quick looks. Own work.
// compile (the script that calls it is tools.py): gcc -O3 -march=native -ffast-math -shared -fPIC -o parts/rock/libsculpt.so parts/rock/sculpt.c -lm
#include <stdint.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <stdio.h>
#define MIN(a,b) ((a)<(b)?(a):(b))
#define MAX(a,b) ((a)>(b)?(a):(b))
static inline float clampf(float x,float a,float b){return x<a?a:x>b?b:x;}
static inline float ss(float a,float b,float x){float t=clampf((x-a)/(b-a),0,1);return t*t*(3-2*t);}
static inline float mixf(float a,float b,float t){return a+(b-a)*t;}
static inline uint32_t pcg(uint32_t v){uint32_t s=v*747796405u+2891336453u,w=((s>>((s>>28)+4))^s)*277803737u;return (w>>22)^w;}
static inline uint32_t hs(int x,int y,int z,int s){return pcg((uint32_t)x+pcg((uint32_t)y+pcg((uint32_t)z+pcg((uint32_t)s))));}
static inline float r1(uint32_t h){return (h>>8)/16777216.f;}
static inline float grad3(uint32_t h,float x,float y,float z){ h=pcg(h)>>27; h&=15; float u=h<8?x:y,v=h<4?y:(h==12||h==14)?x:z; return ((h&1)?-u:u)+((h&2)?-v:v); }
static inline float fade(float t){return t*t*t*(t*(t*6-15)+10);}
float gn3(float x,float y,float z,int s){ int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z); x-=i;y-=j;z-=k; float u=fade(x),v=fade(y),w=fade(z);
  #define G(a,b,c) grad3(hs(i+a,j+b,k+c,s),x-a,y-b,z-c)
  return mixf(mixf(mixf(G(0,0,0),G(1,0,0),u),mixf(G(0,1,0),G(1,1,0),u),v),mixf(mixf(G(0,0,1),G(1,0,1),u),mixf(G(0,1,1),G(1,1,1),u),v),w); }
static float fb3(float x,float y,float z,int o,int s){ float a=0,w=.5f; for(int k=0;k<o;k++){ a+=w*gn3(x,y,z,s+k*17); float X=1.64f*x+1.18f*y+.1f*z,Y=-1.18f*x+1.60f*y+.31f*z,Z=-.05f*x-.3f*y+2.01f*z; x=X+3.7f;y=Y+1.9f;z=Z+7.1f; w*=.5f;} return a; }
static float ridge3(float x,float y,float z,int o,int s){ float a=0,w=.5f,p=1; for(int k=0;k<o;k++){ float n=1-fabsf(gn3(x,y,z,s+k*17))*1.6f; n=MAX(n,0); n*=n; a+=w*n*p; p=clampf(n*1.4f,0,1); x=2.03f*x+3.7f;y=2.03f*y+1.9f;z=2.03f*z+7.1f; w*=.5f;} return a; }
void nz(const float*x,const float*y,const float*z,int n,int o,int s,int kind,float*out){ for(int i=0;i<n;i++) out[i]=kind?ridge3(x[i],y[i],z[i],o,s):fb3(x[i],y[i],z[i],o,s); }
// broken blocks: x offset with tilt, y distance to the edge, z random number of the block
typedef struct{float a,e,r;}Blk;
static Blk blocks(float x,float y,float z,int s,float loose,float tilt){ int i=(int)floorf(x),j=(int)floorf(y),k=(int)floorf(z); float d1=99,d2=99,ox=0,oy=0,oz=0; uint32_t id=0;
  for(int c=-1;c<=1;c++)for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){ uint32_t h=hs(i+a,j+b,k+c,s),h2=pcg(h),h3=pcg(h2); float px=i+a+.5f+loose*(r1(h)-.5f)-x,py=j+b+.5f+loose*(r1(h2)-.5f)-y,pz=k+c+.5f+loose*(r1(h3)-.5f)-z,d=px*px+py*py+pz*pz; if(d<d1){d2=d1;d1=d;id=h;ox=px;oy=py;oz=pz;}else if(d<d2)d2=d; }
  float a=r1(pcg(id+3)),t=r1(pcg(id+7))*6.2831853f,p=2*r1(pcg(id+11))-1,q=sqrtf(1-p*p); Blk R; R.a=(a-.5f)+(ox*cosf(t)*q+oy*sinf(t)*q+oz*p)*tilt*(.3f+.7f*r1(pcg(id+5))); R.e=sqrtf(d2)-sqrtf(d1); R.r=r1(pcg(id+13)); return R; }
// ---------- drops of rain: carve gullies, lay down what they carry. H in metres, c cell size, K hardness (1 soft .. 0 hard)
void rain(float*H,const float*K,int nx,int ny,float c,int n,int life,float inertia,float cap,float er,float dep,float evap,int rad,int seed,float*sed_out){
  int bw=2*rad+1; float*W=malloc(sizeof(float)*bw*bw),sw=0; for(int j=-rad;j<=rad;j++)for(int i=-rad;i<=rad;i++){ float d=sqrtf(i*i+j*j),w=MAX(0,rad+.5f-d); W[(j+rad)*bw+i+rad]=w; sw+=w; } for(int i=0;i<bw*bw;i++)W[i]/=sw;
  uint32_t R=pcg(seed);
  for(int d=0;d<n;d++){ R=pcg(R+d); float x=r1(R)*(nx-2*rad-4)+rad+1; R=pcg(R); float y=r1(R)*(ny-2*rad-4)+rad+1,dx=0,dy=0,v=1,w=1,s=0;
    for(int l=0;l<life;l++){ int i=(int)x,j=(int)y; float u=x-i,t=y-j; int p=j*nx+i; float a=H[p],b=H[p+1],e=H[p+nx],f=H[p+nx+1],h=(a*(1-u)+b*u)*(1-t)+(e*(1-u)+f*u)*t; if(h<-2)break; float gx=((b-a)*(1-t)+(f-e)*t)/c,gy=((e-a)*(1-u)+(f-b)*u)/c;
      dx=dx*inertia-gx*(1-inertia); dy=dy*inertia-gy*(1-inertia); float q=sqrtf(dx*dx+dy*dy); if(q<1e-6f)break; dx/=q;dy/=q; float X=x+dx,Y=y+dy; if(X<rad+1||Y<rad+1||X>nx-rad-3||Y>ny-rad-3)break;
      int I=(int)X,J=(int)Y; float U=X-I,T=Y-J; int P=J*nx+I; float h2=(H[P]*(1-U)+H[P+1]*U)*(1-T)+(H[P+nx]*(1-U)+H[P+nx+1]*U)*T,dh=h2-h; float C=MAX(-dh,.02f*c)*v*w*cap;
      if(s>C||dh>0){ float g=dh>0?MIN(dh,s):(s-C)*dep; s-=g; H[p]+=g*(1-u)*(1-t);H[p+1]+=g*u*(1-t);H[p+nx]+=g*(1-u)*t;H[p+nx+1]+=g*u*t; if(sed_out){sed_out[p]+=g;} }
      else { float g=MIN((C-s)*er*K[p],-dh); for(int jj=-rad;jj<=rad;jj++)for(int ii=-rad;ii<=rad;ii++){ int q2=(j+jj)*nx+i+ii; H[q2]-=g*W[(jj+rad)*bw+ii+rad]; } s+=g; if(sed_out)sed_out[p]-=g; }
      v=sqrtf(MAX(0,v*v-dh/c*2.f)); v=MIN(v,6); w*=1-evap; x=X;y=Y; } }
  free(W); }
// stones fall: slopes steeper than tn (tangent, per cell) slide down
void slide(float*H,const float*tn,int nx,int ny,float c,int it,float rate,float*sed){ static const int DX[8]={1,-1,0,0,1,1,-1,-1},DY[8]={0,0,1,-1,1,-1,1,-1}; float*D=malloc(sizeof(float)*nx*ny);
  for(int k=0;k<it;k++){ memset(D,0,sizeof(float)*nx*ny); for(int j=1;j<ny-1;j++)for(int i=1;i<nx-1;i++){ int p=j*nx+i; float h=H[p]; if(h<-6)continue; float ex[8],S=0,m=0; for(int q=0;q<8;q++){ float l=c*(q<4?1.f:1.41421f),d=h-H[p+DY[q]*nx+DX[q]]-tn[p]*l; ex[q]=d>0?d:0; S+=ex[q]; if(ex[q]>m)m=ex[q]; } if(S<=0)continue; float mv=m*.5f*rate; D[p]-=mv; for(int q=0;q<8;q++)if(ex[q]>0)D[p+DY[q]*nx+DX[q]]+=mv*ex[q]/S; }
    for(int p=0;p<nx*ny;p++){H[p]+=D[p]; if(sed)sed[p]+=D[p];} } free(D); }
// water that runs together: area above every cell (steepest neighbour), for streaks, moss and gullies
typedef struct{float h;int i;}HI; static int cmpd(const void*a,const void*b){float x=((HI*)a)->h,y=((HI*)b)->h;return x<y?1:x>y?-1:0;}
void flow(const float*H,int nx,int ny,float*A){ int n=nx*ny; HI*o=malloc(sizeof(HI)*n); for(int i=0;i<n;i++){o[i].h=H[i];o[i].i=i;A[i]=1;} qsort(o,n,sizeof(HI),cmpd); static const int DX[8]={1,-1,0,0,1,1,-1,-1},DY[8]={0,0,1,-1,1,-1,1,-1};
  for(int k=0;k<n;k++){ int p=o[k].i,x=p%nx,y=p/nx; if(x<1||y<1||x>nx-2||y>ny-2)continue; float S=0,e[8]; for(int q=0;q<8;q++){ float d=(H[p]-H[p+DY[q]*nx+DX[q]])/(q<4?1.f:1.41421f); e[q]=d>0?d*d*d*d:0; S+=e[q]; } if(S>0)for(int q=0;q<8;q++)if(e[q]>0)A[p+DY[q]*nx+DX[q]]+=A[p]*e[q]/S; } free(o); }
// ---------- beds of stone: planes that lean (slope a,b), waves in them, faults. returns height across the beds
typedef struct{ float a,b,thick,fault,k; int s; float amp; float cave[6]; float notch; }Par;
static float beds(float x,float y,float z,const Par*P){ float k=P->k,fi=(x+.35f*y)/(112*k)+.35f*gn3(z/(150*k),9.1f,y/(260*k),P->s+17),f=r1(pcg((uint32_t)((int)floorf(fi)+300+P->s*7)))-.5f; return z+P->a*x+P->b*y+P->fault*f+9*k*gn3(x/(170*k),y/(170*k),z/(170*k),P->s+6)+1.6f*k*gn3(x/(24*k),y/(24*k),z/(24*k),P->s+7); }
void bedfield(const float*x,const float*y,const float*z,int n,const Par*P,float*out){ for(int i=0;i<n;i++) out[i]=beds(x[i],y[i],z[i],P); }
// bed number, place in the bed 0..1, random number
static inline float bedof(float d,float thick,int s,float*rb,int*id){ float b=d/thick+.33f*gn3(d/(2.1f*thick),1.5f,.3f,s+8); int i=(int)floorf(b); *id=i; *rb=r1(pcg((uint32_t)(i+700+s*31))); return b-i; }
void bednum(const float*d,int n,float thick,int s,float*f,float*rb){ int id; for(int i=0;i<n;i++) f[i]=bedof(d[i],thick,s,rb+i,&id); }
// volume: distance to the height field plus beds, blocks, cracks. st 0 gentle .. 1 cliff, cs = cosine of the slope, near = 0 at the crest .. 1
static inline float stairs(float g,float cu,float s,float uc){ float q=1-s,f=g<q?g/q*cu:cu+(g-q)/s*(1-cu); float e=(g-q)/.16f; if(uc>0&&e>-1&&e<1.6f) f+=uc*(e<0?1+e:MAX(0,1-e/1.6f)); return f-g; }      // ledge, hollow, wall
static float detail(float x,float y,float z,float st,float cs,float near,const Par*P,float*crk,float*lift){ float k=P->k,d=beds(x,y,z,P),rb,rs,rt; int id,is,it; float f=bedof(d,P->thick*k,P->s,&rb,&id),g=bedof(d,8.6f*k,P->s+50,&rs,&is),e=bedof(d,2.9f*k,P->s+90,&rt,&it);
  float n1=gn3(x/(120*k),y/(120*k),z/(120*k),P->s+18),n2=gn3(x/(46*k),y/(46*k),z/(60*k),P->s+19),wild=clampf(.52f+1.9f*gn3(x/(85*k),y/(85*k),z/(85*k)+5,P->s+20),.10f,1.25f),nr=mixf(.40f,1,near);
  float str=clampf(.86f+1.0f*n1+.5f*n2+.7f*(rb-.5f),.05f,1.1f)*mixf(.30f,1,near),s2=clampf(.75f+1.1f*n2+.7f*(rs-.5f),.15f,1.2f); float T1=P->thick*k*(stairs(f,.46f+.2f*rb,.82f,.14f*rb)-.15f)*str,T2=8.6f*k*(stairs(g,.46f+.2f*rs,.80f,.22f*rs)-.16f)*s2*nr; *lift=T1+T2;
  float o=0; float wx=x+2.2f*gn3(x/17,y/17,z/17,P->s+21),wy=y+2.2f*gn3(x/17,y/17,z/17+9,P->s+22),h=wx*.86f+wy*.5f,q=-wx*.5f+wy*.86f;
  // pillars between upright joints, then blocks, then broken edges
  Blk A=blocks(h/(23*k)+rb*7,q/(23*k),d/(36*k),P->s+12,.95f,1.6f),B=blocks(h/(9.f*k)+rb*5,q/(9.f*k),d/(14.f*k),P->s+13,.95f,1.5f),C=blocks(h/(4.2f*k)+rs*3,q/(4.2f*k),d/(5.4f*k),P->s+14,.95f,1.5f);
  float j1=ss(.085f,.0f,A.e),j2=ss(.12f,.0f,B.e),j3=ss(.13f,.0f,C.e),op=ss(-.35f,.25f,gn3(x/(31*k),y/(31*k),z/(31*k),P->s+23)),hol=ss(.17f,.02f,g)*(.3f+.9f*rs),lip=ss(.70f,.92f,g);
  o+=nr*(4.6f*A.a*(.35f+.65f*wild)+2.3f*B.a*wild+(.35f+.60f*wild)*C.a)+1.5f*(rs-.5f)+.55f*(rt-.5f)-1.7f*hol*s2+.5f*lip-nr*op*(2.6f*j1+1.5f*j2*wild+.5f*j3);
  *crk=clampf(op*(j1*.9f+j2*.6f*wild+.25f*j3)+.75f*hol+.35f*ss(.2f,.0f,e)*(rt>.5f),0,1);
  return o*k*st+(1-st)*.8f*k*fb3(x/(7*k),y/(7*k),z/(7*k),3,P->s+24); }
static float cave(float x,float y,float z,const Par*P){ const float*c=P->cave; if(c[3]<=0)return -99; // x, y (front), height, half width, lean, depth
  float t=z/c[2]; float w=t<1?c[3]*powf(MAX(1-MAX(t,0),0),.55f)*(1+.25f*t):-3*(t-1)*c[2]*.3f; float dx=fabsf(x-c[0]-c[4]*t*t-2.5f*gn3(z/9.f,y/14.f,1.3f,P->s+30)-1.2f*gn3(z/3.4f,y/6.f,4.f,P->s+31)); float in_=w-dx; float dp=c[1]+c[5]-y; return MIN(in_,dp*.7f)-.02f*MAX(y-c[1],0)*c[3]*.5f; }
// ---------- surface nets over the band around the height field; writes vertices (x,y,z,crack,depth) and quads
typedef struct{const float*H,*N,*S,*M;int nx,ny;float x0,y0,c;}HF;
static inline float hsamp(const float*A,const HF*f,float x,float y){ float u=(x-f->x0)/f->c,v=(y-f->y0)/f->c; u=clampf(u,0,f->nx-1.001f);v=clampf(v,0,f->ny-1.001f); int i=(int)u,j=(int)v; u-=i;v-=j; const float*p=A+j*f->nx+i; return (p[0]*(1-u)+p[1]*u)*(1-v)+(p[f->nx]*(1-u)+p[f->nx+1]*u)*v; }
int nets(const float*H,const float*N,const float*S,const float*M,int nx,int ny,float x0,float y0,float c,float bx0,float by0,float bz0,int NX,int NY,int NZ,float h,const Par*P,float*V,int maxv,int*Q,int maxq,int*nq_out){
  HF f={H,N,S,M,nx,ny,x0,y0,c}; int n2=NX*NZ; float*D[2]; D[0]=malloc(4*n2);D[1]=malloc(4*n2); float*K[2];K[0]=malloc(4*n2);K[1]=malloc(4*n2); int*I[2]; I[0]=malloc(4*n2); I[1]=malloc(4*n2); int nv=0,nq=0; const float B=17;
  for(int j=0;j<NY;j++){ float*d=D[j&1],*kk=K[j&1],y=by0+j*h; for(int i=0;i<NX;i++){ float x=bx0+i*h,hh=hsamp(H,&f,x,y),cs=hsamp(N,&f,x,y),st=hsamp(S,&f,x,y),mm=hsamp(M,&f,x,y); for(int k=0;k<NZ;k++){ float z=bz0+k*h,b=(z-hh)*cs,ck=0; if(b<B&&b>-B){ float lf=0,q=detail(x,y,z,st,cs,mm,P,&ck,&lf),fa=ss(B,B*.7f,fabsf(b)); b+=(clampf(lf*cs,-11,11)*st-P->amp*q)*fa; if(z<7&&P->notch>0) b+=P->notch*ss(7.f,1.5f,z)*(.6f+.8f*gn3(x/19,y/19,2.f,P->s+61)); }
        if(P->cave[3]>0){ float cv=cave(x,y,z,P); if(cv>-6) b=MAX(b,cv); } d[k*NX+i]=b; kk[k*NX+i]=ck; } }
    if(j==0){memset(I[1],0xff,4*n2);continue;} float*a=D[(j-1)&1],*ka=K[(j-1)&1]; int*id=I[j&1],*ip=I[(j-1)&1]; memset(id,0xff,4*n2); float yb=y-h;
    for(int k=0;k<NZ-1;k++)for(int i=0;i<NX-1;i++){ int p=k*NX+i; float v[8]={a[p],a[p+1],a[p+NX],a[p+NX+1],d[p],d[p+1],d[p+NX],d[p+NX+1]}; int m=0; for(int q=0;q<8;q++)m|=(v[q]<0)<<q; if(m==0||m==255)continue;
      static const int E[12][2]={{0,1},{2,3},{4,5},{6,7},{0,2},{1,3},{4,6},{5,7},{0,4},{1,5},{2,6},{3,7}}; float sx=0,sy=0,sz=0; int n=0; float a00=0,a01=0,a02=0,a11=0,a12=0,a22=0,b0=0,b1=0,b2=0; for(int e=0;e<12;e++){ int A=E[e][0],C=E[e][1]; if((v[A]<0)==(v[C]<0))continue; float t=v[A]/(v[A]-v[C]),X=(A&1)+t*((C&1)-(A&1)),Z=((A>>1)&1)+t*(((C>>1)&1)-((A>>1)&1)),Y=(A>>2)+t*((C>>2)-(A>>2)); sx+=X;sy+=Y;sz+=Z;n++;
        float gx=mixf(mixf(v[1]-v[0],v[3]-v[2],Z),mixf(v[5]-v[4],v[7]-v[6],Z),Y),gz=mixf(mixf(v[2]-v[0],v[3]-v[1],X),mixf(v[6]-v[4],v[7]-v[5],X),Y),gy=mixf(mixf(v[4]-v[0],v[5]-v[1],X),mixf(v[6]-v[2],v[7]-v[3],X),Z),l=1/(sqrtf(gx*gx+gy*gy+gz*gz)+1e-9f); gx*=l;gy*=l;gz*=l; float q=gx*X+gy*Y+gz*Z; a00+=gx*gx;a01+=gx*gy;a02+=gx*gz;a11+=gy*gy;a12+=gy*gz;a22+=gz*gz;b0+=gx*q;b1+=gy*q;b2+=gz*q; }
      { float mx=sx/n,my=sy/n,mz=sz/n,lm=.05f*n; a00+=lm;a11+=lm;a22+=lm;b0+=lm*mx;b1+=lm*my;b2+=lm*mz; float c0=a11*a22-a12*a12,c1=a02*a12-a01*a22,c2=a01*a12-a02*a11,dt=a00*c0+a01*c1+a02*c2; if(dt>1e-9f){ float X=(b0*c0+b1*c1+b2*c2)/dt,Y=(b0*c1+b1*(a00*a22-a02*a02)+b2*(a01*a02-a00*a12))/dt,Z=(b0*c2+b1*(a01*a02-a00*a12)+b2*(a00*a11-a01*a01))/dt; mx=clampf(X,-.05f,1.05f);my=clampf(Y,-.05f,1.05f);mz=clampf(Z,-.05f,1.05f); } sx=mx*n;sy=my*n;sz=mz*n; }
      if(nv>=maxv)goto end; float*o=V+nv*4; o[0]=bx0+(i+sx/n)*h; o[1]=yb+sy/n*h; o[2]=bz0+(k+sz/n)*h; o[3]=.25f*(ka[p]+ka[p+NX+1]+kk[p+1]+kk[p+NX]); id[p]=nv++; }
    // quads: edges along x (4 cells around in y,z), z, y
    if(j>=2) for(int k=1;k<NZ-1;k++)for(int i=1;i<NX-1;i++){ int p=k*NX+i; if(nq+3>=maxq)goto end; float v0=a[p];
      #define QU(A,B_,C_,D_,s) { int q0=A,q1=B_,q2=C_,q3=D_; if(q0>=0&&q1>=0&&q2>=0&&q3>=0){ int*o=Q+nq*4; if(s){o[0]=q0;o[1]=q1;o[2]=q2;o[3]=q3;}else{o[0]=q3;o[1]=q2;o[2]=q1;o[3]=q0;} nq++; } }
      if((v0<0)!=(a[p+1]<0)) QU(ip[p-NX],ip[p],id[p],id[p-NX],v0>=0)
      if((v0<0)!=(a[p+NX]<0)) QU(ip[p-1],id[p-1],id[p],ip[p],v0>=0)
    }
    if(j>=1) for(int k=1;k<NZ-1;k++)for(int i=1;i<NX-1;i++){ int p=k*NX+i; if(nq+3>=maxq)goto end; if((a[p]<0)!=(d[p]<0)) QU(id[p-NX-1],id[p-1],id[p],id[p-NX],a[p]<0) }
  }
  end: for(int q=0;q<2;q++){free(D[q]);free(K[q]);free(I[q]);} *nq_out=nq; return nv; }
// ---------- rasteriser. P: projected points (px,py,depth), T triangles; writes nearest depth and triangle number
void raster(const float*P,const int*T,int nt,int W,int H,float*Z,int*ID){ for(int i=0;i<W*H;i++){Z[i]=1e30f; if(ID)ID[i]=-1;}
  for(int t=0;t<nt;t++){ const float*a=P+3*T[3*t],*b=P+3*T[3*t+1],*c=P+3*T[3*t+2]; float A=(b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]); if(A==0)continue; int x0=MAX(0,(int)ceilf(MIN(a[0],MIN(b[0],c[0]))-.5f)),x1=MIN(W-1,(int)floorf(MAX(a[0],MAX(b[0],c[0]))-.5f)),y0=MAX(0,(int)ceilf(MIN(a[1],MIN(b[1],c[1]))-.5f)),y1=MIN(H-1,(int)floorf(MAX(a[1],MAX(b[1],c[1]))-.5f)); float q=1/A;
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){ float X=x+.5f,Y=y+.5f,w1=((X-a[0])*(c[1]-a[1])-(c[0]-a[0])*(Y-a[1]))*q,w2=((b[0]-a[0])*(Y-a[1])-(X-a[0])*(b[1]-a[1]))*q; if(w1<-1e-4f||w2<-1e-4f||w1+w2>1.0001f)continue; float z=a[2]+w1*(b[2]-a[2])+w2*(c[2]-a[2]); int p=y*W+x; if(z<Z[p]){Z[p]=z; if(ID)ID[p]=t;} } } }
// smooth normals from quads/triangles
void normals(const float*V,int stride,int nv,const int*T,int nt,float*N){ memset(N,0,sizeof(float)*3*nv); for(int t=0;t<nt;t++){ const float*a=V+stride*T[3*t],*b=V+stride*T[3*t+1],*c=V+stride*T[3*t+2]; float u[3]={b[0]-a[0],b[1]-a[1],b[2]-a[2]},v[3]={c[0]-a[0],c[1]-a[1],c[2]-a[2]},n[3]={u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]}; for(int k=0;k<3;k++){ float*o=N+3*T[3*t+k]; o[0]+=n[0];o[1]+=n[1];o[2]+=n[2]; } } for(int i=0;i<nv;i++){ float*o=N+3*i,l=sqrtf(o[0]*o[0]+o[1]*o[1]+o[2]*o[2])+1e-12f; o[0]/=l;o[1]/=l;o[2]/=l; } }
// height of a ridge system: every ridge is a line of points (x,y,z,steep near, steep far, width of the steep part); the highest one counts
static float R_=7; void ridges(const float*R,const int*start,int nr,float*H,int nx,int ny,const float*XW,const float*YW,int*which){ for(int j=0;j<ny;j++)for(int i=0;i<nx;i++){ float x=XW[j*nx+i],y=YW[j*nx+i],best=H[j*nx+i]; for(int r=0;r<nr;r++){ for(int s=start[r];s<start[r+1]-1;s++){ const float*a=R+6*s,*b=a+6; float dx=b[0]-a[0],dy=b[1]-a[1],l=dx*dx+dy*dy; float t=l>0?clampf(((x-a[0])*dx+(y-a[1])*dy)/l,0,1):0; float X=x-a[0]-t*dx,Y=y-a[1]-t*dy,d=sqrtf(X*X+Y*Y),z=mixf(a[2],b[2],t),s1=mixf(a[3],b[3],t),s2=mixf(a[4],b[4],t),w=mixf(a[5],b[5],t); d=MAX(0,d-R_)+.18f*MIN(d,R_); float h=z-(d<w?s1*d:s1*w+s2*(d-w)); if(h>best){best=h; if(which)which[j*nx+i]=r;} } } H[j*nx+i]=best; } }

// pieces that hang together: number of the piece for every vertex, returns how many; size[] = vertices per piece
int parts(const int*Q,int nq,int nv,int*lab,int*size){ int*p=malloc(4*nv); for(int i=0;i<nv;i++)p[i]=i; for(int q=0;q<nq;q++)for(int k=1;k<4;k++){ int a=Q[4*q],b=Q[4*q+k]; while(p[a]!=a){p[a]=p[p[a]];a=p[a];} while(p[b]!=b){p[b]=p[p[b]];b=p[b];} if(a!=b){ if(a<b)p[b]=a; else p[a]=b; } } int n=0; for(int i=0;i<nv;i++){ int a=i; while(p[a]!=a)a=p[a]; if(a==i){size[n]=0;lab[i]=n++;} else lab[i]=lab[a]; size[lab[i]]++; } free(p); return n; }
