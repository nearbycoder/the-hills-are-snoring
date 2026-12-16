/* Inflates a quilt: a position based cloth solver on a regular grid.
 *
 * The cloth is longer than the ground it is sewn to ("excess"), seams are pinned, batting pushes it outwards.
 * What is left over has nowhere to go and buckles: that gives real puckers along the seams and soft folds in the middle.
 *
 * Grid: ny rows of nx points, periodic in i (nx must be divisible by 4), open in j.
 * Built and called by quilt.py. Threads: Grand Central Dispatch on macOS, plain loops elsewhere.
 */
#include <math.h>
#include <stdlib.h>
#include <string.h>
#ifdef __APPLE__
#include <dispatch/dispatch.h>
#define PARALLEL(n, var) dispatch_apply((size_t)(n), dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^(size_t var)
#define END_PARALLEL );
#else
#define PARALLEL(n, var) for (size_t var = 0; var < (size_t)(n); var++)
#define END_PARALLEL
#endif

typedef struct { float *x, *y, *z; } V3;

/* one constraint between a and b: rest length r, stiffness ks when stretched, kc when squashed */
#define SOLVE(xa, ya, za, wa, xb, yb, zb, wb, r, off)                              \
  do {                                                                             \
    float dx_ = (xb) + (off) - (xa), dy_ = (yb) - (ya), dz_ = (zb) - (za);         \
    float d_ = sqrtf(dx_ * dx_ + dy_ * dy_ + dz_ * dz_) + 1e-9f;                   \
    float c_ = d_ - (r);                                                           \
    float k_ = (c_ > 0 ? ks : kc) * c_ / (d_ * ((wa) + (wb) + 1e-9f));             \
    float sa_ = k_ * (wa), sb_ = k_ * (wb);                                        \
    (xa) += dx_ * sa_; (ya) += dy_ * sa_; (za) += dz_ * sa_;                       \
    (xb) -= dx_ * sb_; (yb) -= dy_ * sb_; (zb) -= dz_ * sb_;                       \
  } while (0)

static void along_row(V3 p, const float *w, const float *r, int nx, int ny, int step, float period, float ks, float kc)
{
  PARALLEL(ny, j) {
    float *x = p.x + j * nx, *y = p.y + j * nx, *z = p.z + j * nx;
    const float *wj = w + j * nx, *rj = r + j * nx;
    for (int colour = 0; colour < 2; colour++)
      for (int s = 0; s < step; s++)
        for (int i = colour * step + s; i < nx; i += 2 * step) {
          int k = i + step; float off = 0;
          if (k >= nx) { k -= nx; off = period; }
          SOLVE(x[i], y[i], z[i], wj[i], x[k], y[k], z[k], wj[k], rj[i], off);
        }
  } END_PARALLEL
}

/* edges from (i, j) to (i + di, j + step) */
static void across_rows(V3 p, const float *w, const float *r, int nx, int ny, int step, int di, float period, float ks, float kc)
{
  for (int colour = 0; colour < 2; colour++)
    PARALLEL(ny / (2 * step) + 1, b) {
      for (int s = 0; s < step; s++) {
        long j = (long)b * 2 * step + colour * step + s, k = j + step;
        if (k >= ny) continue;
        float *restrict xa = p.x + j * nx, *restrict ya = p.y + j * nx, *restrict za = p.z + j * nx;
        float *restrict xb = p.x + k * nx, *restrict yb = p.y + k * nx, *restrict zb = p.z + k * nx;
        const float *restrict wa = w + j * nx, *restrict wb = w + k * nx, *restrict rj = r + j * nx;
        int lo = di < 0 ? -di : 0, hi = di > 0 ? nx - di : nx;
        for (int i = lo; i < hi; i++)
          SOLVE(xa[i], ya[i], za[i], wa[i], xb[i + di], yb[i + di], zb[i + di], wb[i + di], rj[i], 0.f);
        for (int i = 0; i < lo; i++)
          SOLVE(xa[i], ya[i], za[i], wa[i], xb[i + di + nx], yb[i + di + nx], zb[i + di + nx], wb[i + di + nx], rj[i], -period);
        for (int i = hi; i < nx; i++)
          SOLVE(xa[i], ya[i], za[i], wa[i], xb[i + di - nx], yb[i + di - nx], zb[i + di - nx], wb[i + di - nx], rj[i], period);
      }
    } END_PARALLEL
}

static void rest(V3 b, const float *e, float *out, int nx, int ny, int di, int dj, float period)
{
  PARALLEL(ny, j) {
    for (int i = 0; i < nx; i++) {
      long k = (long)j + dj; int m = i + di; float off = 0;
      if (m >= nx) { m -= nx; off = period; } else if (m < 0) { m += nx; off = -period; }
      long a = (long)j * nx + i, c = k * nx + m;
      if (k >= ny) { out[a] = 0; continue; }
      float dx = b.x[c] + off - b.x[a], dy = b.y[c] - b.y[a], dz = b.z[c] - b.z[a];
      out[a] = sqrtf(dx * dx + dy * dy + dz * dz) * (1.f + .5f * (e[a] + e[c]));
    }
  } END_PARALLEL
}

/* base, normal, pos: 3 planes of ny*nx floats each. pos is both the start and the result.
 * w: 0 = sewn down (pos stays where it is), 1 = free.   excess: how much longer the cloth is than the ground.
 * loft: height the batting wants to push the cloth to, push: how hard. floor: cloth may not sink below this height. */
void inflate(const float *base, const float *normal, float *pos, const float *w, const float *excess, const float *loft,
             int nx, int ny, float period, int steps, int iters, float push, float damp, float shear, float bend, float squash, float floor_h)
{
  long n = (long)nx * ny;
  V3 b = { (float *)base, (float *)base + n, (float *)base + 2 * n };
  V3 nn = { (float *)normal, (float *)normal + n, (float *)normal + 2 * n };
  V3 p = { pos, pos + n, pos + 2 * n };
  float *mem = malloc(sizeof(float) * n * 9);
  V3 q = { mem, mem + n, mem + 2 * n };
  float *rx = mem + 3 * n, *ry = mem + 4 * n, *rd = mem + 5 * n, *re = mem + 6 * n, *bx = mem + 7 * n, *by = mem + 8 * n;
  memcpy(mem, pos, sizeof(float) * n * 3);
  rest(b, excess, rx, nx, ny, 1, 0, period);
  rest(b, excess, ry, nx, ny, 0, 1, period);
  rest(b, excess, rd, nx, ny, 1, 1, period);
  rest(b, excess, re, nx, ny, -1, 1, period);
  rest(b, excess, bx, nx, ny, 2, 0, period);
  rest(b, excess, by, nx, ny, 0, 2, period);
  for (int s = 0; s < steps; s++) {
    PARALLEL(ny, j) {
      for (long a = (long)j * nx; a < (long)(j + 1) * nx; a++) {
        if (w[a] <= 0) continue;
        float vx = (p.x[a] - q.x[a]) * damp, vy = (p.y[a] - q.y[a]) * damp, vz = (p.z[a] - q.z[a]) * damp;
        q.x[a] = p.x[a]; q.y[a] = p.y[a]; q.z[a] = p.z[a];
        float h = (p.x[a] - b.x[a]) * nn.x[a] + (p.y[a] - b.y[a]) * nn.y[a] + (p.z[a] - b.z[a]) * nn.z[a];
        float f = push * (loft[a] - h);
        if (h < floor_h) f += (floor_h - h) * .5f;
        p.x[a] += vx + nn.x[a] * f; p.y[a] += vy + nn.y[a] * f; p.z[a] += vz + nn.z[a] * f;
      }
    } END_PARALLEL
    for (int it = 0; it < iters; it++) {
      along_row(p, w, rx, nx, ny, 1, period, 1.f, squash);
      across_rows(p, w, ry, nx, ny, 1, 0, period, 1.f, squash);
      across_rows(p, w, rd, nx, ny, 1, 1, period, shear, shear * squash);
      across_rows(p, w, re, nx, ny, 1, -1, period, shear, shear * squash);
      if (bend > 0) {
        along_row(p, w, bx, nx, ny, 2, period, 0.f, bend);
        across_rows(p, w, by, nx, ny, 2, 0, period, 0.f, bend);
      }
    }
  }
  free(mem);
}
