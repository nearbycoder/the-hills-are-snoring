"""A sheet of cloth on stuffing: Foeppl-von Karman plate on a torus, solved with FFTs.

The cloth has a little more material than the area it covers (growth g), the stuffing pushes it up, and every
seam and stitch holds it, both down and sideways. Puckers, gathers and soft wrinkles come out by themselves
and tile exactly. Units: tiles; stretching modulus 1; B = bending stiffness (tile^2).
"""
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from common import SIZE, WORKERS, F, freqs, rfft2, irfft2


class Sheet:
    """state: height h and sideways movement u, v of the cloth (a thread that belongs at X lies at X + u)"""

    def __init__(self, n, B=6e-5, dt=.25, du=.25, beta=.92, safety=1.6, floor=1.):
        self.n, self.B, self.dt, self.beta, self.safety, self.floor = n, B, dt, beta, safety, floor
        ky, kx = freqs(n)
        kyd, kxd = ky.copy(), kx.copy()          # derivatives: the Nyquist rows carry no sign
        kyd[n // 2] = 0
        kxd[0, -1] = 0
        self.ky, self.kx = kyd, kxd
        self.k2 = kx ** 2 + ky ** 2
        kc = np.pi * n / SIZE * .72
        self.calm = np.exp(-(np.sqrt(self.k2) / kc) ** 16).astype(F)
        self.bk4 = (B * self.k2 ** 2).astype(F)
        self.preu = (1 / (1 / du + self.k2) * self.calm).astype(F)
        self.set_c(1.)
        w = max(1, WORKERS)
        e = np.linspace(0, n, w + 1).astype(int)
        self.rows = [slice(e[i], e[i + 1]) for i in range(w)]
        self.pool = ThreadPoolExecutor(w)
        self.h = np.zeros((n, n), F)
        self.u = np.zeros((n, n), F)
        self.v = np.zeros((n, n), F)

    def set_c(self, c):
        """c must stay above the stretching stiffness, which grows with the steepest slope squared"""
        self.c = c
        self.pre = (1 / (1 / self.dt + c * self.k2 + self.bk4) * self.calm).astype(F)

    def par(self, fn):
        list(self.pool.map(fn, self.rows))

    def run(self, steps, g, push, hmax, pin, target, hold, log=0):
        """Momentum descent on the energy of the sheet, preconditioned by its own stiffness.
        push: upward pressure, hmax: height at which the stuffing stops pushing,
        pin: holding stiffness (< 3 / dt) towards height target, hold: holding stiffness sideways"""
        n, kx, ky = self.n, self.kx, self.ky
        h, u, v = self.h, self.u, self.v
        H, U, V = rfft2(h), rfft2(u), rfft2(v)
        mh, mu, mv = np.zeros_like(H), np.zeros_like(H), np.zeros_like(H)
        k0 = (push / hmax + pin).astype(F)
        f0 = (push + pin * target).astype(F)
        sxx, sxy, syy, qx, qy, fz, fx, fy = (np.empty((n, n), F) for _ in range(8))
        a1, a2, a3, a4, a5 = (np.empty_like(H) for _ in range(5))
        beta, fl = F(self.beta), F(self.floor)
        steep = 0.
        for i in range(steps):
            def s1(r):
                ix, iy = 1j * kx, 1j * ky[r]
                np.multiply(H[r], ix, out=a1[r])
                np.multiply(H[r], iy, out=a2[r])
                np.multiply(U[r], ix, out=a3[r])
                np.multiply(V[r], iy, out=a4[r])
                a5[r] = .5 * (U[r] * iy + V[r] * ix)
            self.par(s1)
            hx, hy, exx, eyy, exy = (irfft2(a, n) for a in (a1, a2, a3, a4, a5))
            if i % 5 == 0:
                steep = float(np.percentile(hx[::4, ::4] ** 2 + hy[::4, ::4] ** 2, 99.95))
                want = float(np.clip(self.safety * steep + .15, .3, 14))
                if want > self.c or want < .7 * self.c:
                    self.set_c(want)

            def s2(r):
                x, y = hx[r], hy[r]
                sxx[r] = exx[r] + .5 * x * x - g[0][r]
                sxy[r] = exy[r] + .5 * x * y - g[1][r]
                syy[r] = eyy[r] + .5 * y * y - g[2][r]
                qx[r] = sxx[r] * x + sxy[r] * y
                qy[r] = sxy[r] * x + syy[r] * y
                fz[r] = f0[r] - k0[r] * h[r] - fl * np.minimum(h[r], 0)
                fx[r] = -hold[r] * u[r]
                fy[r] = -hold[r] * v[r]
            self.par(s2)
            Sxx, Sxy, Syy, Qx, Qy, Fz, Fx, Fy = (rfft2(a) for a in (sxx, sxy, syy, qx, qy, fz, fx, fy))

            def s3(r):
                ix, iy = 1j * kx, 1j * ky[r]
                mh[r] = beta * mh[r] + (ix * Qx[r] + iy * Qy[r] - self.bk4[r] * H[r] + Fz[r]) * self.pre[r]
                mu[r] = beta * mu[r] + (ix * Sxx[r] + iy * Sxy[r] + Fx[r]) * self.preu[r]
                mv[r] = beta * mv[r] + (ix * Sxy[r] + iy * Syy[r] + Fy[r]) * self.preu[r]
                H[r] += mh[r]
                U[r] += mu[r]
                V[r] += mv[r]
            self.par(s3)
            h, u, v = irfft2(H, n), irfft2(U, n), irfft2(V, n)
            if log and (i + 1) % log == 0:
                print(f'   step {i + 1}: max {h.max():.3f} mean {h.mean():.3f} moving {np.abs(irfft2(mh, n)).max():.4f} '
                      f'sideways {np.abs(u).max():.3f} steep {steep ** .5:.2f} c {self.c:.2f}', flush=True)
        self.h, self.u, self.v = h, u, v
        return h
