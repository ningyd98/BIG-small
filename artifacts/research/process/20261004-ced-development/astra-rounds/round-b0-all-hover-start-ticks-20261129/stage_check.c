/* Read-only stage checks for one registered MuJoCo dynamics instance. */
#include <math.h>
#include <mujoco/mujoco.h>
#include <string.h>

static const mjData *live;
static const double *reference;
static int ordinal, bad, object, table, region;
static double min_gap;

void start(const mjData *d, const double *samples, int obj, int floor, int zone) {
    live = d; reference = samples; object = obj; table = floor; region = zone;
    ordinal = 0; bad = 0; min_gap = INFINITY;
}
int count(void) { return ordinal; }
int error(void) { return bad; }
double minimum(void) { return min_gap; }

static void bounds(const mjModel *m, const mjData *d, int g, double center[3], double half[3]) {
    const double *R = d->geom_xmat + 9*g, *box = m->geom_aabb + 6*g;
    for (int i=0; i<3; ++i) {
        center[i] = d->geom_xpos[3*g+i];
        half[i] = 0;
        for (int j=0; j<3; ++j) {
            center[i] += R[3*i+j]*box[j];
            half[i] += fabs(R[3*i+j])*box[3+j];
        }
    }
}
void observe(const mjModel *m, mjData *d) {
    if (d != live || bad) return;
    if (ordinal >= 4800) { bad = 1; return; }
    const double *r = reference + ordinal*10;
    if (d->time != r[0] || memcmp(d->qpos+9,r+1,3*sizeof(double)) ||
        memcmp(d->qvel+9,r+4,6*sizeof(double))) { bad = 2; return; }
    if (!d->ncon) { bad = 3; return; }
    for (int i=0;i<d->ncon;++i) {
        int a=d->contact[i].geom[0], b=d->contact[i].geom[1];
        if (!((a==table && b==object)||(a==object && b==table))) {bad=4;return;}
    }
    double c[3], h[3];
    bounds(m,d,object,c,h);
    for (int g=0;g<m->ngeom;++g) {
        if (g==object || g==region || g==table) continue;
        double v[3], e[3], gap2=0;
        bounds(m,d,g,v,e);
        for (int i=0;i<3;++i) {
            double delta=fabs(c[i]-v[i])-h[i]-e[i];
            if (!isfinite(delta)) {bad=5;return;}
            if (delta>0) gap2+=delta*delta;
        }
        if (gap2<=0) {bad=6;return;}
        min_gap=fmin(min_gap,sqrt(gap2));
    }
    ++ordinal;
}
