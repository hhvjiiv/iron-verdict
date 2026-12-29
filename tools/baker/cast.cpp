// Ray queries for the prop baker. g++ -O3 -march=native -std=c++17 cast.cpp -o cast -lembree4 -lpthread
// in : int nv, float3 v[nv], int nt, int3 t[nt], int nr, {float3 o, float3 d, float tmax, float want}[nr], int na, {float3 p, float3 n}[na], float aoDist, int aoRays, int visDirs
//      want: 0 any surface, 1 only surfaces facing the ray, 2 only surfaces facing away
// out: {int tri, float u, float v, float t}[nr], float ao[na], uint8 visible[nt] (when visDirs > 0)
#include <embree4/rtcore.h>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <thread>
#include <vector>
using namespace std;
struct Ray { float o[3], d[3], tmax, want; };
struct Hit { int tri; float u, v, t; };
struct Ctx { RTCRayQueryContext c; int want; };
static void filt(const RTCFilterFunctionNArguments* a) {
	if (a->valid[0] != -1) return; int w = ((Ctx*)a->context)->want; if (!w) return; const RTCHit* h = (const RTCHit*)a->hit; const RTCRay* r = (const RTCRay*)a->ray;
	float s = h->Ng_x * r->dir_x + h->Ng_y * r->dir_y + h->Ng_z * r->dir_z; if ((w == 1) != (s < 0)) a->valid[0] = 0;
}
template <class F> static void par(int n, int grain, F fn) {
	atomic<int> next{0}; vector<thread> th; for (unsigned k = 0; k < max(1u, thread::hardware_concurrency()); k++) th.emplace_back([&] { for (;;) { int b = next.fetch_add(grain); if (b >= n) return; for (int i = b; i < min(n, b + grain); i++) fn(i); } }); for (auto& t : th) t.join();
}
int main(int argc, char** argv) {
	if (argc < 3) return 1; FILE* f = fopen(argv[1], "rb"); if (!f) return 1; auto rd = [&](void* p, size_t s, size_t n) { if (fread(p, s, n, f) != n) { fprintf(stderr, "short input\n"); exit(1); } };
	int nv, nt, nr, na, rays, dirs; float dist; rd(&nv, 4, 1); vector<float> v(nv * 3); rd(v.data(), 12, nv); rd(&nt, 4, 1); vector<int> t(nt * 3); rd(t.data(), 12, nt); rd(&nr, 4, 1); vector<Ray> r(nr); rd(r.data(), sizeof(Ray), nr); rd(&na, 4, 1); vector<float> a(na * 6); rd(a.data(), 24, na); rd(&dist, 4, 1); rd(&rays, 4, 1); rd(&dirs, 4, 1); fclose(f);
	RTCDevice d = rtcNewDevice(nullptr); RTCScene sc = rtcNewScene(d); rtcSetSceneFlags(sc, RTC_SCENE_FLAG_ROBUST); RTCGeometry g = rtcNewGeometry(d, RTC_GEOMETRY_TYPE_TRIANGLE);
	float* vb = (float*)rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, nv); for (int i = 0; i < nv * 3; i++) vb[i] = v[i]; int* ib = (int*)rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, nt); for (int i = 0; i < nt * 3; i++) ib[i] = t[i];
	rtcSetGeometryIntersectFilterFunction(g, filt); rtcCommitGeometry(g); rtcAttachGeometry(sc, g); rtcReleaseGeometry(g); rtcCommitScene(sc);
	vector<Hit> h(nr); par(nr, 2048, [&](int i) {
		Ctx c; rtcInitRayQueryContext(&c.c); c.want = (int)r[i].want; RTCIntersectArguments A; rtcInitIntersectArguments(&A); A.context = &c.c; RTCRayHit q; q.ray.org_x = r[i].o[0]; q.ray.org_y = r[i].o[1]; q.ray.org_z = r[i].o[2]; q.ray.dir_x = r[i].d[0]; q.ray.dir_y = r[i].d[1]; q.ray.dir_z = r[i].d[2];
		q.ray.tnear = 0; q.ray.tfar = r[i].tmax; q.ray.time = 0; q.ray.mask = -1; q.ray.id = 0; q.ray.flags = 0; q.hit.geomID = RTC_INVALID_GEOMETRY_ID; q.hit.instID[0] = RTC_INVALID_GEOMETRY_ID; rtcIntersect1(sc, &q, &A); if (q.hit.geomID == RTC_INVALID_GEOMETRY_ID) h[i] = {-1, 0, 0, 0}; else h[i] = {(int)q.hit.primID, q.hit.u, q.hit.v, q.ray.tfar};
	});
	auto open = [&](const float* p, const float* n, float x, float y, float z, float far) { RTCRay q; q.org_x = p[0]; q.org_y = p[1]; q.org_z = p[2]; q.dir_x = x; q.dir_y = y; q.dir_z = z; q.tnear = 0; q.tfar = far; q.time = 0; q.mask = -1; q.id = 0; q.flags = 0; RTCOccludedArguments A; rtcInitOccludedArguments(&A); rtcOccluded1(sc, &q, &A); return q.tfar >= 0; };
	vector<float> ao(na, 1.f); par(na, 512, [&](int i) {
		const float *p = &a[i * 6], *n = p + 3; float tx[3], b[3]; if (fabsf(n[1]) < .9f) { tx[0] = n[2]; tx[1] = 0; tx[2] = -n[0]; } else { tx[0] = 0; tx[1] = -n[2]; tx[2] = n[1]; } float l = 1 / sqrtf(tx[0] * tx[0] + tx[1] * tx[1] + tx[2] * tx[2]); for (float& x : tx) x *= l; b[0] = n[1] * tx[2] - n[2] * tx[1]; b[1] = n[2] * tx[0] - n[0] * tx[2]; b[2] = n[0] * tx[1] - n[1] * tx[0];
		uint32_t s = i * 2654435761u + 12345u; auto rf = [&] { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s >> 8) / 16777216.f; }; float cx = rf(), cy = rf(), sum = 0; for (int k = 0; k < rays; k++) { float u = cx + k * .7548776662f, w = cy + k * .5698402910f; u -= floorf(u); w -= floorf(w); float q = sqrtf(u), ph = 6.2831853f * w, x = q * cosf(ph), y = q * sinf(ph), z = sqrtf(max(0.f, 1 - u)); sum += open(p, n, tx[0] * x + b[0] * y + n[0] * z, tx[1] * x + b[1] * y + n[1] * z, tx[2] * x + b[2] * y + n[2] * z, dist); } ao[i] = sum / rays;
	});
	vector<uint8_t> vis(dirs > 0 ? nt : 0); if (dirs > 0) {
		float lo[3] = {1e9, 1e9, 1e9}, hi[3] = {-1e9, -1e9, -1e9}; for (int i = 0; i < nv * 3; i++) { lo[i % 3] = min(lo[i % 3], v[i]); hi[i % 3] = max(hi[i % 3], v[i]); } float R = sqrtf(powf(hi[0] - lo[0], 2) + powf(hi[1] - lo[1], 2) + powf(hi[2] - lo[2], 2)), e = R * 1e-4f;
		par(nt, 64, [&](int i) {
			const float *A = &v[t[i * 3] * 3], *B = &v[t[i * 3 + 1] * 3], *C = &v[t[i * 3 + 2] * 3]; float x[3], y[3], n[3]; for (int j = 0; j < 3; j++) { x[j] = B[j] - A[j]; y[j] = C[j] - A[j]; } n[0] = x[1] * y[2] - x[2] * y[1]; n[1] = x[2] * y[0] - x[0] * y[2]; n[2] = x[0] * y[1] - x[1] * y[0]; float l = sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (l < 1e-14f) return; for (float& q : n) q /= l;
			static const float S[4][2] = {{.333f, .333f}, {.12f, .12f}, {.76f, .12f}, {.12f, .76f}}; for (auto& q : S) for (int k = 0; k < dirs; k++) { float z = 1 - 2 * (k + .5f) / dirs, s = sqrtf(1 - z * z), ph = 2.39996323f * k, dx = s * cosf(ph), dy = z, dz = s * sinf(ph); if (dx * n[0] + dy * n[1] + dz * n[2] < .08f) continue; float p[3]; for (int j = 0; j < 3; j++) p[j] = A[j] + x[j] * q[0] + y[j] * q[1] + n[j] * e; if (open(p, n, dx, dy, dz, R * 2)) { vis[i] = 1; return; } }
		});
	}
	f = fopen(argv[2], "wb"); fwrite(h.data(), sizeof(Hit), nr, f); fwrite(ao.data(), 4, na, f); fwrite(vis.data(), 1, vis.size(), f); fclose(f); return 0;
}
