// Iron Verdict lightmapper: Embree radiosity-cached hemisphere gather.
// Bakes directional lightmaps, sun visibility, vertex lighting for props, SH probe volumes and reflection panoramas.
#include <embree4/rtcore.h>
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <thread>
#include <vector>
using namespace std;
struct V3{float x,y,z;V3(float a=0,float b=0,float c=0):x(a),y(b),z(c){}};
static inline V3 operator+(V3 a,V3 b){return{a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V3 operator-(V3 a,V3 b){return{a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,float s){return{a.x*s,a.y*s,a.z*s};}
static inline V3 operator*(V3 a,V3 b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V3 cross(V3 a,V3 b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline float len(V3 a){return sqrtf(dot(a,a));}
static inline V3 norm(V3 a){float l=len(a);return l>1e-12f?a*(1/l):V3(0,1,0);}
static inline float lum(V3 a){return .2126f*a.x+.7152f*a.y+.0722f*a.z;}
struct Arr{char t;vector<int> d;vector<float> f;vector<int> i;size_t n()const{size_t k=1;for(int x:d)k*=x;return k;}};
typedef map<string,Arr> Dict;
static Dict load(const char*p){Dict D;FILE*f=fopen(p,"rb");if(!f){fprintf(stderr,"no input\n");exit(1);}int n;fread(&n,4,1,f);for(int k=0;k<n;k++){int l;fread(&l,4,1,f);string s(l,0);fread(&s[0],1,l,f);Arr a;fread(&a.t,1,1,f);int nd;fread(&nd,4,1,f);a.d.resize(nd);fread(a.d.data(),4,nd,f);size_t c=a.n();if(a.t=='f'){a.f.resize(c);fread(a.f.data(),4,c,f);}else{a.i.resize(c);fread(a.i.data(),4,c,f);}D[s]=move(a);}fclose(f);return D;}
static void save(const char*p,Dict&D){FILE*f=fopen(p,"wb");int n=D.size();fwrite(&n,4,1,f);for(auto&k:D){int l=k.first.size();fwrite(&l,4,1,f);fwrite(k.first.data(),1,l,f);Arr&a=k.second;fwrite(&a.t,1,1,f);int nd=a.d.size();fwrite(&nd,4,1,f);fwrite(a.d.data(),4,nd,f);if(a.t=='f')fwrite(a.f.data(),4,a.f.size(),f);else fwrite(a.i.data(),4,a.i.size(),f);}fclose(f);}
struct Rng{uint64_t s;Rng(uint64_t a){s=a*0x9E3779B97F4A7C15ull+0x632BE59BD9B4E019ull;next();}uint32_t next(){s^=s>>12;s^=s<<25;s^=s>>27;return(uint32_t)((s*0x2545F4914F6CDD1Dull)>>32);}float f(){return (next()>>8)*(1.f/16777216.f);}};
template<class F>static void par(size_t n,size_t grain,F fn){int T=max(1u,thread::hardware_concurrency());atomic<size_t> c{0};vector<thread> t;for(int k=0;k<T;k++)t.emplace_back([&]{for(;;){size_t b=c.fetch_add(grain);if(b>=n)break;size_t e=min(n,b+grain);for(size_t i=b;i<e;i++)fn(i);}});for(auto&x:t)x.join();}
// ---- scene
static vector<V3> P,N;static vector<float> UV;static vector<int> T,TP,TF;static vector<V3> TA,TE;static vector<float> TAl;
static RTCScene scene;static int SW,SH;static vector<V3> sky;static V3 sunD,sunC;static float sunA;static vector<float> LG;static int nL=0;
static int pages,W,H;static vector<V3> radLM;static vector<V3> radV; // cached radiosity
static vector<V3> irrLM,irrV,dirLM,dirV;static vector<float> sunLM,sunV,invLM;
static float skyScale=1;
struct Ctx{RTCRayQueryContext c;Rng*r;};
static void filt(const RTCFilterFunctionNArguments*a){if(a->valid[0]!=-1)return;const RTCHit*h=(const RTCHit*)a->hit;int f=TF[h->primID];if(f&4){a->valid[0]=0;return;}float al=TAl[h->primID];if(al<1){Ctx*c=(Ctx*)a->context;if(c->r->f()>al)a->valid[0]=0;}}
static inline bool hit(V3 o,V3 d,float tmax,Rng&r,RTCRayHit&h){Ctx c;rtcInitRayQueryContext(&c.c);c.r=&r;RTCIntersectArguments A;rtcInitIntersectArguments(&A);A.context=&c.c;h.ray.org_x=o.x;h.ray.org_y=o.y;h.ray.org_z=o.z;h.ray.dir_x=d.x;h.ray.dir_y=d.y;h.ray.dir_z=d.z;h.ray.tnear=0;h.ray.tfar=tmax;h.ray.time=0;h.ray.mask=-1;h.ray.id=0;h.ray.flags=0;h.hit.geomID=RTC_INVALID_GEOMETRY_ID;h.hit.instID[0]=RTC_INVALID_GEOMETRY_ID;rtcIntersect1(scene,&h,&A);return h.hit.geomID!=RTC_INVALID_GEOMETRY_ID;}
static inline bool occ(V3 o,V3 d,float tmax,Rng&r){Ctx c;rtcInitRayQueryContext(&c.c);c.r=&r;RTCOccludedArguments A;rtcInitOccludedArguments(&A);A.context=&c.c;RTCRay q;q.org_x=o.x;q.org_y=o.y;q.org_z=o.z;q.dir_x=d.x;q.dir_y=d.y;q.dir_z=d.z;q.tnear=0;q.tfar=tmax;q.time=0;q.mask=-1;q.id=0;q.flags=0;rtcOccluded1(scene,&q,&A);return q.tfar<0;}
static inline V3 skyAt(V3 d){float u=atan2f(d.x,-d.z)*(0.5f/M_PI)+0.5f,v=acosf(max(-1.f,min(1.f,d.y)))/M_PI;int x=min(SW-1,max(0,(int)(u*SW))),y=min(SH-1,max(0,(int)(v*SH)));return sky[y*SW+x]*skyScale;}
static inline void basis(V3 n,V3&t,V3&b){t=norm(fabsf(n.y)<.9f?cross(V3(0,1,0),n):cross(V3(1,0,0),n));b=cross(n,t);}
static inline V3 cosDir(V3 n,float u,float v){V3 t,b;basis(n,t,b);float r=sqrtf(u),p=2*M_PI*v;return norm(t*(r*cosf(p))+b*(r*sinf(p))+n*sqrtf(max(0.f,1-u)));}
static inline V3 cone(V3 d,float ang,float u,float v){V3 t,b;basis(d,t,b);float r=sqrtf(u)*tanf(ang),p=2*M_PI*v;return norm(d+t*(r*cosf(p))+b*(r*sinf(p)));}
static inline V3 lights(V3 p,V3 n,Rng&r){V3 s;for(int i=0;i<nL;i++){const float*L=&LG[i*12];V3 d=V3(L[0],L[1],L[2])-p;float D=len(d);if(D>L[6])continue;V3 l=d*(1/max(D,1e-4f));float nl=dot(n,l);if(nl<=0)continue;float a=D/L[6];a=1-a*a;a=a*a/(D*D*.6f+.35f);if(L[7]>.5f){float c=-dot(l,V3(L[8],L[9],L[10]));float o=L[11];if(c<o)continue;float k=min(1.f,(c-o)/max(.02f,(1-o)*.55f));a*=k*k*(3-2*k);}if(occ(p+n*.004f,l,D-.06f,r))continue;s=s+V3(L[3],L[4],L[5])*(nl*a);}return s;}
// outgoing radiance of a hit (cached radiosity), sets back when a one sided back face was seen
static inline V3 radiance(const RTCRayHit&h,V3 d,bool&back){int t=h.hit.primID;V3 a=P[T[t*3]],b=P[T[t*3+1]],c=P[T[t*3+2]];V3 g=cross(b-a,c-a);back=dot(g,d)>0&&!(TF[t]&1);if(back)return V3();float u=h.hit.u,v=h.hit.v,w=1-u-v;int pg=TP[t];if(pg>=0){float U=w*UV[T[t*3]*2]+u*UV[T[t*3+1]*2]+v*UV[T[t*3+2]*2],Q=w*UV[T[t*3]*2+1]+u*UV[T[t*3+1]*2+1]+v*UV[T[t*3+2]*2+1];int x=min(W-1,max(0,(int)(U*W))),y=min(H-1,max(0,(int)(Q*H)));return radLM[(size_t)pg*W*H+y*W+x]*TA[t]+TE[t];}
 return (radV[T[t*3]]*w+radV[T[t*3+1]]*u+radV[T[t*3+2]]*v)*TA[t]+TE[t];}
struct G{V3 irr,dir;float inv;};
static const float g1=0.7548776662466927f,g2=0.5698402909980532f;
template<class PF>static G gather(PF pf,V3 n,int spp,Rng&r,bool two){G o;float bk=0;float cx=r.f(),cy=r.f();V3 sum,dl;float ls=0;for(int s=0;s<spp;s++){float u=cx+s*g1,v=cy+s*g2;u-=floorf(u);v-=floorf(v);V3 d=cosDir(n,u,v);V3 p=pf(r);RTCRayHit h;V3 L;if(hit(p+n*.003f+d*.001f,d,1e6f,r,h)){bool b;L=radiance(h,d,b);if(b){bk+=1;continue;}}else L=skyAt(d);float m=lum(L);if(m>40)L=L*(40/m);sum=sum+L;float l=lum(L);dl=dl+d*l;ls+=l;}
 float k=max(1.f,spp-bk);o.irr=sum*(1/k);o.dir=ls>1e-6f?dl*(1/ls):n*.66f;o.inv=bk/spp;return o;}
struct Tx{int t;float u,v;};
int main(int argc,char**argv){
 Dict D=load(argv[1]);auto v3=[&](const char*k,vector<V3>&o){Arr&a=D[k];o.resize(a.f.size()/3);memcpy(o.data(),a.f.data(),a.f.size()*4);};
 v3("pos",P);v3("nrm",N);UV=D["uv2"].f;T=D["tri"].i;TP=D["tri_page"].i;TF=D["tri_flag"].i;v3("tri_alb",TA);v3("tri_emi",TE);TAl=D["tri_alpha"].f;
 pages=D["atlas"].i[0];W=D["atlas"].i[1];H=D["atlas"].i[2];SH=D["sky"].d[0];SW=D["sky"].d[1];v3("sky",sky);
 sunD=norm(V3(D["sun_dir"].f[0],D["sun_dir"].f[1],D["sun_dir"].f[2]));sunC=V3(D["sun_col"].f[0],D["sun_col"].f[1],D["sun_col"].f[2]);sunA=D["sun_ang"].f[0];LG=D["lights"].f;nL=LG.size()/12;
 vector<float> o=D["opts"].f;int sppG=o[0],iters=o[1],sppF=o[2],sunS=o[3];int den=o.size()>4?o[4]:3;
 size_t nt=T.size()/3,nv=P.size();
 RTCDevice dev=rtcNewDevice(nullptr);scene=rtcNewScene(dev);rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_HIGH);RTCGeometry g=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
 vector<float> pad(nv*3+4);memcpy(pad.data(),P.data(),nv*12);rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,pad.data(),0,12,nv);rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,T.data(),0,12,nt);
 rtcSetGeometryIntersectFilterFunction(g,filt);rtcSetGeometryOccludedFilterFunction(g,filt);rtcCommitGeometry(g);rtcAttachGeometry(scene,g);rtcReleaseGeometry(g);rtcCommitScene(scene);
 size_t NT=(size_t)pages*W*H;vector<Tx> tx(NT,Tx{-1,0,0});vector<float> pr(NT,1e9f);
 for(size_t t=0;t<nt;t++){int pg=TP[t];if(pg<0)continue;float x[3],y[3];for(int k=0;k<3;k++){x[k]=UV[T[t*3+k]*2]*W;y[k]=UV[T[t*3+k]*2+1]*H;}float A=(x[1]-x[0])*(y[2]-y[0])-(x[2]-x[0])*(y[1]-y[0]);if(fabsf(A)<1e-9f)continue;
  int x0=max(0,(int)floorf(min({x[0],x[1],x[2]})-1.5f)),x1=min(W-1,(int)ceilf(max({x[0],x[1],x[2]})+1.5f)),y0=max(0,(int)floorf(min({y[0],y[1],y[2]})-1.5f)),y1=min(H-1,(int)ceilf(max({y[0],y[1],y[2]})+1.5f));
  for(int j=y0;j<=y1;j++)for(int i=x0;i<=x1;i++){float px=i+.5f,py=j+.5f;float w1=((px-x[0])*(y[2]-y[0])-(x[2]-x[0])*(py-y[0]))/A,w2=((x[1]-x[0])*(py-y[0])-(px-x[0])*(y[1]-y[0]))/A;float d=0;if(w1<0||w2<0||w1+w2>1){float bd=1e9f,bu=0,bv=0;for(int e=0;e<3;e++){int a=e,b=(e+1)%3;float ex=x[b]-x[a],ey=y[b]-y[a];float q=((px-x[a])*ex+(py-y[a])*ey)/max(1e-9f,ex*ex+ey*ey);q=max(0.f,min(1.f,q));float cx=x[a]+ex*q,cy=y[a]+ey*q;float dd=(cx-px)*(cx-px)+(cy-py)*(cy-py);if(dd<bd){bd=dd;float w[3]={0,0,0};w[a]=1-q;w[b]=q;bu=w[1];bv=w[2];}}d=sqrtf(bd);if(d>1.45f)continue;w1=bu;w2=bv;}
   size_t k=(size_t)pg*W*H+j*W+i;if(d<pr[k]){pr[k]=d;tx[k]=Tx{(int)t,w1,w2};}}}
 vector<uint32_t> act;for(size_t k=0;k<NT;k++)if(tx[k].t>=0)act.push_back(k);
 auto posOf=[&](const Tx&q){int*i=&T[q.t*3];float w=1-q.u-q.v;return P[i[0]]*w+P[i[1]]*q.u+P[i[2]]*q.v;};
 auto nrmOf=[&](const Tx&q){int*i=&T[q.t*3];float w=1-q.u-q.v;return norm(N[i[0]]*w+N[i[1]]*q.u+N[i[2]]*q.v);};
 auto geoN=[&](int t){int*i=&T[t*3];return norm(cross(P[i[1]]-P[i[0]],P[i[2]]-P[i[0]]));};
 vector<int> vb=D["vb_idx"].i;fprintf(stderr,"tris %zu texels %zu/%zu verts %zu lights %d\n",nt,act.size(),NT,vb.size(),nL);
 radLM.assign(NT,V3());irrLM.assign(NT,V3());dirLM.assign(NT,V3());sunLM.assign(NT,0);invLM.assign(NT,0);radV.assign(nv,V3());irrV.assign(nv,V3());dirV.assign(nv,V3());sunV.assign(nv,0);vector<V3> locLM(NT),locV(nv);vector<float> invV(nv,0.f);
 // local footprint for jitter
 auto jit=[&](const Tx&q,Rng&r){int*i=&T[q.t*3];float x0=UV[i[0]*2]*W,y0=UV[i[0]*2+1]*H,x1=UV[i[1]*2]*W,y1=UV[i[1]*2+1]*H,x2=UV[i[2]*2]*W,y2=UV[i[2]*2+1]*H;float A=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0);float dx=(r.f()-.5f),dy=(r.f()-.5f);float du=(dx*(y2-y0)-(x2-x0)*dy)/A,dv=((x1-x0)*dy-dx*(y1-y0))/A;float u=q.u+du,v=q.v+dv;if(u<0||v<0||u+v>1){u=q.u;v=q.v;}return Tx{q.t,u,v};};
 auto sunVis=[&](V3 n,auto pf,int S,Rng&r){if(dot(n,sunD)<=0.0f)return 0.f;float v=0,cx=r.f(),cy=r.f();for(int s=0;s<S;s++){float a=cx+s*g1,b=cy+s*g2;a-=floorf(a);b-=floorf(b);V3 d=cone(sunD,sunA,a,b);V3 p=pf(r);if(!occ(p+n*.004f,d,1e6f,r))v+=1;}return v/S;};
 par(act.size(),512,[&](size_t a){size_t k=act[a];Rng r(k+1);Tx q=tx[k];V3 n=nrmOf(q),gn=geoN(q.t);if(dot(gn,n)<0&&(TF[q.t]&1))gn=gn*-1;auto pf=[&](Rng&r){return posOf(jit(q,r))+gn*.002f;};sunLM[k]=sunVis(n,pf,sunS,r);V3 L;if(nL)for(int s=0;s<4;s++)L=L+lights(pf(r),n,r)*.25f;locLM[k]=L;radLM[k]=sunC*(sunLM[k]*max(0.f,dot(n,sunD)))+L;});
 par(vb.size(),256,[&](size_t a){int k=vb[a];Rng r(k+77777777);V3 n=norm(N[k]);V3 p=P[k]+n*.012f;auto pf=[&](Rng&){return p;};sunV[k]=sunVis(n,pf,sunS,r);locV[k]=lights(p,n,r);radV[k]=sunC*(sunV[k]*max(0.f,dot(n,sunD)))+locV[k];});
 for(int it=0;it<iters;it++){int S=it==iters-1?sppF:sppG;
  par(act.size(),256,[&](size_t a){size_t k=act[a];Rng r((uint64_t)(k+1)*(it+3));Tx q=tx[k];V3 n=nrmOf(q),gn=geoN(q.t);if(dot(gn,n)<0)gn=gn*-1;auto pf=[&](Rng&r){return posOf(jit(q,r))+gn*.002f;};G o=gather(pf,n,S,r,false);irrLM[k]=o.irr;dirLM[k]=o.dir;invLM[k]=o.inv;});
  par(vb.size(),128,[&](size_t a){int k=vb[a];Rng r((uint64_t)(k+9)*(it+5)+99);V3 n=norm(N[k]);V3 p=P[k]+n*.015f;auto pf=[&](Rng&){return p;};G o=gather(pf,n,S,r,false);irrV[k]=o.irr;dirV[k]=o.dir;invV[k]=o.inv;});
  // vertices buried in other geometry borrow light from the free vertices of the same surface
  for(int pass=0;pass<4;pass++){vector<V3> si(nv),sd(nv);vector<float> c(nv,0.f),ss(nv,0.f);bool any=false;for(size_t t=0;t<nt;t++){if(TP[t]>=0)continue;for(int e=0;e<3;e++){int a=T[t*3+e];if(invV[a]<=.42f)continue;for(int f=1;f<3;f++){int b=T[t*3+(e+f)%3];if(invV[b]<=.42f){si[a]=si[a]+irrV[b];sd[a]=sd[a]+dirV[b];ss[a]+=sunV[b];c[a]++;any=true;}}}}if(!any)break;for(size_t a=0;a<nv;a++)if(c[a]>0){irrV[a]=si[a]*(.8f/c[a]);dirV[a]=sd[a]*(1/c[a]);sunV[a]=ss[a]/c[a];invV[a]=.41f;}}
  // invalid texels take the average of valid neighbours
  for(int pass=0;pass<6;pass++){vector<uint32_t> bad;for(auto k:act)if(invLM[k]>.25f)bad.push_back(k);if(bad.empty())break;vector<pair<uint32_t,array<V3,2>>> fix;vector<float> ns;for(auto k:bad){int pg=k/((size_t)W*H);int rem=k%((size_t)W*H);int x=rem%W,y=rem/W;V3 s,d;float c=0,sv=0;for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){int X=x+i,Y=y+j;if(X<0||Y<0||X>=W||Y>=H)continue;size_t q=(size_t)pg*W*H+Y*W+X;if(tx[q].t<0||invLM[q]>.25f)continue;if(len(posOf(tx[q])-posOf(tx[k]))>1.2f)continue;s=s+irrLM[q];d=d+dirLM[q];sv+=sunLM[q];c++;}if(c>0){fix.push_back({k,array<V3,2>{s*(1/c),d*(1/c)}});ns.push_back(sv/c);}}for(size_t i=0;i<fix.size();i++){auto k=fix[i].first;irrLM[k]=fix[i].second[0];dirLM[k]=fix[i].second[1];sunLM[k]=ns[i];invLM[k]=.24f;}}
  // edge aware a-trous filter
  if(den>0){int lv=it==iters-1?den:2;for(int l=0;l<lv;l++){int st=1<<l;vector<V3> ni(NT),nd(NT);par(act.size(),1024,[&](size_t a){size_t k=act[a];int pg=k/((size_t)W*H);int rem=k%((size_t)W*H);int x=rem%W,y=rem/W;V3 p=posOf(tx[k]),n=nrmOf(tx[k]);float lc=lum(irrLM[k]);V3 s,d;float w=0;static const float K[3]={.375f,.25f,.0625f};float R=len(posOf(Tx{tx[k].t,tx[k].u,tx[k].v})-p);(void)R;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){int X=x+i*st,Y=y+j*st;if(X<0||Y<0||X>=W||Y>=H)continue;size_t q=(size_t)pg*W*H+Y*W+X;if(tx[q].t<0)continue;V3 nn=nrmOf(tx[q]);float c=dot(n,nn);if(c<.9f)continue;float dp=len(posOf(tx[q])-p);if(dp>.22f*st*3)continue;float ll=lum(irrLM[q]);float e=fabsf(ll-lc)/(.12f+.25f*(ll+lc));float g=K[abs(i)]*K[abs(j)]*exp(-e*e*(it==iters-1?1.6f:.8f));s=s+irrLM[q]*g;d=d+dirLM[q]*g;w+=g;}ni[k]=w>0?s*(1/w):irrLM[k];nd[k]=w>0?d*(1/w):dirLM[k];});for(auto k:act){irrLM[k]=ni[k];dirLM[k]=nd[k];}}}
  par(act.size(),4096,[&](size_t a){size_t k=act[a];V3 n=nrmOf(tx[k]);radLM[k]=sunC*(sunLM[k]*max(0.f,dot(n,sunD)))+locLM[k]+irrLM[k];});
  par(vb.size(),4096,[&](size_t a){int k=vb[a];V3 n=norm(N[k]);radV[k]=sunC*(sunV[k]*max(0.f,dot(n,sunD)))+locV[k]+irrV[k];});
  fprintf(stderr,"iter %d done\n",it);}
 for(auto k:act)irrLM[k]=irrLM[k]+locLM[k];for(int k:vb)irrV[k]=irrV[k]+locV[k];
 // probes
 Dict R;auto put3=[&](const char*k,vector<V3>&a,vector<int> d){Arr r;r.t='f';r.d=d;r.f.resize(a.size()*3);memcpy(r.f.data(),a.data(),a.size()*12);R[k]=move(r);};
 vector<int> pd=D["probe_dim"].i;if(pd.size()==3&&pd[0]*pd[1]*pd[2]>0){V3 O(D["probe_org"].f[0],D["probe_org"].f[1],D["probe_org"].f[2]),S(D["probe_step"].f[0],D["probe_step"].f[1],D["probe_step"].f[2]);size_t n=(size_t)pd[0]*pd[1]*pd[2];vector<float> sh(n*12),sv(n),ok(n);int M=max(256,sppF);
  par(n,8,[&](size_t k){int x=k%pd[0],y=(k/pd[0])%pd[1],z=k/(pd[0]*pd[1]);V3 p=O+V3(x*S.x,y*S.y,z*S.z);Rng r(k*31+7);float cx=r.f(),cy=r.f();float c[12]={0};float bk=0;for(int s=0;s<M;s++){float u=cx+s*g1,v=cy+s*g2;u-=floorf(u);v-=floorf(v);float zc=1-2*u,rr=sqrtf(max(0.f,1-zc*zc)),ph=2*M_PI*v;V3 d(rr*cosf(ph),zc,rr*sinf(ph));RTCRayHit h;V3 L;if(hit(p,d,1e6f,r,h)){bool b;L=radiance(h,d,b);if(b){bk+=1;continue;}}else L=skyAt(d);float m=lum(L);if(m>30)L=L*(30/m);float q[3]={L.x,L.y,L.z};for(int i=0;i<3;i++){c[i*4]+=q[i];c[i*4+1]+=q[i]*d.x*2;c[i*4+2]+=q[i]*d.y*2;c[i*4+3]+=q[i]*d.z*2;}}float w=1/max(1.f,M-bk);for(int i=0;i<12;i++)sh[k*12+i]=c[i]*w;ok[k]=bk/M;V3 up=norm(sunD);float vs=0;for(int s=0;s<16;s++){V3 j((r.f()-.5f)*.5f,(r.f()-.5f)*.5f,(r.f()-.5f)*.5f);if(!occ(p+j,cone(sunD,sunA,r.f(),r.f()),1e6f,r))vs+=1.f/16;}(void)up;sv[k]=vs;for(int i=0;i<nL;i++){const float*l=&LG[i*12];V3 d=V3(l[0],l[1],l[2])-p;float Q=len(d);if(Q>l[6])continue;d=d*(1/max(Q,1e-4f));float a=Q/l[6];a=1-a*a;a=a*a/(Q*Q*.6f+.35f);if(l[7]>.5f){float co=-dot(d,V3(l[8],l[9],l[10]));if(co<l[11])continue;float t=min(1.f,(co-l[11])/max(.02f,(1-l[11])*.55f));a*=t*t*(3-2*t);}if(occ(p,d,Q-.06f,r))continue;for(int i2=0;i2<3;i2++){float e=l[3+i2]*a*.5f;sh[k*12+i2*4]+=e*.5f;sh[k*12+i2*4+1]+=e*d.x;sh[k*12+i2*4+2]+=e*d.y;sh[k*12+i2*4+3]+=e*d.z;}}});
  // probes buried in geometry copy their neighbours
  for(int pass=0;pass<4;pass++){vector<float> s2=sh,v2=sv,o2=ok;for(size_t k=0;k<n;k++)if(ok[k]>.12f){int x=k%pd[0],y=(k/pd[0])%pd[1],z=k/(pd[0]*pd[1]);float c=0;float a[13]={0};for(int dz=-1;dz<=1;dz++)for(int dy=-1;dy<=1;dy++)for(int dx=-1;dx<=1;dx++){int X=x+dx,Y=y+dy,Z=z+dz;if(X<0||Y<0||Z<0||X>=pd[0]||Y>=pd[1]||Z>=pd[2])continue;size_t q=X+(size_t)pd[0]*(Y+(size_t)pd[1]*Z);if(ok[q]>.12f)continue;float w=1.f/(abs(dx)+2*abs(dy)+abs(dz)+.001f);for(int i=0;i<12;i++)a[i]+=sh[q*12+i]*w;a[12]+=sv[q]*w;c+=w;}if(c>0){for(int i=0;i<12;i++)s2[k*12+i]=a[i]/c;v2[k]=a[12]/c;o2[k]=0;}}sh=s2;sv=v2;ok=o2;}
  Arr a;a.t='f';a.d={pd[2],pd[1],pd[0],12};a.f=sh;R["probe_sh"]=a;Arr b;b.t='f';b.d={pd[2],pd[1],pd[0]};b.f=sv;R["probe_sun"]=b;}
 // panoramas
 vector<float> pp=D["pano_pos"].f;if(pp.size()){int ph=D["pano_res"].i[0],pw=ph*2;size_t n=pp.size()/3;vector<V3> im(n*pw*ph);par(n*ph,1,[&](size_t j){int q=j/ph,y=j%ph;V3 p(pp[q*3],pp[q*3+1],pp[q*3+2]);Rng r(j+5);for(int x=0;x<pw;x++){V3 s;const int M=24;for(int k=0;k<M;k++){float u=(x+r.f())/pw,v=(y+r.f())/ph;float th=v*M_PI,ph2=(u-.5f)*2*M_PI;V3 d(sinf(th)*sinf(ph2),cosf(th),-sinf(th)*cosf(ph2));RTCRayHit h;V3 L;if(hit(p,d,1e6f,r,h)){bool b;L=radiance(h,d,b);}else L=skyAt(d);float m=lum(L);if(m>24)L=L*(24/m);s=s+L;}im[(size_t)q*pw*ph+y*pw+x]=s*(1.f/M);}});put3("pano",im,{(int)n,ph,pw,3});}
 // dilate for bilinear filtering
 vector<uint8_t> cov(NT);for(auto k:act)cov[k]=1;for(int pass=0;pass<8;pass++){vector<uint8_t> c2=cov;par((size_t)pages*H,8,[&](size_t j){int pg=j/H,y=j%H;for(int x=0;x<W;x++){size_t k=(size_t)pg*W*H+y*W+x;if(cov[k])continue;V3 s,d;float sv=0,c=0;for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){int X=x+a,Y=y+b;if(X<0||Y<0||X>=W||Y>=H)continue;size_t q=(size_t)pg*W*H+Y*W+X;if(!cov[q])continue;s=s+irrLM[q];d=d+dirLM[q];sv+=sunLM[q];c++;}if(c>0){irrLM[k]=s*(1/c);dirLM[k]=d*(1/c);sunLM[k]=sv/c;c2[k]=1;}}});cov=c2;}
 put3("lm_irr",irrLM,{pages,H,W,3});put3("lm_dir",dirLM,{pages,H,W,3});{Arr a;a.t='f';a.d={pages,H,W};a.f=sunLM;R["lm_sun"]=a;}
 {vector<V3> i(vb.size()),d(vb.size());vector<float> s(vb.size());for(size_t a=0;a<vb.size();a++){i[a]=irrV[vb[a]];d[a]=dirV[vb[a]];s[a]=sunV[vb[a]];}put3("vb_irr",i,{(int)vb.size(),3});put3("vb_dir",d,{(int)vb.size(),3});Arr a;a.t='f';a.d={(int)vb.size()};a.f=s;R["vb_sun"]=a;}
 save(argv[2],R);return 0;}
