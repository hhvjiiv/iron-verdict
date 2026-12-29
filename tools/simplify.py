"""Thin, correctly typed bindings to the meshoptimizer library that ships with the pip package."""
import ctypes as C, numpy as np
from meshoptimizer._loader import lib
U, F, B, Z = C.POINTER(C.c_uint), C.POINTER(C.c_float), C.POINTER(C.c_ubyte), C.c_size_t
def _f(n, args, res=Z): f = getattr(lib, n); f.argtypes = args; f.restype = res; return f
_simp = _f('meshopt_simplify', [U, U, Z, F, Z, Z, Z, C.c_float, C.c_uint, F]); _attr = _f('meshopt_simplifyWithAttributes', [U, U, Z, F, Z, Z, F, Z, F, Z, B, Z, C.c_float, C.c_uint, F])
_cache = _f('meshopt_optimizeVertexCache', [U, U, Z, Z], None)
u = lambda a: a.ctypes.data_as(U); f = lambda a: a.ctypes.data_as(F)
ABS, BORDER, PRUNE = 4, 1, 8
def simplify(tri, v, err=.01, target=0, opt=ABS):
    i = np.ascontiguousarray(tri, np.uint32).ravel(); v = np.ascontiguousarray(v, np.float32); o = np.zeros(len(i), np.uint32); e = np.zeros(1, np.float32); n = _simp(u(o), u(i), len(i), f(v), len(v), 12, target * 3, err, opt, f(e)); return o[:n].reshape(-1, 3).astype(np.int32), float(e[0])
def simplify_attr(tri, v, attr, weights, err=.01, target=0, opt=ABS):
    i = np.ascontiguousarray(tri, np.uint32).ravel(); v = np.ascontiguousarray(v, np.float32); a = np.ascontiguousarray(attr, np.float32); w = np.ascontiguousarray(weights, np.float32); lk = np.zeros(len(v), np.uint8); o = np.zeros(len(i), np.uint32); e = np.zeros(1, np.float32)
    n = _attr(u(o), u(i), len(i), f(v), len(v), 12, f(a), a.shape[1] * 4, f(w), a.shape[1], lk.ctypes.data_as(B), target * 3, err, opt, f(e)); return o[:n].reshape(-1, 3).astype(np.int32), float(e[0])
def cache(tri, nv): i = np.ascontiguousarray(tri, np.uint32).ravel(); o = np.zeros(len(i), np.uint32); _cache(u(o), u(i), len(i), nv); return o.reshape(-1, 3).astype(np.int32)
def compact(tri, *streams):
    """drops vertices no triangle uses any more"""
    k, inv = np.unique(tri.ravel(), return_inverse=True); return (inv.reshape(-1, 3).astype(np.int32), *[None if s is None else s[k] for s in streams])
_sc = _f('meshopt_simplifyScale', [F, Z, Z], C.c_float)
_sl = _f('meshopt_simplifySloppy', [U, U, Z, F, Z, Z, Z, C.c_float, F]) # signature up to 0.25
def sloppy(tri, v, err=.02, target=0):
    """ignores topology, for silhouettes in the distance. err in metres"""
    i = np.ascontiguousarray(tri, np.uint32).ravel(); v = np.ascontiguousarray(v, np.float32); o = np.zeros(len(i), np.uint32); e = np.zeros(1, np.float32); k = _sc(f(v), len(v), 12); n = _sl(u(o), u(i), len(i), f(v), len(v), 12, target * 3, err / k, f(e)); return o[:n].reshape(-1, 3).astype(np.int32), float(e[0]) * k
