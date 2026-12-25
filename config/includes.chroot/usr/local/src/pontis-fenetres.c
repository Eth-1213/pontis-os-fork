/* Animation des fenêtres : l'icône quitte le dock et devient la fenêtre, puis la fenêtre y retourne.
 *
 * Bibliothèque chargée dans labwc par LD_PRELOAD (voir /usr/local/bin/pontis-bureau) :
 * elle écoute quelques fonctions de wlroots pour savoir quand une fenêtre se montre ou se cache, en fait
 * une photo hors écran, et dessine cette photo ligne par ligne, inclinée et arrondie.
 * Au moindre doute (pas de dock, mémoire, session verrouillée), elle ne fait rien : la fenêtre s'affiche normalement.
 *
 * Mouvement : artwork/pulsar/Pulsar-v7.html. Positions : $XDG_RUNTIME_DIR/pontis-dock/liste, écrit par pontis-shell.
 */
#define _GNU_SOURCE
#define WLR_USE_UNSTABLE
#include <cairo.h>
#include <dlfcn.h>
#include <drm_fourcc.h>
#include <math.h>
#include <pixman.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <time.h>
#include <unistd.h>
#include <wayland-server-core.h>
#include <wlr/render/allocator.h>
#include <wlr/render/drm_format_set.h>
#include <wlr/render/pass.h>
#include <wlr/render/pixman.h>
#include <wlr/render/swapchain.h>
#include <wlr/render/wlr_renderer.h>
#include <wlr/render/wlr_texture.h>
#include <wlr/types/wlr_buffer.h>
#include <wlr/types/wlr_layer_shell_v1.h>
#include <wlr/types/wlr_output.h>
#include <wlr/types/wlr_scene.h>
#include <wlr/types/wlr_session_lock_v1.h>
#include <wlr/types/wlr_xdg_shell.h>
#include <wlr/util/transform.h>

#define VRAI(f) ({ static __typeof__(f) *v; if (!v) v = (__typeof__(f) *)dlsym(RTLD_NEXT, #f); v; })
#define OUVRE_MS 500.
#define FERME_MS 560.
#define FONDU_MS 220.              /* la fenêtre Applications s'efface quand une app sort d'une de ses icônes */
#define TUILE (171. / 192.)             /* part de l'image occupée par la tuile d'une icône */
#define DEG (M_PI / 180.)

struct vue {
	struct wl_list lien;
	struct wlr_scene_tree *arbre;       /* toute la fenêtre, barre de titre comprise */
	struct wlr_surface *surface;
	struct wlr_xdg_surface *xdg;        /* NULL pour la fenêtre Applications */
	bool montree, attente, sans_retour;
	char bureau[1024];                  /* image de l'icône du bureau d'où la fenêtre est sortie, sinon vide */
	struct anim *anim;
	struct wl_event_source *differe;
	struct wl_listener map, unmap, destroy;
};

#define NIVEAUX 4
/* niveau n : l'image réduite de moitié n fois, pour que les petites tailles restent nettes (texte, icônes) */
struct image {
	struct wlr_buffer *tampon, *reduits[NIVEAUX];
	struct wlr_texture *texture, *niveaux[NIVEAUX];
	int l, h;
};

struct anim {
	struct wl_list lien;
	struct vue *vue;                    /* NULL dès que la fenêtre part */
	bool ouvre, epingle, fondu, depuis_clic, bureau;
	double debut, echelle;
	struct wlr_output *sortie;
	struct wlr_box zone;                /* partie de l'écran redessinée */
	struct wlr_box ext, fen;            /* photo avec son ombre ; fenêtre seule */
	double ix, iy, it, rayon;           /* centre et taille de l'icône du dock */
	struct wlr_box fond;
	struct image photo;
	struct image icone;
	struct wlr_texture *vide;
	char vol[1040];                     /* témoin « l'icône du bureau est en vol » : pontis-icones ne la dessine pas */
	struct wlr_buffer *tampons[3];
	int suivant;
	struct wlr_scene_buffer *noeud;
	struct wlr_buffer *dessin;          /* le tampon en cours de dessin */
};

struct ecran { struct wl_list lien; struct wlr_scene_output *so; struct wl_listener frame, destroy; };

static struct wlr_scene *scene;
static struct wlr_renderer *rendu;
static struct wlr_allocator *alloc;
static struct wl_list vues, anims, ecrans;
static bool verrou, verrou_suivi;
static struct wl_listener verrouille, deverrouille, verrou_detruit, fin_verrous;

__attribute__((constructor)) static void debut(void) {
	unsetenv("LD_PRELOAD");             /* les applications lancées ensuite ne la chargent pas */
	wl_list_init(&vues); wl_list_init(&anims); wl_list_init(&ecrans);
}

static double maintenant(void) {
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec * 1000. + t.tv_nsec / 1e6;
}
static void activer(struct vue *v, bool oui) { VRAI(wlr_scene_node_set_enabled)(&v->arbre->node, oui); }
static double borne(double u) { return u < 0 ? 0 : u > 1 ? 1 : u; }
static double doux(double u) { u = borne(u); return u * u * (3 - 2 * u); }
static double elan(double x) { return 1 - (1 + x) * exp(-x); }

/* ---------- images ---------- */
static struct wlr_buffer *tampon(struct wlr_output *o, int l, int h) {
	if (!alloc || !o->swapchain || l < 1 || h < 1 || l > 8192 || h > 8192) return NULL;
	struct wlr_drm_format f = o->swapchain->format;     /* celui de l'écran, avec la transparence */
	f.format = DRM_FORMAT_ARGB8888;
	return wlr_allocator_create_buffer(alloc, l, h, &f);
}

static void oublier_niveaux(struct image *i) {
	for (int n = 1; n < NIVEAUX; n++)
		if (i->niveaux[n]) { wlr_texture_destroy(i->niveaux[n]); i->niveaux[n] = NULL; }
}
/* Chaque niveau est le précédent réduit de moitié ; s'il manque, on s'arrête au dernier réussi. */
static void reduire(struct image *i, struct wlr_output *o) {
	oublier_niveaux(i);
	struct wlr_texture *t = i->niveaux[0] = i->texture;
	for (int n = 1; n < NIVEAUX && t && t->width > 16 && t->height > 16; n++) {
		const int l = (t->width + 1) / 2, h = (t->height + 1) / 2;
		if (!i->reduits[n] && !(i->reduits[n] = tampon(o, l, h))) return;
		struct wlr_render_pass *p = wlr_renderer_begin_buffer_pass(rendu, i->reduits[n], NULL);
		if (!p) return;
		wlr_render_pass_add_texture(p, &(struct wlr_render_texture_options){.texture = t,
			.dst_box = {0, 0, l, h}, .blend_mode = WLR_RENDER_BLEND_MODE_NONE});
		if (!wlr_render_pass_submit(p)) return;
		t = i->niveaux[n] = wlr_texture_from_buffer(rendu, i->reduits[n]);
	}
}
static void liberer(struct image *i) {
	oublier_niveaux(i);
	if (i->texture) wlr_texture_destroy(i->texture);
	if (i->tampon) wlr_buffer_drop(i->tampon);
	for (int n = 1; n < NIVEAUX; n++) if (i->reduits[n]) wlr_buffer_drop(i->reduits[n]);
}

static struct wlr_texture *lire_png(const char *chemin, const struct wlr_box *partie) {
	cairo_surface_t *s = cairo_image_surface_create_from_png(chemin);
	struct wlr_texture *t = NULL;
	int l = cairo_image_surface_get_width(s), h = cairo_image_surface_get_height(s);
	if (cairo_surface_status(s) == CAIRO_STATUS_SUCCESS && l > 0 && h > 0) {
		if (partie) { l = partie->width; h = partie->height; }
		cairo_surface_t *c = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, l, h);
		cairo_t *cr = cairo_create(c);
		cairo_set_source_surface(cr, s, partie ? -partie->x : 0, partie ? -partie->y : 0);
		cairo_paint(cr);
		cairo_destroy(cr);
		cairo_surface_flush(c);
		if (cairo_surface_status(c) == CAIRO_STATUS_SUCCESS)
			t = wlr_texture_from_pixels(rendu, DRM_FORMAT_ARGB8888, cairo_image_surface_get_stride(c), l, h,
			                            cairo_image_surface_get_data(c));
		cairo_surface_destroy(c);
	}
	cairo_surface_destroy(s);
	return t;
}

/* ---------- photo de la fenêtre ---------- */
typedef void (*visite)(struct wlr_scene_node *n, int x, int y, void *d);
static void parcourir(struct wlr_scene_node *n, int x, int y, visite f, void *d) {
	if (n->type != WLR_SCENE_NODE_TREE) { f(n, x, y, d); return; }
	struct wlr_scene_tree *arbre = wl_container_of(n, arbre, node);
	struct wlr_scene_node *e;
	wl_list_for_each(e, &arbre->children, link)
		if (e->enabled) parcourir(e, x + e->x, y + e->y, f, d);
}

static bool taille(struct wlr_scene_node *n, int *l, int *h) {
	if (n->type == WLR_SCENE_NODE_RECT) {
		struct wlr_scene_rect *r = wl_container_of(n, r, node);
		*l = r->width; *h = r->height;
		return r->color[3] > 0 && *l > 0 && *h > 0;
	}
	struct wlr_scene_buffer *b = wlr_scene_buffer_from_node(n);
	struct wlr_scene_surface *s = wlr_scene_surface_try_from_buffer(b);
	*l = b->dst_width ? b->dst_width : s ? s->surface->current.width : b->buffer ? b->buffer->width : 0;
	*h = b->dst_height ? b->dst_height : s ? s->surface->current.height : b->buffer ? b->buffer->height : 0;
	return *l > 0 && *h > 0;
}

struct mesure { struct vue *v; struct wlr_box ext, fen; };
static void unir(struct wlr_box *a, int x, int y, int l, int h) {
	if (a->width <= 0) { *a = (struct wlr_box){x, y, l, h}; return; }
	int d = fmax(a->x + a->width, x + l), b = fmax(a->y + a->height, y + h);
	a->x = fmin(a->x, x); a->y = fmin(a->y, y); a->width = d - a->x; a->height = b - a->y;
}
static void mesurer(struct wlr_scene_node *n, int x, int y, void *d) {
	struct mesure *m = d;
	int l, h;
	if (!taille(n, &l, &h)) return;
	unir(&m->ext, x, y, l, h);
	bool client = n->type == WLR_SCENE_NODE_BUFFER && wlr_scene_surface_try_from_buffer(wlr_scene_buffer_from_node(n));
	if (!client) unir(&m->fen, x, y, l, h);         /* barre de titre dessinée par labwc */
}

struct tirage { struct wlr_render_pass *p; double e; struct wlr_box ext; struct wlr_texture *aliberer[64]; int n; };
static struct wlr_box a_l_echelle(struct tirage *t, int x, int y, int l, int h) {
	int x0 = lround((x - t->ext.x) * t->e), y0 = lround((y - t->ext.y) * t->e);
	return (struct wlr_box){x0, y0, lround((x + l - t->ext.x) * t->e) - x0, lround((y + h - t->ext.y) * t->e) - y0};
}
static void tirer(struct wlr_scene_node *n, int x, int y, void *d) {
	struct tirage *t = d;
	int l, h;
	if (!taille(n, &l, &h)) return;
	struct wlr_box ou = a_l_echelle(t, x, y, l, h);
	if (n->type == WLR_SCENE_NODE_RECT) {
		struct wlr_scene_rect *r = wl_container_of(n, r, node);
		wlr_render_pass_add_rect(t->p, &(struct wlr_render_rect_options){.box = ou,
			.color = {r->color[0], r->color[1], r->color[2], r->color[3]}});
		return;
	}
	struct wlr_scene_buffer *b = wlr_scene_buffer_from_node(n);
	struct wlr_scene_surface *s = wlr_scene_surface_try_from_buffer(b);
	struct wlr_texture *tex = s ? wlr_surface_get_texture(s->surface) : NULL;
	if (!tex && b->buffer && t->n < 64) {
		struct wlr_client_buffer *c = wlr_client_buffer_get(b->buffer);
		tex = c ? c->texture : (t->aliberer[t->n++] = wlr_texture_from_buffer(rendu, b->buffer));
		if (!tex && !c) t->n--;
	}
	if (tex) wlr_render_pass_add_texture(t->p, &(struct wlr_render_texture_options){.texture = tex,
		.src_box = b->src_box, .dst_box = ou, .alpha = &b->opacity,
		.transform = wlr_output_transform_invert(b->transform)});
}

static double duree(const struct anim *a);
static bool photographier(struct anim *a) {
	struct image *i = &a->photo;
	if (!i->tampon) {
		i->l = ceil(a->ext.width * a->echelle); i->h = ceil(a->ext.height * a->echelle);
		if (!(i->tampon = tampon(a->sortie, i->l, i->h))) return false;
	}
	oublier_niveaux(i);
	if (i->texture) { wlr_texture_destroy(i->texture); i->texture = NULL; }     /* relue après chaque nouveau dessin */
	struct tirage t = {.e = a->echelle, .ext = a->ext};
	if (!(t.p = wlr_renderer_begin_buffer_pass(rendu, i->tampon, NULL))) return false;
	wlr_render_pass_add_rect(t.p, &(struct wlr_render_rect_options){.box = {0, 0, i->l, i->h}, .blend_mode = WLR_RENDER_BLEND_MODE_NONE});
	int x, y;
	wlr_scene_node_coords(&a->vue->arbre->node, &x, &y);
	parcourir(&a->vue->arbre->node, x, y, tirer, &t);
	bool ok = wlr_render_pass_submit(t.p);
	while (t.n) wlr_texture_destroy(t.aliberer[--t.n]);
	if (ok) i->texture = wlr_texture_from_buffer(rendu, i->tampon);
	if (!ok || !i->texture) return false;
	/* les petits niveaux ne servent que tant que la fenêtre est petite */
	if (!a->ouvre || maintenant() - a->debut < .45 * duree(a)) reduire(i, a->sortie);
	return true;
}

/* ---------- dessin incliné, ligne par ligne ---------- */
struct pose { double x, y, s, sy, biais, bascule; };         /* centre à l'écran, échelles, angles */
struct decoupe { double cote, rayon; bool coins; const double *trou; double marge; };  /* bord retiré, arrondi, partie cachée */

/* Sans carte graphique, wlroots arrondit au pixel entier la partie lue de chaque ligne : les bords tremblent.
 * On écrit alors les pixels nous-mêmes. La fenêtre ne penchant qu'en avant ou en arrière, une ligne de l'écran
 * correspond à une seule ligne de l'image : c'est exact, lissé, et bien plus rapide qu'une projection complète. */
bool wlr_buffer_begin_data_ptr_access(struct wlr_buffer *, uint32_t, void **, uint32_t *, size_t *);
void wlr_buffer_end_data_ptr_access(struct wlr_buffer *);

/* deux couleurs ARGB prémultipliées : (a*(256-f) + b*f) / 256, les quatre composantes à la fois */
static inline uint32_t entre(uint32_t a, uint32_t b, uint32_t f) {
	const uint32_t rb = ((a & 0xff00ff) * (256 - f) + (b & 0xff00ff) * f) >> 8;
	const uint32_t ag = ((a >> 8) & 0xff00ff) * (256 - f) + ((b >> 8) & 0xff00ff) * f;
	return (rb & 0xff00ff) | (ag & 0xff00ff00);
}
static inline uint32_t voile(uint32_t c, uint32_t f) { return entre(0, c, f); }       /* c * f / 256 */

__attribute__((optimize("O3")))
static void plaquer_pixman(struct anim *a, const struct image *source, int niveau, struct wlr_texture *t,
                           const double rect[4], const double img[4], struct pose q, struct decoupe d, double opacite) {
	const double P = 1280, e = a->echelle, co = cos(q.bascule), si = sin(q.bascule), ta = tan(q.biais);
	const double cx = (q.x - a->zone.x) * e, cy = (q.y - a->zone.y) * e, sx = q.s * e, sy = q.sy * e;
	const double gauche = rect[0] + d.cote, droite = rect[0] + rect[2] - d.cote, haut = rect[1], bas = rect[1] + rect[3];
	const double r = d.coins ? fmax(0, fmin(d.rayon, fmin((droite - gauche) / 2, rect[3] / 2))) : 0;
	const uint32_t force = lround(borne(opacite) * 256);
	if (droite - gauche < .5 || sx <= 0 || sy <= 0 || !force) return;

	struct wlr_buffer *lu = niveau ? source->reduits[niveau] : source->tampon;    /* NULL : image lue d'un fichier */
	void *donnees;
	uint32_t format;
	size_t pas;
	if (lu && !wlr_buffer_begin_data_ptr_access(lu, 1, &donnees, &format, &pas)) return;
	pixman_image_t *tex = wlr_pixman_texture_get_image(t), *dst = wlr_pixman_renderer_get_buffer_image(rendu, a->dessin);
	const uint32_t *in = tex ? pixman_image_get_data(tex) : NULL;
	uint32_t *out = dst ? pixman_image_get_data(dst) : NULL;
	if (in && out && PIXMAN_FORMAT_BPP(pixman_image_get_format(tex)) == 32
	    && PIXMAN_FORMAT_BPP(pixman_image_get_format(dst)) == 32) {
		const int tl = pixman_image_get_width(tex), th = pixman_image_get_height(tex);
		const int large = pixman_image_get_width(dst), hauteur = pixman_image_get_height(dst);
		const int tp = pixman_image_get_stride(tex) / 4, dp = pixman_image_get_stride(dst) / 4;
		const uint32_t plein = PIXMAN_FORMAT_A(pixman_image_get_format(tex)) ? 0 : 0xff000000;
		const double kx = tl / img[2], ky = th / img[3];
#define PROJ(v) (cy + sy * (v) * co / (1 - (v) * si / P))
#define INV(j) ({ double y_ = ((j) - cy) / sy; y_ / (co + y_ * si / P); })
		const double yh = PROJ(haut), yb = PROJ(bas);
		for (int j = fmax(0, floor(yh)); j < fmin(hauteur, ceil(yb)); j++) {
			/* quatre sous-lignes : bords gauche et droit, y compris dans les arrondis */
			double g[4], f[4];
			int n = 0;
			double gmin = 1e9, gmax = -1e9, dmin = 1e9, dmax = -1e9;
			for (int k = 0; k < 4; k++) {
				const double y = j + (k + .5) / 4;
				if (y < yh || y > yb) continue;
				const double v = INV(y), bord = fmin(v - haut, bas - v), dec = ta * v * co, z = 1 - v * si / P;
				double creux = 0;
				if (bord < r) { const double h = r - fmax(0, bord); creux = r - sqrt(fmax(0, r * r - h * h)); }
				g[n] = cx + sx * (gauche + creux + dec) / z;
				f[n] = cx + sx * (droite - creux + dec) / z;
				gmin = fmin(gmin, g[n]); gmax = fmax(gmax, g[n]); dmin = fmin(dmin, f[n]); dmax = fmax(dmax, f[n]);
				n++;
			}
			if (!n) continue;
			const int x0 = fmax(0, floor(gmin)), x1 = fmin(large, ceil(dmax));
			const int plein0 = ceil(gmax), plein1 = floor(dmin);       /* entre les deux : entièrement couvert */
			if (x1 <= x0) continue;
			const double v = INV(j + .5), z = 1 - v * si / P, dec = ta * v * co;
			const double ty = fmin(fmax((v - img[1]) * ky - .5, 0), th - 1);
			const int y0 = ty, fy = (ty - y0) * 256;
			const uint32_t *l0 = in + y0 * tp, *l1 = in + (y0 + 1 < th ? y0 + 1 : y0) * tp;
			const double du = z / sx * kx;
			int64_t u = llround((((x0 + .5 - cx) * z / sx - dec - img[0]) * kx - .5) * 65536);
			const int64_t pasu = llround(du * 65536), umax = (int64_t)(tl - 1) << 16;
			uint32_t *ligne = out + j * dp;
			/* ce que la fenêtre opaque va recouvrir n'est pas dessiné deux fois */
			int t0 = x1, t1 = x1;
			if (d.trou && v > d.trou[1] + d.marge && v < d.trou[1] + d.trou[3] - d.marge) {
				t0 = fmax(x0, ceil(cx + sx * (d.trou[0] + d.marge + dec) / z));
				t1 = fmin(x1, floor(cx + sx * (d.trou[0] + d.trou[2] - d.marge + dec) / z));
				if (t1 <= t0) t0 = t1 = x1;
			}
			for (int x = x0; x < x1; x++, u += pasu) {
				if (x == t0) { u += pasu * (t1 - t0); x = t1; if (x >= x1) break; }
				uint32_t a_ = force;
				if (n < 4 || x < plein0 || x >= plein1) {
					double couvert = 0;
					for (int k = 0; k < n; k++) couvert += fmax(0, fmin(x + 1, f[k]) - fmax(x, g[k]));
					a_ = force * fmin(1, couvert / 4);
					if (!a_) continue;
				}
				const int64_t w = u < 0 ? 0 : u > umax ? umax : u;
				const int i = w >> 16, i1 = i + 1 < tl ? i + 1 : i;
				const uint32_t fx = (w >> 8) & 0xff;
				uint32_t c = entre(entre(l0[i] | plein, l0[i1] | plein, fx), entre(l1[i] | plein, l1[i1] | plein, fx), fy);
				if (a_ < 256) c = voile(c, a_);
				const uint32_t o = c >> 24;
				ligne[x] = o == 255 ? c : c + voile(ligne[x], 256 - o - (o >> 7));
			}
		}
#undef PROJ
#undef INV
	}
	if (lu) wlr_buffer_end_data_ptr_access(lu);
}

/* rect : la partie dessinée, autour du centre de la fenêtre ; image : la surface couverte par la texture. */
static void plaquer(struct anim *a, struct wlr_render_pass *p, const struct image *source, const double rect[4],
                    const double img[4], struct pose q, struct decoupe d, double opacite) {
	if (!source->texture || opacite <= .003) return;
	const double P = 1280, e = a->echelle, co = cos(q.bascule), si = sin(q.bascule), ta = tan(q.biais);
	const double cx = (q.x - a->zone.x) * e, cy = (q.y - a->zone.y) * e, sx = q.s * e, sy = q.sy * e;
	const double haut = rect[1], bas = rect[1] + rect[3], gauche = rect[0] + d.cote, droite = rect[0] + rect[2] - d.cote;
	/* plus l'image est réduite à l'écran, plus on prend un niveau petit */
	int niveau = floor(log2(fmax(1, source->texture->width / img[2] / fmax(sx, 1e-3))) + .25);
	if (niveau >= NIVEAUX) niveau = NIVEAUX - 1;
	while (niveau > 0 && !source->niveaux[niveau]) niveau--;
	struct wlr_texture *t = niveau ? source->niveaux[niveau] : source->texture;
	if (wlr_renderer_is_pixman(rendu)) {
		plaquer_pixman(a, source, niveau, t, rect, img, q, d, opacite);
		return;
	}
#define PROJ(v) (cy + sy * (v) * co / (1 - (v) * si / P))
#define INV(j) ({ double y_ = ((j) - cy) / sy; y_ / (co + y_ * si / P); })
	const int large = a->zone.width * e;
	const int fin = fmin(lround(PROJ(bas)), a->zone.height * e);
	const double r = fmin(d.rayon, fmin((droite - gauche) / 2, rect[3] / 2));
	const float alpha = borne(opacite);
	const double kx = t->width / img[2], ky = t->height / img[3];
	const bool penche = fabs(ta * co) > 1e-4 || fabs(si) > 1e-4;
	for (int j = fmax(0, lround(PROJ(haut))); j < fin;) {
		double v = INV(j + .5), bord = fmin(v - haut, bas - v);
		/* une seule ligne là où le bord bouge (incliné ou arrondi), deux ailleurs */
		int n = penche || (d.coins && bord < r + 3 / sy) ? 1 : 2;
		if (j + n > fin) n = fin - j;
		v = INV(j + n * .5); bord = fmin(v - haut, bas - v);
		double creux = 0;
		if (d.coins && bord < r) { double k = r - fmax(0, bord); creux = r - sqrt(fmax(0, r * r - k * k)); }
		const double f = 1 / (1 - v * si / P), dec = ta * v * co;
		const double g = cx + sx * f * (gauche + creux + dec), dr = cx + sx * f * (droite - creux + dec);
		double v0 = (INV(j) - img[1]) * ky, v1 = (INV(j + n) - img[1]) * ky;
		v0 = fmin(fmax(v0, 0), t->height - 1); v1 = fmin(fmax(v1, v0 + .5), t->height);
#define BANDE(x0, x1, part) do { \
	const int de = fmax(0, (x0)), a_ = fmin(large, (x1)); \
	const float voile = alpha * (part); \
	if (a_ > de && voile > .003f) { \
		double u0 = ((de - cx) / (sx * f) - dec - img[0]) * kx, u1 = ((a_ - cx) / (sx * f) - dec - img[0]) * kx; \
		u0 = fmin(fmax(u0, 0), t->width - 1); u1 = fmin(fmax(u1, u0 + .5), t->width); \
		wlr_render_pass_add_texture(p, &(struct wlr_render_texture_options){.texture = t, .alpha = &voile, \
			.src_box = {u0, v0, u1 - u0, v1 - v0}, .dst_box = {de, j, a_ - de, n}}); \
	} } while (0)
		/* au milieu plein, et un pixel de chaque côté à moitié couvert : pas d'escalier sur les bords */
		const int i0 = ceil(g - .02), i1 = floor(dr + .02);
		if (i1 >= i0) {
			BANDE(i0 - 1, i0, borne(i0 - g));
			BANDE(i0, i1, 1);
			BANDE(i1, i1 + 1, borne(dr - i1));
		}
#undef BANDE
		j += n;
	}
#undef PROJ
#undef INV
}

static const double TAILLES[][3] = {{0, 4, 4}, {100, 2.5, 2.65}, {135, 1.55, 1.86}, {165, 1.15, 1.4}, {200, .86, 1.01},
	{235, .71, .78}, {260, .70, .73}, {290, .74, .76}, {340, .84, .85}, {400, .94, .94}, {470, .99, .99}, {560, 1, 1}};

static void composer(struct anim *a, struct wlr_render_pass *p, double t) {
	const double l = a->fen.width, h = a->fen.height, mx = a->fen.x + l / 2, my = a->fen.y + h / 2;
	if (a->fondu) {
		const double image[4] = {a->ext.x - mx, a->ext.y - my, a->ext.width, a->ext.height};
		plaquer(a, p, &a->photo, image, image, (struct pose){mx, my, 1, 1, 0, 0}, (struct decoupe){0}, 1 - doux(t));
		return;
	}
	const double dx = a->ix - mx, dy = a->iy - my, tuile = a->it * TUILE, start = tuile / h;
	const double pente = fmax(-600, fmin(600, dx));
	const double rect[4] = {-l / 2, -h / 2, l, h};
	const double image[4] = {a->ext.x - mx, a->ext.y - my, a->ext.width, a->ext.height};
	struct pose q;
	struct decoupe d = {.coins = true};
	double ombre, corps = 1, vide;
	if (a->ouvre) {
		/* depuis le bureau, elle décolle en douceur de son icône : on la voit partir */
		if (a->bureau) t = 1.09 * t * t / (t + .09);
		const double va = elan(7.7 * t) / elan(7.7), croit = elan(9 * fmax(0, t - .115)) / elan(9 * .885);
		const double k = .14 * va + .86 * croit, plie = 4 * k * (1 - k), s = start + (1 - start) * k;
		q = (struct pose){mx + dx * (1 - va), my + dy * (1 - va) * (1 - .28 * va), s, s,
			pente * .012 * plie * DEG, -18 * borne(dy / 320) * plie * DEG};
		d.cote = fmax(0, (l - h) / 2) * pow(1 - croit, 5);
		d.rayon = (tuile * .30 * (1 - k) + a->rayon * k + 13 * plie) / s;
		if (a->bureau) corps = doux((t - .06) / .1);   /* l'icône part seule : pas de bord de fenêtre dessous */
		ombre = doux((t - .5) / .5);
		vide = 1 - doux((t - .26) / .49);
	} else {
		const double c = fmin(1, t * FERME_MS / 360), petit = elan(10 * c) / elan(10);
		const double va = elan(5.75 * t * FERME_MS / 360) / elan(5.75 * FERME_MS / 360), plie = 4 * va * (1 - va);
		const double s = 1 - (1 - start) * petit;
		q = (struct pose){mx + dx * va, my + dy * va - 52 * plie, s, s, -pente * .012 * plie * DEG, 17 * plie * DEG};
		d.cote = fmax(0, (l - h) / 2) * doux((c - .19) / .31);
		d.rayon = (a->rayon * (1 - petit) + tuile * .30 * petit + 12 * plie) / s;
		ombre = 1 - doux(c / .2);
		corps = 1 - doux((c - .30) / .075);
		vide = doux(t / .12);
	}
	if (a->vide && a->epingle) {
		const float o = vide;
		wlr_render_pass_add_texture(p, &(struct wlr_render_texture_options){.texture = a->vide, .alpha = &o,
			.dst_box = {lround((a->fond.x - a->zone.x) * a->echelle), lround((a->fond.y - a->zone.y) * a->echelle),
			            lround(a->fond.width * a->echelle), lround(a->fond.height * a->echelle)}});
	}
	/* l'ombre : inutile sous la fenêtre quand celle-ci est opaque (au-delà de ses arrondis) */
	struct decoupe sous = {.trou = corps >= 1 ? rect : NULL, .marge = d.rayon + 2};
	const double cache[4] = {rect[0] + d.cote, rect[1], rect[2] - 2 * d.cote, rect[3]};
	if (sous.trou) sous.trou = cache;
	plaquer(a, p, &a->photo, image, image, q, sous, ombre * corps);
	plaquer(a, p, &a->photo, rect, image, q, d, corps);
	if (a->ouvre) {
		const double c = h / TUILE, carre[4] = {-c / 2, -c / 2, c, c};
		plaquer(a, p, &a->icone, carre, carre, q, (struct decoupe){0}, 1 - doux((t - .135) / .145));
	} else {
		const double ms = t * FERME_MS, c = a->it, carre[4] = {-c / 2, -c / 2, c, c};
		int i = 1;
		while (i < 11 && TAILLES[i][0] < ms) i++;
		const double *A = TAILLES[i - 1], *B = TAILLES[i], m = borne((ms - A[0]) / (B[0] - A[0]));
		q.s = A[1] + (B[1] - A[1]) * m; q.sy = A[2] + (B[2] - A[2]) * m;
		q.bascule = 0; q.biais *= .75;
		plaquer(a, p, &a->icone, carre, carre, q, (struct decoupe){0},
			doux((fmin(1, ms / 360) - .25) / .112) * (a->epingle || a->bureau ? 1 : 1 - doux((t - .7) / .3)));
	}
}

/* ---------- vie d'une animation ---------- */
static void finir(struct anim *a) {
	struct vue *v = a->vue;
	if (v) { v->anim = NULL; if (a->ouvre && v->montree) activer(v, true); }
	if (a->noeud) wlr_scene_node_destroy(&a->noeud->node);
	liberer(&a->photo);
	liberer(&a->icone);
	if (a->vide) wlr_texture_destroy(a->vide);
	if (a->vol[0]) unlink(a->vol);
	for (int i = 0; i < 3; i++) if (a->tampons[i]) wlr_buffer_drop(a->tampons[i]);
	wl_list_remove(&a->lien);
	free(a);
}
static void tout_finir(void) {
	struct anim *a, *b;
	wl_list_for_each_safe(a, b, &anims, lien) finir(a);
}

static double duree(const struct anim *a) {
	const char *l = getenv("PONTIS_LENTEUR");        /* pour les essais : ralentit tout */
	const double f = l && atof(l) >= 1 ? atof(l) : 1;
	return f * (a->fondu ? FONDU_MS : a->ouvre ? OUVRE_MS : FERME_MS);
}
static bool image(struct anim *a) {
	const double t = borne((maintenant() - a->debut) / duree(a));
	if (a->ouvre && a->vue) {               /* l'application continue de se dessiner pendant qu'elle grandit */
		struct timespec n;
		clock_gettime(CLOCK_MONOTONIC, &n);
		wlr_surface_send_frame_done(a->vue->surface, &n);
		if (!photographier(a)) return false;
	}
	const int l = ceil(a->zone.width * a->echelle), h = ceil(a->zone.height * a->echelle);
	struct wlr_buffer **b = NULL;
	for (int i = 0; i < 3 && !b; i++) {     /* un tampon que l'écran n'utilise plus */
		struct wlr_buffer **c = &a->tampons[(a->suivant + i) % 3];
		if (!*c || !(*c)->n_locks) { b = c; a->suivant = (a->suivant + i + 1) % 3; }
	}
	if (!b) return true;
	if (!*b && !(*b = tampon(a->sortie, l, h))) return false;
	struct wlr_render_pass *p = wlr_renderer_begin_buffer_pass(rendu, *b, NULL);
	if (!p) return false;
	wlr_render_pass_add_rect(p, &(struct wlr_render_rect_options){.box = {0, 0, l, h}, .blend_mode = WLR_RENDER_BLEND_MODE_NONE});
	/* comme dans le dock : la place reste vide, puis l'icône y revient pendant que la fenêtre finit de grandir */
	if (a->ouvre && a->vol[0] && t > .45) { unlink(a->vol); a->vol[0] = 0; }
	a->dessin = *b;
	composer(a, p, t);
	if (!wlr_render_pass_submit(p)) return false;
	wlr_scene_buffer_set_buffer(a->noeud, *b);
	wlr_output_schedule_frame(a->sortie);
	return true;
}

static bool sans_souris(struct wlr_scene_buffer *b, double *x, double *y) { return false; }

/* Place de l'application dans le dock ; à défaut, celle du bouton Applications. */
static bool trouver(struct vue *v, struct anim *a) {
	char dossier[256], ligne[1200], chemin[1024], cle[256], fichier[1024] = "";
	const char *base = getenv("XDG_RUNTIME_DIR"), *id = v->xdg && v->xdg->toplevel ? v->xdg->toplevel->app_id : NULL;
	if (!base || snprintf(dossier, sizeof dossier, "%s/pontis-dock", base) >= (int)sizeof dossier) return false;
	snprintf(chemin, sizeof chemin, "%s/liste", dossier);
	FILE *f = fopen(chemin, "re");
	if (!f) return false;
	double x, y, t, l, h;
	int fixe, fx = 0, fy = 0;
	bool exact = false;
	a->rayon = 12;
	double cx = 0, cy = 0, ct = 0, fin_clic;
	char portrait[1024] = "";
	while (fgets(ligne, sizeof ligne, f)) {
		if (sscanf(ligne, "fond %d %d", &fx, &fy) == 2) continue;
		/* app lancée depuis la fenêtre Applications : elle sort de l'icône cliquée (pour la fermeture : le dock) */
		if (sscanf(ligne, "clic %lf %lf %lf %lf %1023[^\n]", &fin_clic, &x, &y, &t, chemin) == 5) {
			if (a->ouvre && v->xdg && maintenant() < fin_clic) { cx = x; cy = y; ct = t; strcpy(portrait, chemin); }
			continue;
		}
		if (!v->xdg && sscanf(ligne, "carte %lf %lf %lf %lf %lf", &x, &y, &l, &h, &t) == 5) {
			a->fen = (struct wlr_box){x, y, l, h};
			a->rayon = t;
			continue;
		}
		if (sscanf(ligne, "app %255s %d %lf %lf %lf %1023[^\n]", cle, &fixe, &x, &y, &t, chemin) != 6) continue;
		bool ici = id && !strcasecmp(cle, id);
		if (exact || (!ici && strcmp(cle, "*"))) continue;
		exact = ici;
		a->ix = x; a->iy = y; a->it = t; a->epingle = fixe;
		strcpy(fichier, chemin);
	}
	fclose(f);
	/* app ouverte depuis une icône du bureau (pontis-icones) : elle sort de cette icône */
	snprintf(chemin, sizeof chemin, "%s/bureau", dossier);
	if (a->ouvre && v->xdg && (f = fopen(chemin, "re"))) {
		char source[1024];
		if (fscanf(f, "clic %lf %lf %lf %lf %1023[^\n]", &fin_clic, &x, &y, &t, source) == 5 && maintenant() < fin_clic) {
			cx = x; cy = y; ct = t; strcpy(portrait, source);
			strcpy(v->bureau, source);
		}
		fclose(f);
	}
	/* et elle y retourne, là où l'icône est maintenant (si le fichier n'est plus sur le bureau : le dock) */
	if (!a->ouvre && v->xdg && v->bureau[0] &&
	    snprintf(chemin, sizeof chemin, "%.1000s.place", v->bureau) < (int)sizeof chemin && (f = fopen(chemin, "re"))) {
		if (fscanf(f, "%lf %lf %lf", &x, &y, &t) == 3) {
			cx = x; cy = y; ct = t; strcpy(portrait, v->bureau);
		}
		fclose(f);
	}
	if (portrait[0]) {
		a->ix = cx; a->iy = cy; a->it = ct; a->epingle = false; a->depuis_clic = true;
		strcpy(fichier, portrait);
		if (!strcmp(portrait, v->bureau)) {
			a->bureau = true;
			snprintf(a->vol, sizeof a->vol, "%s.vol", portrait);
		}
	}
	if (!fichier[0] || a->it < 8 || a->fen.width < 40 || a->fen.height < 40) return false;
	a->icone.texture = lire_png(fichier, NULL);
	const int c = a->it + 2;
	a->fond = (struct wlr_box){a->ix - c / 2., a->iy - c / 2., c, c};
	if (a->epingle) {
		snprintf(chemin, sizeof chemin, "%s/fond.png", dossier);
		a->vide = lire_png(chemin, &(struct wlr_box){a->fond.x - fx, a->fond.y - fy, c, c});
	}
	return a->icone.texture;
}

static void fondre(struct vue *v);
static void lancer(struct vue *v, bool ouvre) {
	if (v->anim) { v->anim->ouvre = false; finir(v->anim); }
	if (!scene || !rendu || verrou || wl_list_length(&anims) >= 8) return;
	if (v->xdg && (!v->xdg->toplevel || v->xdg->toplevel->parent)) return;         /* boîte de dialogue */
	struct mesure m = {.v = v};
	int x, y;
	wlr_scene_node_coords(&v->arbre->node, &x, &y);
	if (v->xdg) {
		struct wlr_box g;
		wlr_xdg_surface_get_geometry(v->xdg, &g);
		m.fen = (struct wlr_box){x, y, g.width, g.height};
	}
	parcourir(&v->arbre->node, x, y, mesurer, &m);
	if (m.ext.width <= 0) return;

	struct anim *a = calloc(1, sizeof *a);
	if (!a) return;
	wl_list_insert(&anims, &a->lien);
	a->vue = v; a->ouvre = ouvre; a->ext = m.ext; a->fen = m.fen;
	v->anim = a;
	if (!trouver(v, a)) goto non;
	const double mx = a->fen.x + a->fen.width / 2., my = a->fen.y + a->fen.height / 2.;
	struct ecran *e;
	wl_list_for_each(e, &ecrans, lien) {
		int l, h;
		wlr_output_effective_resolution(e->so->output, &l, &h);
		if (mx >= e->so->x && mx < e->so->x + l && my >= e->so->y && my < e->so->y + h) a->sortie = e->so->output;
	}
	if (!a->sortie) goto non;
	a->echelle = a->sortie->scale;
	reduire(&a->icone, a->sortie);
	if (!v->xdg) a->ext = (struct wlr_box){a->fen.x - 90, a->fen.y - 70, a->fen.width + 180, a->fen.height + 180};
	a->zone = a->ext;
	unir(&a->zone, a->ix - a->it * 2, a->iy - a->it * 2, a->it * 4, a->it * 3);
	a->zone.x -= 50; a->zone.width += 100; a->zone.y -= 60; a->zone.height += 60;
	if (!photographier(a)) goto non;
	if (!(a->noeud = wlr_scene_buffer_create(&scene->tree, NULL))) goto non;
	a->noeud->point_accepts_input = sans_souris;
	wlr_scene_node_set_position(&a->noeud->node, a->zone.x, a->zone.y);
	wlr_scene_buffer_set_dest_size(a->noeud, a->zone.width, a->zone.height);
	if (a->vol[0]) {
		FILE *temoin = fopen(a->vol, "we");
		if (temoin) fclose(temoin);
	}
	a->debut = maintenant();
	if (a->depuis_clic) {           /* la fenêtre Applications s'efface sous l'app qui grandit */
		struct vue *w;
		wl_list_for_each(w, &vues, lien)
			if (!w->xdg && w->montree && w->surface->mapped) fondre(w);
		wlr_scene_node_raise_to_top(&a->noeud->node);
	}
	if (!image(a)) goto non;
	if (ouvre) activer(v, false);
	else { a->vue = NULL; v->anim = NULL; }
	return;
non:
	a->ouvre = false;
	finir(a);
}

/* L'icône qui s'envole ne reste pas dans la fenêtre : on pose sur la photo la même place, sans elle. */
static void vider_place(struct anim *a, double cx, double cy, double taille) {
	const char *base = getenv("XDG_RUNTIME_DIR");
	char chemin[300];
	if (!base || snprintf(chemin, sizeof chemin, "%s/pontis-dock/clic.png", base) >= (int)sizeof chemin) return;
	struct wlr_texture *t = lire_png(chemin, NULL);
	if (!t) return;
	struct image *i = &a->photo;
	const double c = taille + 2, e = a->echelle;
	struct wlr_render_pass *p = wlr_renderer_begin_buffer_pass(rendu, i->tampon, NULL);
	if (p) {
		wlr_render_pass_add_texture(p, &(struct wlr_render_texture_options){.texture = t,
			.blend_mode = WLR_RENDER_BLEND_MODE_NONE,
			.dst_box = {lround((cx - c / 2 - a->ext.x) * e), lround((cy - c / 2 - a->ext.y) * e), lround(c * e), lround(c * e)}});
		if (wlr_render_pass_submit(p)) {
			oublier_niveaux(i);
			wlr_texture_destroy(i->texture);
			i->texture = wlr_texture_from_buffer(rendu, i->tampon);
			reduire(i, a->sortie);
		}
	}
	wlr_texture_destroy(t);
}

static void fondre(struct vue *v) {
	const char *base = getenv("XDG_RUNTIME_DIR");
	char chemin[300], ligne[1200];
	double x = 0, y = 0, l = 0, h = 0, fin_clic = 0, cx = 0, cy = 0, ct = 0;
	if (v->anim) finir(v->anim);
	if (!base || snprintf(chemin, sizeof chemin, "%s/pontis-dock/liste", base) >= (int)sizeof chemin) return;
	FILE *f = fopen(chemin, "re");
	if (!f) return;
	while (fgets(ligne, sizeof ligne, f)) {
		if (sscanf(ligne, "carte %lf %lf %lf %lf", &x, &y, &l, &h) == 4) continue;
		sscanf(ligne, "clic %lf %lf %lf %lf", &fin_clic, &cx, &cy, &ct);
	}
	fclose(f);
	if (l < 40 || h < 40) return;
	struct anim *a = calloc(1, sizeof *a);
	if (!a) return;
	wl_list_insert(&anims, &a->lien);
	a->vue = v; a->fondu = true; v->anim = a;
	a->fen = (struct wlr_box){x, y, l, h};
	a->ext = a->zone = (struct wlr_box){x - 90, y - 70, l + 180, h + 180};
	struct ecran *e;
	wl_list_for_each(e, &ecrans, lien) {
		int el, eh;
		wlr_output_effective_resolution(e->so->output, &el, &eh);
		if (x >= e->so->x && x < e->so->x + el && y >= e->so->y && y < e->so->y + eh) a->sortie = e->so->output;
	}
	if (!a->sortie) goto non;
	a->echelle = a->sortie->scale;
	if (!photographier(a)) goto non;
	if (maintenant() < fin_clic && ct >= 8) vider_place(a, cx, cy, ct);
	if (!(a->noeud = wlr_scene_buffer_create(&scene->tree, NULL))) goto non;
	a->noeud->point_accepts_input = sans_souris;
	wlr_scene_node_set_position(&a->noeud->node, a->zone.x, a->zone.y);
	wlr_scene_buffer_set_dest_size(a->noeud, a->zone.width, a->zone.height);
	a->debut = maintenant();
	if (!image(a)) goto non;
	v->sans_retour = true;
	activer(v, false);
	a->vue = NULL; v->anim = NULL;      /* la photo continue seule : la fenêtre est détruite dès que le bureau la ferme */
	return;
non:
	finir(a);
}

/* ---------- fenêtres ---------- */
static void ouvrir(void *d) {
	struct vue *v = d;
	v->attente = false; v->differe = NULL;
	if (!v->montree || !v->surface->mapped) return;
	activer(v, true);
	lancer(v, true);
}
static void montrer(struct vue *v) {        /* on attend que labwc ait fini de placer la fenêtre */
	if (v->montree) return;
	v->montree = v->attente = true;
	v->sans_retour = false;
	struct wl_display *ecran = wl_client_get_display(wl_resource_get_client(v->surface->resource));
	v->differe = wl_event_loop_add_idle(wl_display_get_event_loop(ecran), ouvrir, v);
}
static void cacher(struct vue *v) {
	if (!v->montree) return;
	v->montree = false;
	if (v->attente) { wl_event_source_remove(v->differe); v->attente = false; return; }
	if (v->sans_retour) return;          /* elle s'est déjà effacée */
	lancer(v, false);
}

static struct vue *vue_de(struct wlr_scene_node *n) {
	struct vue *v;
	wl_list_for_each(v, &vues, lien) if (&v->arbre->node == n) return v;
	return NULL;
}
static void a_map(struct wl_listener *l, void *d) { struct vue *v = wl_container_of(l, v, map); if (!v->xdg) montrer(v); }
static void a_unmap(struct wl_listener *l, void *d) { struct vue *v = wl_container_of(l, v, unmap); cacher(v); }
static void a_destroy(struct wl_listener *l, void *d) {
	struct vue *v = wl_container_of(l, v, destroy);
	if (v->attente) wl_event_source_remove(v->differe);
	v->montree = false;
	if (v->anim) finir(v->anim);
	wl_list_remove(&v->map.link); wl_list_remove(&v->unmap.link); wl_list_remove(&v->destroy.link);
	wl_list_remove(&v->lien);
	free(v);
}
/* Écoute avant wlroots et labwc : à la fermeture, la fenêtre est encore entière. */
static struct vue *suivre(struct wlr_surface *s, struct wl_signal *fin) {
	struct vue *v = calloc(1, sizeof *v);
	if (!v) return NULL;
	v->surface = s;
	v->map.notify = a_map; wl_signal_add(&s->events.map, &v->map);
	v->unmap.notify = a_unmap; wl_signal_add(&s->events.unmap, &v->unmap);
	v->destroy.notify = a_destroy; wl_signal_add(fin, &v->destroy);
	wl_list_init(&v->lien);
	return v;
}

/* ---------- fonctions de wlroots écoutées ---------- */
struct wlr_scene *wlr_scene_create(void) {
	struct wlr_scene *s = VRAI(wlr_scene_create)();
	if (!scene) scene = s;
	return s;
}
struct wlr_renderer *wlr_renderer_autocreate(struct wlr_backend *b) {
	tout_finir();
	return rendu = VRAI(wlr_renderer_autocreate)(b);
}
struct wlr_allocator *wlr_allocator_autocreate(struct wlr_backend *b, struct wlr_renderer *r) {
	tout_finir();
	return alloc = VRAI(wlr_allocator_autocreate)(b, r);
}

void wlr_scene_node_set_enabled(struct wlr_scene_node *n, bool oui) {
	struct vue *v = vue_de(n);
	if (v && v->surface->mapped) {
		if (oui) {
			const bool deja = v->montree;
			montrer(v);
			if (deja && v->anim) return;        /* elle reste cachée jusqu'à la fin du mouvement */
		} else cacher(v);
	}
	VRAI(wlr_scene_node_set_enabled)(n, oui);
}

struct wlr_scene_tree *wlr_scene_xdg_surface_create(struct wlr_scene_tree *parent, struct wlr_xdg_surface *x) {
	struct vue *v = x->role == WLR_XDG_SURFACE_ROLE_TOPLEVEL ? suivre(x->surface, &x->events.destroy) : NULL;
	struct wlr_scene_tree *t = VRAI(wlr_scene_xdg_surface_create)(parent, x);
	if (v) { v->xdg = x; v->arbre = parent; wl_list_insert(&vues, &v->lien); }
	return t;
}

struct wlr_scene_layer_surface_v1 *wlr_scene_layer_surface_v1_create(struct wlr_scene_tree *parent, struct wlr_layer_surface_v1 *c) {
	struct vue *v = c->namespace && !strcmp(c->namespace, "pontis-applications") ? suivre(c->surface, &c->events.destroy) : NULL;
	struct wlr_scene_layer_surface_v1 *s = VRAI(wlr_scene_layer_surface_v1_create)(parent, c);
	if (v && s) { v->arbre = s->tree; wl_list_insert(&vues, &v->lien); }
	else if (v) a_destroy(&v->destroy, NULL);
	return s;
}

static void a_frame(struct wl_listener *l, void *d) {
	struct ecran *e = wl_container_of(l, e, frame);
	struct anim *a, *b;
	wl_list_for_each_safe(a, b, &anims, lien) {
		if (a->sortie != e->so->output || !a->noeud) continue;
		if (maintenant() - a->debut >= duree(a) || !image(a)) finir(a);
	}
}
static void a_fin_ecran(struct wl_listener *l, void *d) {
	struct ecran *e = wl_container_of(l, e, destroy);
	tout_finir();
	wl_list_remove(&e->frame.link); wl_list_remove(&e->destroy.link); wl_list_remove(&e->lien);
	free(e);
}
struct wlr_scene_output *wlr_scene_output_create(struct wlr_scene *s, struct wlr_output *o) {
	struct wlr_scene_output *so = VRAI(wlr_scene_output_create)(s, o);
	struct ecran *e = so ? calloc(1, sizeof *e) : NULL;
	if (e) {
		e->so = so;
		e->frame.notify = a_frame; wl_signal_add(&o->events.frame, &e->frame);
		e->destroy.notify = a_fin_ecran; wl_signal_add(&so->events.destroy, &e->destroy);
		wl_list_insert(&ecrans, &e->lien);
	}
	return so;
}

/* Écran verrouillé : aucune photo de fenêtre ne doit passer par-dessus. */
static void a_deverrouille(struct wl_listener *l, void *d) { verrou = false; }
static void a_verrou_detruit(struct wl_listener *l, void *d) {       /* sans « unlock », l'écran reste verrouillé */
	verrou_suivi = false;
	wl_list_remove(&deverrouille.link); wl_list_remove(&verrou_detruit.link);
}
static void a_verrouille(struct wl_listener *l, void *d) {
	struct wlr_session_lock_v1 *s = d;
	verrou = true;
	if (verrou_suivi) return;
	verrou_suivi = true;
	tout_finir();
	deverrouille.notify = a_deverrouille; wl_signal_add(&s->events.unlock, &deverrouille);
	verrou_detruit.notify = a_verrou_detruit; wl_signal_add(&s->events.destroy, &verrou_detruit);
}
static void a_fin_verrous(struct wl_listener *l, void *d) { wl_list_remove(&verrouille.link); wl_list_remove(&fin_verrous.link); }
struct wlr_session_lock_manager_v1 *wlr_session_lock_manager_v1_create(struct wl_display *d) {
	struct wlr_session_lock_manager_v1 *m = VRAI(wlr_session_lock_manager_v1_create)(d);
	if (m) {
		verrouille.notify = a_verrouille; wl_signal_add(&m->events.new_lock, &verrouille);
		fin_verrous.notify = a_fin_verrous; wl_signal_add(&m->events.destroy, &fin_verrous);
	}
	return m;
}
