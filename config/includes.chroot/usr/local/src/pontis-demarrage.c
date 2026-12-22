/* Animation de démarrage de Pontis OS : un point explose, les grains forment une sphère, puis le P.
 * Notre propre moteur : l'image est calculée en direct et envoyée à l'écran par le noyau (KMS),
 * sans lecteur vidéo ni bibliothèque graphique. Création originale, GPL-3.0.
 *
 *   pontis-demarrage GRAINS [vitesse]                     joue sur l'écran (1 = longue, 1.2 = courte)
 *   pontis-demarrage GRAINS --image T L H SORTIE.ppm      calcule l'instant T, pour vérifier
 *
 * GRAINS vient de artwork/demarrage/generer.py. */
/* Pontis Boot (pontis-boot.c) reprend le dessin sans Linux : il fournit ses propres outils. */
#ifndef PONTIS_UEFI
#include <drm/drm.h>
#include <drm/drm_mode.h>
#include <errno.h>
#include <fcntl.h>
#include <math.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#endif

#define N 40000
#define Z 2.25f                 /* unités de la scène -> pixels en 1920x1200 */
#define DUREE 12.0f
#define DEPART .35f
#define LOGO_A 8.2f
#define FILS_MAX 8

typedef struct { float but[2], a, d, g[3], teinte, eclat, retard, nuage[3], vitesse, fil[3], lg; } Grain;
typedef struct { float x, y, lum; } Point;

static const float TURQ[3] = {46/255.f, 196/255.f, 182/255.f};
static Grain *grain;
static float angles[20001];

static float borne(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
static float doux(float x) { x = borne(x); return x*x*x*(x*(6*x-15)+10); }

/* --- la scène ------------------------------------------------------------------------- */
static void courant(float px, float py, float t, float f, float *a, float *b) {
    float x = px*f, y = py*f;
    *a = sinf(1.7f*y+1.3f*t) + .6f*sinf(2.9f*y-x+2.1f*t);
    *b = cosf(1.5f*x-1.1f*t) + .6f*cosf(2.6f*x+y+1.7f*t);
}

static float angle(float t) {
    float i = borne(t/20) * 20000;
    int k = (int)i;
    if (k >= 20000) return angles[20000];
    return angles[k] + (angles[k+1]-angles[k]) * (i-k);
}

static void preparer_angles(void) {
    double somme = 0;
    for (int i = 0; i <= 20000; i++) {
        double t = i*.001, d = t - DEPART > 0 ? t - DEPART : 0;
        somme += (.95 + 1.5*exp(-.9*d)) * .001;
        angles[i] = (float)somme;
    }
}

/* position (coordonnées de scène, centrées) et lumière de chaque grain à l'instant t */
static void grains(float t, Point *sortie) {
    float *g = malloc(sizeof(float)*N);
    float x = t - DEPART > 0 ? t - DEPART : 0, somme = 0;
    for (int n = 0; n < N; n++) {
        g[n] = .010f + .05f*x + .94f*(1 - expf(-powf(x*grain[n].vitesse/1.35f, 1.8f))) + .05f*x;
        somme += g[n];
    }
    float moyen = somme/N, rond = fminf(1, moyen/.25f);
    float w = .16f*x*x/(1+.35f*x), cw = cosf(w), sw = sinf(w);
    float lum0 = fminf(4.8f, .003f + 5.2f*powf(moyen, 1.55f)) * borne(x/.15f);
    float a = angle(t), inc = -.3f + .28f*sinf(.42f*t+2.6f);
    float ca = cosf(a), sa = sinf(a), ci = cosf(inc), si = sinf(inc);
    float respire = 1.04f + .045f*sinf(1.3f*(t-DEPART));

    for (int n = 0; n < N; n++) {
        const Grain *q = &grain[n];
        /* l'explosion */
        float px = q->nuage[0]*g[n]*(.78f+.22f*rond), py = q->nuage[1]*g[n]*(1.1f-.1f*rond), pz = q->nuage[2]*g[n];
        float rx = px*cw - py*sw, ry = px*sw + py*cw, f0, f1;
        pz += 170*g[n];
        courant(q->nuage[0], q->nuage[1], .8f*t, .012f, &f0, &f1);
        float pousse = 15*fmaxf(0, g[n]-.25f);
        rx += f0*pousse; ry += f1*pousse;
        float lum = lum0 * borne((440-pz)/90);
        pz = fminf(pz, 430);

        /* la sphère */
        float coeur = .12f + .88f*powf(q->a, .75f), sx, sy, sz;
        if (q->d < .5f) {
            float n_ = sqrtf(q->g[0]*q->g[0] + q->g[1]*q->g[1] + q->g[2]*q->g[2]);
            float r = (160 + 9*q->g[0]) * respire / n_;
            sx = q->g[0]*r; sy = q->g[1]*r; sz = q->g[2]*r;
        } else {
            float r = 158*q->lg*coeur*respire, ep = .03f + .09f*coeur;
            sx = (q->fil[0] + q->g[0]*ep)*r; sy = (q->fil[1] + q->g[1]*ep)*r; sz = (q->fil[2] + q->g[2]*ep)*r;
            courant(sx + .6f*sz, sy, 1.2f*t, .022f, &f0, &f1);
            float m = 15*r/158;
            sx += f0*m; sy += f1*m; sz += .5f*f0*m;
        }

        /* de l'une à l'autre, dans le repère qui tourne */
        float e = doux((x - 1.7f - 1.3f*q->retard)/3.3f);
        float y1 = ry*ci + pz*si, z1 = -ry*si + pz*ci;
        float x2 = rx*ca - z1*sa, z2 = rx*sa + z1*ca;
        float mx = x2 + (sx-x2)*e, my = y1 + (sy-y1)*e, mz = z2 + (sz-z2)*e;
        float x3 = mx*ca + mz*sa, z3 = -mx*sa + mz*ca;
        float y4 = my*ci - z3*si, z4 = fminf(my*si + z3*ci, 430);

        /* caméra */
        float k = 620/(620-z4), fond = fminf(1.15f, fmaxf(.2f, .35f + .65f*(z4/190+1)/2*1.3f));
        float ex = x3*k, ey = y4*k;
        float l = fond*(lum*(1-e) + (q->d < .5f ? .9f : 1.15f)*e) * (x > 0);

        /* puis chaque grain rejoint sa place dans le P */
        float kp = doux((t - LOGO_A - 1.4f*(q->d < .5f ? .12f+.35f*q->a : .3f*(1-coeur)))/1.7f);
        float vx = ex + (q->but[0]-960-ex)*kp, vy = ey + (q->but[1]-600-ey)*kp;
        float vr = 1.9f*kp*(1-kp), cv = cosf(vr), sv = sinf(vr);
        sortie[n].x = (vx*cv - vy*sv)*Z;
        sortie[n].y = (vx*sv + vy*cv)*Z;
        sortie[n].lum = fmaxf(l, kp);
    }
    free(g);
}

/* --- le dessin ------------------------------------------------------------------------ */
typedef struct {
    int l, h, fils;
    float ech;                          /* écran / 1920x1200 */
    float *net;                         /* lumière des grains, l x h x 3 */
    float *proche, *large, *tmp;        /* halos, calculés en petit */
    int pl, ph, gl, gh;
    float *logo, *halo;
    Point p0[N], p1[N];
} Image;

/* flou gaussien séparable sur une image à 3 canaux */
static void flou(float *im, float *tmp, int l, int h, float sigma) {
    int r = (int)(3*sigma + .5f);
    if (r < 1) r = 1;
    float noyau[129], s = 0;
    if (r > 64) r = 64;
    for (int i = -r; i <= r; i++) s += noyau[i+r] = expf(-i*i/(2*sigma*sigma));
    for (int i = 0; i <= 2*r; i++) noyau[i] /= s;
    memset(tmp, 0, sizeof(float)*l*h*3);
    for (int y = 0; y < h; y++)
        for (int i = -r; i <= r; i++) {
            float w = noyau[i+r];
            int x0 = i < 0 ? -i : 0, x1 = i > 0 ? l-i : l;
            float *d = tmp + (y*l + x0)*3, *o = im + (y*l + x0 + i)*3;
            for (int x = 0; x < (x1-x0)*3; x++) d[x] += w*o[x];
        }
    memset(im, 0, sizeof(float)*l*h*3);
    for (int y = 0; y < h; y++)
        for (int i = -r; i <= r; i++) {
            if (y+i < 0 || y+i >= h) continue;
            float w = noyau[i+r], *d = im + y*l*3, *o = tmp + (y+i)*l*3;
            for (int x = 0; x < l*3; x++) d[x] += w*o[x];
        }
}

static void reduire(const float *src, int l, int h, float *dst, int dl, int dh) {      /* 4 fois plus petit */
    float k = 1/16.f;
    memset(dst, 0, sizeof(float)*(size_t)dl*dh*3);
    for (int y = 0; y < h; y++) {
        float *d = dst + (size_t)(y/4)*dl*3;
        const float *o = src + (size_t)y*l*3;
        int x = 0;
        for (; x+4 <= l; x += 4, o += 12, d += 3)
            for (int c = 0; c < 3; c++) d[c] += (o[c] + o[c+3] + o[c+6] + o[c+9])*k;
        for (; x < l; x++, o += 3) for (int c = 0; c < 3; c++) d[c] += o[c]*k;
    }
    (void)dh;
}

/* ligne y d'une image à n canaux agrandie f fois (bilinéaire), largeur l ; petit : une ligne de travail */
static void agrandir_ligne(const float *src, int sl, int sh, int f, int n, int y, float *petit, float *ligne, int l) {
    float v = (y+.5f)/f - .5f;
    int y0 = v < 0 ? 0 : (int)v;
    if (y0 >= sh) y0 = sh-1;
    int y1 = y0+1 < sh ? y0+1 : sh-1;
    float ty = borne(v-y0);
    const float *haut = src + (size_t)y0*sl*n, *bas = src + (size_t)y1*sl*n;
    for (int i = 0; i < sl*n; i++) petit[i] = haut[i] + (bas[i]-haut[i])*ty;
    for (int c = 0; c < n; c++) petit[sl*n+c] = petit[(sl-1)*n+c];
    int x = 0, bord = f/2 < l ? f/2 : l;
    for (; x < bord; x++) for (int c = 0; c < n; c++) ligne[x*n+c] = petit[c];
    for (int k = 0; x < l; k++) {
        const float *a = petit + (k < sl ? k : sl)*n, *b = petit + (k+1 < sl ? k+1 : sl)*n;
        for (int j = 0; j < f && x < l; j++, x++) {
            float t = (j+.5f)/f;
            for (int c = 0; c < n; c++) ligne[x*n+c] = a[c] + (b[c]-a[c])*t;
        }
    }
}

/* le P blanc, lissé : distance au tracé, en pixels */
static void dessiner_logo(Image *im) {
    float p[80][2] = {{23,86},{23,17},{54,17}};
    int n = 3;
    for (int i = 1; i <= 40; i++, n++) { float t = -M_PI/2 + M_PI*i/40; p[n][0] = 54+23*cosf(t); p[n][1] = 40+23*sinf(t); }
    p[n][0] = 48; p[n][1] = 63; n++;
    for (int i = 1; i <= 30; i++, n++) { float t = M_PI/2 + M_PI*i/30; p[n][0] = 48+11*cosf(t); p[n][1] = 52+11*sinf(t); }
    p[n][0] = 63; p[n][1] = 41; n++;
    float k = 205/69.f*Z*im->ech, r = 4*k;
    for (int i = 0; i < n; i++) { p[i][0] = im->l/2.f + (p[i][0]-49)*k; p[i][1] = im->h/2.f + (p[i][1]-51.5f)*k; }
    for (int s = 0; s+1 < n; s++) {
        float ax = p[s][0], ay = p[s][1], bx = p[s+1][0]-ax, by = p[s+1][1]-ay, l2 = bx*bx+by*by;
        int x0 = fminf(ax, ax+bx)-r-2, x1 = fmaxf(ax, ax+bx)+r+2, y0 = fminf(ay, ay+by)-r-2, y1 = fmaxf(ay, ay+by)+r+2;
        for (int y = y0 < 0 ? 0 : y0; y < y1 && y < im->h; y++)
            for (int x = x0 < 0 ? 0 : x0; x < x1 && x < im->l; x++) {
                float dx = x+.5f-ax, dy = y+.5f-ay, u = l2 > 0 ? borne((dx*bx+dy*by)/l2) : 0;
                float c = borne(r + .5f - hypotf(dx-u*bx, dy-u*by));
                if (c > im->logo[y*im->l+x]) im->logo[y*im->l+x] = c;
            }
    }
}

static Image *creer(int l, int h) {
    Image *im = calloc(1, sizeof *im);
    im->l = l; im->h = h; im->ech = fminf(l/1920.f, h/1200.f);
    im->pl = (l+3)/4; im->ph = (h+3)/4; im->gl = (l+15)/16; im->gh = (h+15)/16;
    long c = sysconf(_SC_NPROCESSORS_ONLN);
    im->fils = c < 1 ? 1 : c > FILS_MAX ? FILS_MAX : (int)c;
    im->net = calloc((size_t)l*h*3, sizeof(float));
    im->proche = calloc((size_t)im->pl*im->ph*3, sizeof(float));
    im->large = calloc((size_t)im->gl*im->gh*3, sizeof(float));
    im->tmp = calloc((size_t)im->pl*im->ph*3, sizeof(float));
    im->logo = calloc((size_t)l*h, sizeof(float));
    im->halo = calloc((size_t)im->gl*im->gh*3, sizeof(float));
    dessiner_logo(im);
    for (int y = 0; y < im->gh; y++)
        for (int x = 0; x < im->gl; x++) {
            float s = 0;
            for (int j = y*16; j < y*16+16 && j < h; j++)
                for (int i = x*16; i < x*16+16 && i < l; i++) s += im->logo[j*l+i];
            for (int k = 0; k < 3; k++) im->halo[(y*im->gl+x)*3+k] = s/256;
        }
    float *petit = calloc((size_t)im->gl*im->gh, sizeof(float)), *ligne = malloc(sizeof(float)*(im->gl+1));
    flou(im->halo, im->tmp, im->gl, im->gh, 31.5f*im->ech/16);
    for (int i = 0; i < im->gl*im->gh; i++) petit[i] = im->halo[i*3];
    free(im->halo);
    im->halo = malloc(sizeof(float)*(size_t)l*h);
    for (int y = 0; y < h; y++) agrandir_ligne(petit, im->gl, im->gh, 16, 1, y, ligne, im->halo + (size_t)y*l, l);
    free(petit); free(ligne);
    return im;
}

typedef struct {
    Image *im; uint32_t *sortie; int pas_ligne, y0, y1;
    float fini, eclat;
} Bande;

static float lut[4097];

static void *composer(void *a) {
    Bande *b = a;
    Image *im = b->im;
    float *lueur = malloc(sizeof(float)*((size_t)im->l*3 + (im->pl+1)*3)), *petit = lueur + (size_t)im->l*3;
    float reste = 1-b->fini;
    for (int y = b->y0; y < b->y1; y++) {
        agrandir_ligne(im->proche, im->pl, im->ph, 4, 3, y, petit, lueur, im->l);
        float *net = im->net + (size_t)y*im->l*3;
        const float *logo = im->logo + (size_t)y*im->l, *halo = im->halo + (size_t)y*im->l;
        uint32_t *ligne = b->sortie + (size_t)y*b->pas_ligne;
        for (int x = 0; x < im->l; x++) {
            float p = logo[x]*b->fini, q = halo[x]*b->eclat;
            uint32_t pixel = 0;
            for (int c = 0; c < 3; c++) {
                float v = (net[x*3+c]*1.25f + lueur[x*3+c]) * reste;
                float s = lut[v >= 8 ? 4096 : (int)(v*512)] + q*TURQ[c];
                s = borne(s*(1-p) + p);
                pixel = pixel << 8 | (uint32_t)(s*255 + .5f);
            }
            ligne[x] = pixel;
        }
        memset(net, 0, sizeof(float)*(size_t)im->l*3);       /* prête pour l'image suivante */
    }
    free(lueur);
    return NULL;
}

typedef struct { float t; Point *sortie; } Instant;
static void *placer(void *a) { Instant *i = a; grains(i->t, i->sortie); return NULL; }

typedef struct { Image *im; int y0, y1, pas; float blanc; } Pose;

static void *poser(void *arg) {
    Pose *po = arg;
    Image *im = po->im;
    int l = im->l, h = im->h, pas = po->pas;
    float blanc = po->blanc, dense = im->ech*im->ech*1.395f/pas;
    for (int n = 0; n < N; n++) {
        const Point *a = &im->p0[n], *b = &im->p1[n];
        if (a->lum <= 0 && b->lum <= 0) continue;
        float ya = h/2.f + a->y*im->ech, yb = h/2.f + b->y*im->ech;
        if (fmaxf(ya, yb) < po->y0 - 1 || fminf(ya, yb) > po->y1 + 1) continue;
        float coul[3];
        for (int c = 0; c < 3; c++) {
            float base = grain[n].teinte > .5f ? TURQ[c] : 1;
            coul[c] = (base*(1-blanc) + blanc) * grain[n].eclat * dense;
        }
        for (int s = 0; s < pas; s++) {
            float k = s/(pas-1.f), lum = a->lum + (b->lum-a->lum)*k;
            float x = l/2.f + (a->x + (b->x-a->x)*k)*im->ech - .5f;
            float y = ya + (yb-ya)*k - .5f;
            if (!(x >= 0 && y >= 0 && x < l-1 && y < h-1)) continue;
            int x0 = (int)x, y0 = (int)y;
            float u = x-x0, v = y-y0;
            for (int j = 0; j < 2; j++) {
                if (y0+j < po->y0 || y0+j >= po->y1) continue;
                float *d = im->net + ((size_t)(y0+j)*l+x0)*3, m = (j ? v : 1-v)*lum;
                for (int c = 0; c < 3; c++) { d[c] += (1-u)*m*coul[c]; d[c+3] += u*m*coul[c]; }
            }
        }
    }
    int haut = po->y1 - po->y0;
    reduire(im->net + (size_t)po->y0*l*3, l, haut, im->proche + (size_t)(po->y0/4)*im->pl*3, im->pl, (haut+3)/4);
    return NULL;
}

/* dessine l'instant t dans sortie (XRGB, pas_ligne en pixels) */
static void image(Image *im, float t, float vitesse, uint32_t *sortie, int pas_ligne) {
    int h = im->h;
    int pas = t > DEPART && t < DEPART+2.6f ? 10 : 5;     /* flou de mouvement */
    float avant = t - (pas-1.f)/pas/60*1.6f*vitesse;
    float blanc = fmaxf(doux((t-LOGO_A-1.7f)/.9f), .85f*.45f*expf(-1.2f*fmaxf(0, t-DEPART)));
    pthread_t autre;
    Instant passe = {avant > 0 ? avant : 0, im->p1};
    pthread_create(&autre, NULL, placer, &passe);
    grains(t, im->p0);
    pthread_join(autre, NULL);
    /* les grains sont posés par bandes horizontales, une par cœur (hauteurs multiples de 4) */
    pthread_t fil[FILS_MAX];
    Pose po[FILS_MAX];
    for (int i = 0; i < im->fils; i++) {
        po[i] = (Pose){im, (h*i/im->fils) & ~3, i+1 < im->fils ? (h*(i+1)/im->fils) & ~3 : h, pas, blanc};
        if (i) pthread_create(&fil[i], NULL, poser, &po[i]);
    }
    poser(&po[0]);
    for (int i = 1; i < im->fils; i++) pthread_join(fil[i], NULL);
    reduire(im->proche, im->pl, im->ph, im->large, im->gl, im->gh);
    flou(im->proche, im->tmp, im->pl, im->ph, 4.5f*im->ech/4);
    flou(im->large, im->tmp, im->gl, im->gh, 31.5f*im->ech/16);
    float *petit = im->tmp + (size_t)im->pl*3;               /* tmp est libre ici */
    for (int y = 0; y < im->ph; y++) {
        float *d = im->proche + (size_t)y*im->pl*3;
        agrandir_ligne(im->large, im->gl, im->gh, 4, 3, y, petit, im->tmp, im->pl);
        for (int x = 0; x < im->pl*3; x++) d[x] = d[x]*.9f + im->tmp[x]*1.43f*TURQ[x%3];
    }

    float fini = doux((t-LOGO_A-2.25f)/.6f);
    float eclat = .55f*sinf(M_PI*borne((t-LOGO_A-2.15f)/1.6f));
    Bande b[FILS_MAX];
    for (int i = 0; i < im->fils; i++) {
        b[i] = (Bande){im, sortie, pas_ligne, h*i/im->fils, h*(i+1)/im->fils, fini, eclat};
        if (i) pthread_create(&fil[i], NULL, composer, &b[i]);
    }
    composer(&b[0]);
    for (int i = 1; i < im->fils; i++) pthread_join(fil[i], NULL);
}

#ifndef PONTIS_UEFI
/* --- l'écran (KMS) -------------------------------------------------------------------- */
typedef struct { uint32_t fb, pas; uint32_t *px; } Tampon;

static int demander(int fd, unsigned long quoi, void *arg) {
    int r;
    do r = ioctl(fd, quoi, arg); while (r < 0 && (errno == EINTR || errno == EAGAIN));
    return r;
}

static int trouver_ecran(int fd, uint32_t *connecteur, uint32_t *crtc, struct drm_mode_modeinfo *mode) {
    struct drm_mode_card_res res = {0};
    if (demander(fd, DRM_IOCTL_MODE_GETRESOURCES, &res) || !res.count_connectors || !res.count_crtcs) return 0;
    uint32_t con[16], crtcs[16], enc[16], fbs[16];
    if (res.count_connectors > 16 || res.count_crtcs > 16 || res.count_encoders > 16 || res.count_fbs > 16) return 0;
    res.connector_id_ptr = (uintptr_t)con; res.crtc_id_ptr = (uintptr_t)crtcs;
    res.encoder_id_ptr = (uintptr_t)enc; res.fb_id_ptr = (uintptr_t)fbs;
    if (demander(fd, DRM_IOCTL_MODE_GETRESOURCES, &res)) return 0;
    for (unsigned i = 0; i < res.count_connectors; i++) {
        struct drm_mode_get_connector c = {.connector_id = con[i]};
        if (demander(fd, DRM_IOCTL_MODE_GETCONNECTOR, &c)) continue;
        if (c.connection != 1 || !c.count_modes || !c.count_encoders) continue;
        struct drm_mode_modeinfo *modes = calloc(c.count_modes, sizeof *modes);
        uint32_t *encs = calloc(c.count_encoders, 4);
        c.modes_ptr = (uintptr_t)modes; c.encoders_ptr = (uintptr_t)encs; c.count_props = 0;
        if (demander(fd, DRM_IOCTL_MODE_GETCONNECTOR, &c)) continue;
        *mode = modes[0];                                   /* le mode préféré */
        for (unsigned e = 0; e < c.count_encoders; e++) {
            struct drm_mode_get_encoder g = {.encoder_id = encs[e]};
            if (demander(fd, DRM_IOCTL_MODE_GETENCODER, &g)) continue;
            for (unsigned k = 0; k < res.count_crtcs; k++)
                if (g.possible_crtcs & (1u << k)) { *connecteur = con[i]; *crtc = crtcs[k]; return 1; }
        }
    }
    return 0;
}

static int creer_tampon(int fd, int l, int h, Tampon *t) {
    struct drm_mode_create_dumb c = {.width = l, .height = h, .bpp = 32};
    if (demander(fd, DRM_IOCTL_MODE_CREATE_DUMB, &c)) return 0;
    struct drm_mode_fb_cmd f = {.width = l, .height = h, .pitch = c.pitch, .bpp = 32, .depth = 24, .handle = c.handle};
    if (demander(fd, DRM_IOCTL_MODE_ADDFB, &f)) return 0;
    struct drm_mode_map_dumb m = {.handle = c.handle};
    if (demander(fd, DRM_IOCTL_MODE_MAP_DUMB, &m)) return 0;
    void *px = mmap(0, c.size, PROT_READ|PROT_WRITE, MAP_SHARED, fd, m.offset);
    if (px == MAP_FAILED) return 0;
    memset(px, 0, c.size);
    *t = (Tampon){f.fb_id, c.pitch/4, px};
    return 1;
}

static double maintenant(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec*1e-9;
}

static int jouer(float vitesse) {
    uint32_t connecteur, crtc;
    struct drm_mode_modeinfo mode;
    int fd = -1;
    for (int i = 0; i < 4 && fd < 0; i++) {
        char nom[32];
        snprintf(nom, sizeof nom, "/dev/dri/card%d", i);
        int f = open(nom, O_RDWR|O_CLOEXEC);
        if (f < 0) continue;
        if (trouver_ecran(f, &connecteur, &crtc, &mode)) fd = f; else close(f);
    }
    if (fd < 0) { fprintf(stderr, "pontis-demarrage : aucun écran\n"); return 1; }
    int essais = 0;
    while (demander(fd, DRM_IOCTL_SET_MASTER, 0) && ++essais < 40) usleep(50000);

    int l = mode.hdisplay, h = mode.vdisplay;
    Tampon t[2];
    if (!creer_tampon(fd, l, h, &t[0]) || !creer_tampon(fd, l, h, &t[1])) { perror("pontis-demarrage : écran"); return 1; }
    Image *im = creer(l, h);
    struct drm_mode_crtc c = {.crtc_id = crtc, .fb_id = t[0].fb, .set_connectors_ptr = (uintptr_t)&connecteur,
                              .count_connectors = 1, .mode = mode, .mode_valid = 1};
    if (demander(fd, DRM_IOCTL_MODE_SETCRTC, &c)) { perror("pontis-demarrage : affichage"); return 1; }

    double debut = maintenant(), fin = DUREE/vitesse;
    int i = 1, images = 0;
    for (;;) {
        double passe = maintenant() - debut;
        image(im, (float)fmin(passe, fin)*vitesse, vitesse, t[i].px, t[i].pas);
        struct drm_mode_crtc_page_flip p = {.crtc_id = crtc, .fb_id = t[i].fb, .flags = DRM_MODE_PAGE_FLIP_EVENT};
        if (!demander(fd, DRM_IOCTL_MODE_PAGE_FLIP, &p)) {
            char ev[64];
            if (read(fd, ev, sizeof ev) < 0) usleep(16000);        /* attend le rafraîchissement */
        } else {
            c.fb_id = t[i].fb;
            demander(fd, DRM_IOCTL_MODE_SETCRTC, &c);
            usleep(8000);
        }
        i ^= 1; images++;
        if (passe >= fin) break;
    }
    fprintf(stderr, "pontis-demarrage : %d images en %.1f s (%dx%d)\n", images, maintenant()-debut, l, h);
    /* on rend la main, mais le P reste affiché jusqu'à ce que l'écran de connexion le remplace */
    demander(fd, DRM_IOCTL_DROP_MASTER, 0);
    if (fork() == 0) {
        if (!freopen("/dev/null", "w", stderr)) _exit(0);
        sleep(40);
        _exit(0);
    }
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage : %s grains.bin [vitesse | --image t l h sortie.ppm]\n", argv[0]); return 2; }
    grain = malloc(sizeof(Grain)*N);
    FILE *f = fopen(argv[1], "rb");
    if (!f || fread(grain, sizeof(Grain), N, f) != N) { fprintf(stderr, "pontis-demarrage : %s illisible\n", argv[1]); return 1; }
    fclose(f);
    preparer_angles();
    for (int i = 0; i <= 4096; i++) lut[i] = 1 - expf(-1.5f*i/512);
    if (argc == 7 && !strcmp(argv[2], "--image")) {
        int l = atoi(argv[4]), h = atoi(argv[5]);
        if (l < 16 || h < 16 || l > 16384 || h > 16384) return 2;
        Image *im = creer(l, h);
        uint32_t *px = malloc((size_t)l*h*4);
        double d = maintenant();
        image(im, (float)atof(argv[3]), 1, px, l);
        fprintf(stderr, "calcul : %.0f ms\n", (maintenant()-d)*1000);
        FILE *s = fopen(argv[6], "wb");
        if (!s) return 1;
        fprintf(s, "P6\n%d %d\n255\n", l, h);
        for (size_t i = 0; i < (size_t)l*h; i++) { uint8_t c[3] = {px[i] >> 16, px[i] >> 8, px[i]}; fwrite(c, 1, 3, s); }
        fclose(s);
        return 0;
    }
    float v = argc > 2 ? (float)atof(argv[2]) : 1;
    return jouer(v >= .5f && v <= 4 ? v : 1);
}
#endif
