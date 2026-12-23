/* Déverrouillage Pontis : la page de connexion éclate doucement en grains. GPL-3.0.
 * grains() calcule une image (ARGB prémultiplié) : transparente là où il n'y a plus de grain,
 * c'est là que l'on voit le bureau. Appelé par usr/local/bin/pontis-deverrouillage. */
#include <math.h>
#include <stdint.h>

static float hasard(uint32_t n, uint32_t sel) {          /* 0..1, toujours pareil pour un grain */
    n = (n * 2654435761u) ^ (sel * 40503u + 0x9e3779b9u);
    n ^= n >> 15; n *= 2246822519u; n ^= n >> 13; n *= 3266489917u; n ^= n >> 16;
    return (n >> 8) / 16777216.0f;
}
static float doux(float x) { x = x < 0 ? 0 : x > 1 ? 1 : x; return x * x * (3 - 2 * x); }
static float nappe(float x, float y) {                    /* bruit lent : les grains partent en nappes */
    int i = (int)x, j = (int)y; float u = doux(x - i), v = doux(y - j);
    float a = hasard(j * 97 + i, 7), b = hasard(j * 97 + i + 1, 7);
    float c = hasard((j + 1) * 97 + i, 7), d = hasard((j + 1) * 97 + i + 1, 7);
    return (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v;
}
static void pose(uint32_t *o, uint32_t p, float lumiere, float alpha) {
    int r = (p >> 16) & 255, g = (p >> 8) & 255, b = p & 255;
    r += (int)((255 - r) * lumiere); g += (int)((255 - g) * lumiere); b += (int)((255 - b) * lumiere);
    int a = (int)(alpha * 255 + .5f), na = 255 - a, d = *o;
    *o = (uint32_t)(a + ((d >> 24) & 255) * na / 255) << 24
       | (uint32_t)((r * a + ((d >> 16) & 255) * na) / 255) << 16
       | (uint32_t)((g * a + ((d >> 8) & 255) * na) / 255) << 8
       | (uint32_t)((b * a + (d & 255) * na) / 255);
}

/* page, sortie : w*h pixels ; q : avancement de 0 (la page entière) à 1 (plus rien) */
void grains(const uint32_t *page, uint32_t *sortie, int w, int h, float q) {
    float s = h / 800.0f;
    int C = (int)(4 * s + .5f); if (C < 2) C = 2;
    float cx = w / 2.0f, cy = h * .525f, loin = hypotf(cx, cy);
    uint32_t voile = (uint32_t)(255 * .22f * (1 - doux(q / .9f))) << 24;   /* le bureau s'éclaire */
    for (long i = 0; i < (long)w * h; i++) sortie[i] = voile;
    for (int passe = 0; passe < 2; passe++)                 /* les grains partis passent devant */
        for (int gy = 0; gy < h; gy += C)
            for (int gx = 0; gx < w; gx += C) {
                uint32_t n = (uint32_t)(gy / C) * 8192u + gx / C;
                float dx = gx + C / 2.0f - cx, dy = gy + C / 2.0f - cy, r = hypotf(dx, dy) + 1e-6f;
                float bruit = nappe(gx * 21.0f / w, gy * 13.0f / h);
                float depart = .34f * r / loin + .10f * (bruit - .5f) + .07f * hasard(n, 1) + .04f;
                float v = (q - depart) / (.46f + .08f * hasard(n, 2));
                v = v < 0 ? 0 : v > 1 ? 1 : v;
                if ((v > 0) != passe) continue;
                if (v == 0) {                       /* pas encore parti : ses pixels, tels quels */
                    for (int y = gy; y < gy + C && y < h; y++)
                        for (int x = gx; x < gx + C && x < w; x++) sortie[(long)y * w + x] = page[(long)y * w + x];
                    continue;
                }
                float e = doux(v), ux = dx / r, uy = dy / r;
                float force = (70 + 150 * hasard(n, 3)) * (.6f + .6f * bruit) * s;
                float tourne = (.5f + .5f * hasard(n, 4)) * 60 * s;
                float fondu = (v - .25f) / .75f; fondu = fondu < 0 ? 0 : fondu;
                float alpha = 1 - powf(fondu, 1.2f);
                if (alpha <= .01f) continue;
                float cote = C * (1 - .6f * e);
                int X = (int)lrintf(gx + ux * force * e - uy * tourne * e * e + (C - cote) / 2);
                int Y = (int)lrintf(gy + uy * force * e + ux * tourne * e * e - 25 * s * e * e + (C - cote) / 2);
                int k = (int)ceilf(cote - .01f);
                float lumiere = .22f * sinf(3.14159f * v);
                for (int oy = 0; oy < k; oy++)
                    for (int ox = 0; ox < k; ox++) {
                        int x = X + ox, y = Y + oy, px = gx + ox, py = gy + oy;
                        if (x < 0 || y < 0 || x >= w || y >= h) continue;
                        if (px >= w) px = w - 1;
                        if (py >= h) py = h - 1;
                        pose(&sortie[(long)y * w + x], page[(long)py * w + px], lumiere, alpha);
                    }
            }
}
