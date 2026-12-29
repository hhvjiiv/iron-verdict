// Marks the triangles the sun can reach. Input: int nv, float3 v[nv], int nt, int3 t[nt], float3 toSun. Output: nt bytes.
// Only those can ever be the nearest surface in the sun's depth map, everything else is dead weight there.
#include <embree4/rtcore.h>
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <thread>
#include <vector>
using namespace std;
int main(int c, char** a) {
	FILE* f = fopen(a[1], "rb"); int nv, nt; if (!f || fread(&nv, 4, 1, f) != 1) return 1; vector<float> v(nv * 3); if (fread(v.data(), 12, nv, f) != (size_t)nv || fread(&nt, 4, 1, f) != 1) return 1; vector<int> t(nt * 3); if (fread(t.data(), 12, nt, f) != (size_t)nt) return 1; float s[3]; if (fread(s, 4, 3, f) != 3) return 1; fclose(f);
	RTCDevice d = rtcNewDevice(nullptr); RTCScene sc = rtcNewScene(d); rtcSetSceneFlags(sc, RTC_SCENE_FLAG_ROBUST); RTCGeometry g = rtcNewGeometry(d, RTC_GEOMETRY_TYPE_TRIANGLE); void* vb = rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, 12, nv); void* ib = rtcSetNewGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, nt); copy(v.begin(), v.end(), (float*)vb); copy(t.begin(), t.end(), (int*)ib); rtcCommitGeometry(g); rtcAttachGeometry(sc, g); rtcReleaseGeometry(g); rtcCommitScene(sc);
	vector<uint8_t> out(nt, 0); atomic<int> next{0}; vector<thread> th;
	for (unsigned k = 0; k < max(1u, thread::hardware_concurrency()); k++) th.emplace_back([&] {
		for (;;) {
			int b = next.fetch_add(512); if (b >= nt) return;
			for (int i = b; i < min(nt, b + 512); i++) {
				const float *A = &v[t[i * 3] * 3], *B = &v[t[i * 3 + 1] * 3], *C = &v[t[i * 3 + 2] * 3]; float e[3], q[3], n[3]; for (int j = 0; j < 3; j++) { e[j] = B[j] - A[j]; q[j] = C[j] - A[j]; }
				n[0] = e[1] * q[2] - e[2] * q[1]; n[1] = e[2] * q[0] - e[0] * q[2]; n[2] = e[0] * q[1] - e[1] * q[0]; float ar = sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) * .5f; if (ar < 1e-9f) continue;
				int N = max(2, min(26, (int)ceilf(sqrtf(ar / .006f)))); // grid steps along an edge, about 8 cm apart
				for (int x = 0; x <= N && !out[i]; x++) for (int y = 0; x + y <= N; y++) {
					float u = (x + .02f) / (N + .06f), w = (y + .02f) / (N + .06f); RTCRay r; r.org_x = A[0] + e[0] * u + q[0] * w + s[0] * .004f; r.org_y = A[1] + e[1] * u + q[1] * w + s[1] * .004f; r.org_z = A[2] + e[2] * u + q[2] * w + s[2] * .004f; r.dir_x = s[0]; r.dir_y = s[1]; r.dir_z = s[2]; r.tnear = 0; r.tfar = 400; r.mask = -1; r.flags = 0; r.time = 0; rtcOccluded1(sc, &r); if (r.tfar > 0) { out[i] = 1; break; }
				}
			}
		}
	});
	for (auto& x : th) x.join(); f = fopen(a[2], "wb"); fwrite(out.data(), 1, nt, f); fclose(f); return 0;
}
