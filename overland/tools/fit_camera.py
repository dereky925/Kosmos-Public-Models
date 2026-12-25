"""Solve a pinhole camera from 2D<->3D correspondences.

Vehicle frame (same as Blender): +Z up, -Y forward, +X vehicle-left, metres,
origin on the ground midway between the axles.

Usage: python3 fit_camera.py view.json [out.json]
view.json: {"image": "path", "points": [{"name":..,"px":[u,v],"xyz":[x,y,z]}],
            "focal_px": optional initial guess, "fix_focal": false}
Needs >= 6 well-spread, non-coplanar points. Output: camera position,
rotation matrix, focal length (px), RMS reprojection error.
"""
import json, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np
from PIL import Image


def rodrigues(rv):
    t = np.linalg.norm(rv)
    if t < 1e-12:
        return np.eye(3)
    k = rv / t
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def to_rotvec(M):
    t = np.arccos(np.clip((np.trace(M) - 1) / 2, -1, 1))
    if t < 1e-9:
        return np.zeros(3)
    if t > np.pi - 1e-4:
        w, v = np.linalg.eigh(M)
        return v[:, np.argmax(w)] * t
    return t / (2 * np.sin(t)) * np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])


def least_squares(fun, p0, iters=60):
    """Levenberg-Marquardt with soft-L1 weighting (scale 8 px)."""
    def robust(p):
        r = fun(p) / 8.0
        return 8.0 * np.sign(r) * np.sqrt(2 * (np.sqrt(1 + r * r) - 1))
    p = np.array(p0, float); r = robust(p); c = r @ r; lam = 1e-2
    for _ in range(iters):
        h = 1e-6 * np.maximum(1.0, np.abs(p))
        J = np.stack([(robust(p + np.eye(len(p))[i] * h[i]) - r) / h[i] for i in range(len(p))], 1)
        A = J.T @ J; g = J.T @ r
        step = np.linalg.lstsq(A + lam * np.diag(np.diag(A) + 1e-9), -g, rcond=None)[0]
        r2 = robust(p + step); c2 = r2 @ r2
        if c2 < c:
            done = c - c2 < 1e-9 * c
            p, r, c, lam = p + step, r2, c2, lam / 3
            if done:
                break
        else:
            lam *= 4
            if lam > 1e8:
                break
    return p, c


def project(params, xyz, size, f=None):
    rv, pos = params[:3], params[3:6]
    f = params[6] if f is None else f
    cam = (xyz - pos) @ rodrigues(rv).T          # OpenCV: +x right, +y down, +z forward
    z = np.where(cam[:, 2] < 0.05, 0.05, cam[:, 2])
    return f * cam[:, :2] / z[:, None] + np.array(size) / 2


def look_at(pos, target=(0, 0, 0.7)):
    fwd = np.array(target) - pos; fwd = fwd / np.linalg.norm(fwd)
    right = np.cross(fwd, (0, 0, 1.0)); right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    return to_rotvec(np.stack([right, down, fwd]))


def solve(px, xyz, size, f0=None, fix=False):
    f0 = f0 or size[0] * 1.2
    n = 6 if fix else 7

    def res(p):
        if fix:
            return (project(p, xyz, size, f0) - px).ravel()
        return np.r_[(project(p, xyz, size) - px).ravel(), 4 * np.log(max(p[6], 1) / f0)]

    starts = []
    for az in range(0, 360, 30):
        for dist in (4.0, 9.0, 20.0):
            for h in (0.8, 2.5):
                a = np.radians(az)
                pos = np.array([dist * np.cos(a), dist * np.sin(a), h])
                p0 = np.r_[look_at(pos), pos, f0 * (1 if fix else dist / 9.0)][:n]
                starts.append(least_squares(res, p0, iters=8))
    starts.sort(key=lambda t: t[1])
    best = min((least_squares(res, p, iters=120) for p, _ in starts[:5]), key=lambda t: t[1])
    p = best[0] if not fix else np.r_[best[0], f0]
    err = project(p, xyz, size) - px
    return p, float(np.sqrt((err ** 2).sum(1).mean())), err


if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    size = Image.open(spec["image"]).size
    px = np.array([q["px"] for q in spec["points"]], float)
    xyz = np.array([q["xyz"] for q in spec["points"]], float)
    p, rms, err = solve(px, xyz, size, spec.get("focal_px"), spec.get("fix_focal", False))
    out = {"image": spec["image"], "size": list(size), "position": p[3:6].tolist(),
           "world_to_cv": rodrigues(p[:3]).tolist(), "focal_px": float(p[6]), "rms_px": rms,
           "residuals": {q["name"]: [round(float(a), 1) for a in e] for q, e in zip(spec["points"], err)}}
    json.dump(out, open(sys.argv[2], "w") if len(sys.argv) > 2 else sys.stdout, indent=1)
    print(f"\nrms {rms:.1f}px focal {p[6]:.0f}px camera {np.round(p[3:6],2)}", file=sys.stderr)
