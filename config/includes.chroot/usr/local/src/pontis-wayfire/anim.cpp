/* L'animation du dock, portée de pontis-fenetres.c vers Wayfire : mêmes courbes, mêmes durées, mêmes fichiers.
 * Ici la carte graphique dessine la fenêtre inclinée pixel par pixel, au lieu de la tracer ligne par ligne. */
#include <cairo.h>
#include <cmath>
#include <cstring>
#include <strings.h>
#include <ctime>
#include <list>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <unistd.h>
#include <glm/glm.hpp>
#include <wayfire/core.hpp>
#include <wayfire/opengl.hpp>
#include <wayfire/output.hpp>
#include <wayfire/output-layout.hpp>
#include <wayfire/plugin.hpp>
#include <wayfire/render-manager.hpp>
#include <wayfire/scene.hpp>
#include <wayfire/signal-definitions.hpp>
#include <wayfire/toplevel-view.hpp>
#include <wayfire/util.hpp>
#include <wayfire/view.hpp>

namespace pontis
{
constexpr double OUVRE_MS = 500, FERME_MS = 560, FONDU_MS = 220, TUILE = 171. / 192., DEG = M_PI / 180., P = 1280;
constexpr double TAILLES[][3] = {{0, 4, 4}, {100, 2.5, 2.65}, {135, 1.55, 1.86}, {165, 1.15, 1.4}, {200, .86, 1.01},
    {235, .71, .78}, {260, .70, .73}, {290, .74, .76}, {340, .84, .85}, {400, .94, .94}, {470, .99, .99}, {560, 1, 1}};

#define TRACE(...) do { if (getenv("PONTIS_TRACE")) { fprintf(stderr, "pontis-anim: " __VA_ARGS__); fputc('\n', stderr); } } while (0)

static double maintenant()
{
    timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000. + t.tv_nsec / 1e6;
}
static double borne(double u) { return u < 0 ? 0 : u > 1 ? 1 : u; }
static double doux(double u) { u = borne(u); return u * u * (3 - 2 * u); }
static double elan(double x) { return 1 - (1 + x) * std::exp(-x); }

struct boite { double x = 0, y = 0, l = 0, h = 0; };
struct pose { double x, y, s, sy, biais, bascule; };
struct decoupe { double cote = 0, rayon = 0; bool coins = false; const boite *trou = nullptr; double marge = 0; };
struct texture { GLuint id = 0; bool retournee = false, bgra = false, ok = false; };

static const char *SOMMET = R"(#version 100
attribute highp vec2 position;
varying highp vec2 pos;
uniform mat4 mvp;
void main() { pos = position; gl_Position = mvp * vec4(position, 0.0, 1.0); })";

/* l'inverse exact de la projection de pontis-fenetres.c : un point de l'écran -> un point de la fenêtre */
static const char *FRAGMENT = R"(#version 100
precision highp float;
varying highp vec2 pos;
uniform sampler2D image;
uniform vec4 centre, angles, rect, source, trou;
uniform float rayon, voile, echelle, retournee, bgra, avec_trou;
void main() {
    float cx = centre.x, cy = centre.y, sx = centre.z, sy = centre.w;
    float co = angles.x, si = angles.y, ta = angles.z;
    float y_ = (pos.y - cy) / sy;
    float v = y_ / (co + y_ * si / 1280.0);
    float z = 1.0 - v * si / 1280.0;
    vec2 p = vec2((pos.x - cx) * z / sx - ta * v * co, v);
    if (avec_trou > 0.5 && p.x > trou.x && p.x < trou.x + trou.z && p.y > trou.y && p.y < trou.y + trou.w) discard;
    vec2 demi = rect.zw * 0.5;
    vec2 q = abs(p - rect.xy - demi) - demi + rayon;
    float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - rayon;
    float pixel = max(z / sx, 1.0 / (sy * co)) / echelle;
    float couvert = clamp(0.5 - d / pixel, 0.0, 1.0);
    vec2 uv = (p - source.xy) / source.zw;
    if (couvert <= 0.0 || uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) discard;
    if (retournee > 0.5) uv.y = 1.0 - uv.y;
    /* neuf lectures réparties dans le pixel : le texte et les icônes restent nets en petit */
    vec2 pas = vec2(pixel) / source.zw / 3.0;
    vec4 c = vec4(0.0);
    for (int i = -1; i <= 1; i++)
        for (int j = -1; j <= 1; j++)
            c += texture2D(image, uv + vec2(float(i), float(j)) * pas);
    c /= 9.0;
    if (bgra > 0.5) c = c.bgra;
    /* la fenêtre opaque reste opaque : sa photo garde parfois quelques % de transparence que l'écran ignore */
    if (c.a > 0.85) c = vec4(c.rgb / c.a, 1.0);
    gl_FragColor = c * (couvert * voile);
})";

static void preparer(GLuint id)
{
    GL_CALL(glBindTexture(GL_TEXTURE_2D, id));
    GL_CALL(glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE));
    GL_CALL(glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE));
    GL_CALL(glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR));
    GL_CALL(glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR));
}

static texture lire_png(const std::string& chemin)
{
    texture t;
    cairo_surface_t *s = cairo_image_surface_create_from_png(chemin.c_str());
    if (cairo_surface_status(s) == CAIRO_STATUS_SUCCESS)
    {
        OpenGL::render_begin();
        GL_CALL(glGenTextures(1, &t.id));
        GL_CALL(glBindTexture(GL_TEXTURE_2D, t.id));
        GL_CALL(glPixelStorei(GL_UNPACK_ALIGNMENT, 4));
        GL_CALL(glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, cairo_image_surface_get_width(s),
            cairo_image_surface_get_height(s), 0, GL_RGBA, GL_UNSIGNED_BYTE, cairo_image_surface_get_data(s)));
        preparer(t.id);
        OpenGL::render_end();
        t.bgra = t.ok = true;
    }

    cairo_surface_destroy(s);
    return t;
}

struct anim
{
    wayfire_view vue = nullptr;        /* nul dès que la fenêtre part */
    wf::output_t *sortie = nullptr;
    bool ouvre = true, epingle = false, fondu = false, depuis_clic = false, bureau = false;
    bool pret = false, cachee = false;
    double debut = 0, ix = 0, iy = 0, it = 0, rayon = 12;
    boite zone, ext, fen;
    wf::render_target_t photo;
    texture icone;
    std::string vol, portrait;         /* témoin « l'icône du bureau est en vol » */
};
}

using namespace pontis;

class wayfire_pontis_anim : public wf::plugin_interface_t
{
    std::list<std::unique_ptr<anim>> anims;
    OpenGL::program_t programme;
    std::map<uint32_t, std::string> bureaux;       /* vue -> icône du bureau d'où elle est sortie */
    std::map<wf::output_t*, std::pair<std::unique_ptr<wf::effect_hook_t>, std::unique_ptr<wf::effect_hook_t>>> crochets;
    std::string dossier;

    double duree(const anim& a)
    {
        const char *l = getenv("PONTIS_LENTEUR");
        const double f = l && atof(l) >= 1 ? atof(l) : 1;
        return f * (a.fondu ? FONDU_MS : a.ouvre ? OUVRE_MS : FERME_MS);
    }

    static bool verrouille()
    {
        for (auto& o : wf::get_core().output_layout->get_outputs())
        {
            if (!o->node_for_layer(wf::scene::layer::LOCK)->get_children().empty())
            {
                return true;
            }
        }

        return false;
    }

    /* le dock cache et remontre lui-même l'icône qui s'envole : on lui dit laquelle, et depuis quand */
    /* pour les essais : PONTIS_FIGE=fichier arrête le mouvement à l'instant écrit dedans (0 à 1) */
    static double fige()
    {
        const char *chemin = getenv("PONTIS_FIGE");
        double t = -1;
        if (FILE *f = chemin ? fopen(chemin, "re") : nullptr)
        {
            if (fscanf(f, "%lf", &t) != 1)
            {
                t = -1;
            }

            fclose(f);
        }

        return t;
    }

    double avancee(const anim& a)
    {
        const double t = fige();
        return t >= 0 ? t : (maintenant() - a.debut) / duree(a);
    }

    void signaler(const anim *a)
    {
        const std::string chemin = dossier + "/vol";
        if (!a)
        {
            unlink(chemin.c_str());
            return;
        }

        if (FILE *f = fopen((chemin + ".neuf").c_str(), "we"))
        {
            const double t = fige(), d = t >= 0 ? 1e8 : duree(*a), debut = t >= 0 ? maintenant() - t * d : a->debut;
            fprintf(f, "%s %.0f %.0f %s\n", a->ouvre ? "ouvre" : "ferme", debut, d, a->portrait.c_str());
            fclose(f);
            rename((chemin + ".neuf").c_str(), chemin.c_str());
        }
    }

    /* Place de l'application dans le dock ; à défaut, celle du bouton Applications. */
    bool trouver(anim& a, const std::string& id, uint32_t numero, bool appli)
    {
        char ligne[1200], chemin[1024], cle[256];
        std::string fichier, portrait;
        FILE *f = fopen((dossier + "/liste").c_str(), "re");
        if (!f)
        {
            return false;
        }

        double x, y, t, l, h, fin_clic, cx = 0, cy = 0, ct = 0;
        int fixe;
        bool exact = false;
        while (fgets(ligne, sizeof ligne, f))
        {
            if (sscanf(ligne, "clic %lf %lf %lf %lf %1023[^\n]", &fin_clic, &x, &y, &t, chemin) == 5)
            {
                if (a.ouvre && appli && (maintenant() < fin_clic))
                {
                    cx = x; cy = y; ct = t; portrait = chemin;
                }

                continue;
            }

            if (!appli && (sscanf(ligne, "carte %lf %lf %lf %lf %lf", &x, &y, &l, &h, &t) == 5))
            {
                a.fen = {x, y, l, h};
                a.rayon = t;
                continue;
            }

            if (sscanf(ligne, "app %255s %d %lf %lf %lf %1023[^\n]", cle, &fixe, &x, &y, &t, chemin) != 6)
            {
                continue;
            }

            const bool ici = !id.empty() && !strcasecmp(cle, id.c_str());
            if (exact || (!ici && strcmp(cle, "*")))
            {
                continue;
            }

            exact = ici;
            a.ix = x; a.iy = y; a.it = t; a.epingle = fixe;
            fichier = chemin;
        }

        fclose(f);
        if (a.ouvre && appli && (f = fopen((dossier + "/bureau").c_str(), "re")))
        {
            char source[1024];
            if ((fscanf(f, "clic %lf %lf %lf %lf %1023[^\n]", &fin_clic, &x, &y, &t, source) == 5) &&
                (maintenant() < fin_clic))
            {
                cx = x; cy = y; ct = t; portrait = source;
                bureaux[numero] = source;
            }

            fclose(f);
        }

        /* et elle y retourne, là où l'icône est maintenant */
        if (!a.ouvre && appli && bureaux.count(numero) && (f = fopen((bureaux[numero] + ".place").c_str(), "re")))
        {
            if (fscanf(f, "%lf %lf %lf", &x, &y, &t) == 3)
            {
                cx = x; cy = y; ct = t; portrait = bureaux[numero];
            }

            fclose(f);
        }

        if (!portrait.empty())
        {
            a.ix = cx; a.iy = cy; a.it = ct; a.epingle = false; a.depuis_clic = true;
            fichier = portrait;
            if (bureaux.count(numero) && (bureaux[numero] == portrait))
            {
                a.bureau = true;
                a.vol  = portrait + ".vol";
            }
        }

        if (fichier.empty() || (a.it < 8) || (a.fen.l < 40) || (a.fen.h < 40))
        {
            return false;
        }

        a.portrait = fichier;
        a.icone    = lire_png(fichier);
        return a.icone.ok;
    }

    static boite de(const wf::geometry_t& g, const wf::geometry_t& o)
    {
        return {double(g.x + o.x), double(g.y + o.y), double(g.width), double(g.height)};
    }

    void photographier(anim& a)
    {
        a.vue->take_snapshot(a.photo);
        a.ext = de(a.photo.geometry, a.sortie->get_layout_geometry());
        OpenGL::render_begin();
        preparer(a.photo.tex);
        OpenGL::render_end();
    }

    void brancher(wf::output_t *o)
    {
        if (!crochets.count(o))
        {
            auto avant = std::make_unique<wf::effect_hook_t>([=] () { preparer_image(o); });
            auto apres = std::make_unique<wf::effect_hook_t>([=] () { dessiner(o); });
            o->render->add_effect(avant.get(), wf::OUTPUT_EFFECT_PRE);
            o->render->add_effect(apres.get(), wf::OUTPUT_EFFECT_OVERLAY);
            crochets[o] = {std::move(avant), std::move(apres)};
        }

        o->render->damage_whole();
        o->render->schedule_redraw();
    }

    void cacher(anim& a)
    {
        if (!a.cachee)
        {
            wf::scene::set_node_enabled(a.vue->get_root_node(), false);
            a.cachee = true;
        }
    }

    void finir(anim& a)
    {
        if (a.cachee && a.vue)
        {
            wf::scene::set_node_enabled(a.vue->get_root_node(), true);
        }

        OpenGL::render_begin();
        a.photo.release();
        if (a.icone.ok)
        {
            GL_CALL(glDeleteTextures(1, &a.icone.id));
        }

        OpenGL::render_end();
        if (!a.vol.empty())
        {
            unlink(a.vol.c_str());
        }

        if (a.pret && a.epingle)
        {
            signaler(nullptr);
        }

        a.sortie->render->damage_whole();
    }

    void finir_vue(wayfire_view v)
    {
        for (auto it = anims.begin(); it != anims.end();)
        {
            if ((*it)->vue == v)
            {
                finir(**it);
                it = anims.erase(it);
            } else
            {
                ++it;
            }
        }
    }

    /* prend la mesure de la fenêtre et de son icône ; faux : la fenêtre se montre normalement */
    bool demarrer(anim& a)
    {
        auto v   = a.vue;
        auto top = wf::toplevel_cast(v);
        const bool appli = bool(top);
        const auto o = a.sortie->get_layout_geometry();
        if (top)
        {
            a.fen = de(top->get_geometry(), o);
        }

        if (!trouver(a, v->get_app_id(), v->get_id(), appli))
        {
            TRACE("pas de place pour %s (fen %.0fx%.0f, it %.0f)", v->get_app_id().c_str(), a.fen.l, a.fen.h, a.it);
            return false;
        }

        photographier(a);
        if (!appli)
        {
            a.ext = {a.fen.x - 90, a.fen.y - 70, a.fen.l + 180, a.fen.h + 180};
            a.ext = de(a.photo.geometry, o);
        }

        const double x0 = std::min(a.ext.x, a.ix - a.it * 2) - 50, y0 = std::min(a.ext.y, a.iy - a.it * 2) - 60;
        const double x1 = std::max(a.ext.x + a.ext.l, a.ix + a.it * 2) + 50;
        const double y1 = std::max(a.ext.y + a.ext.h, a.iy + a.it) + 60;
        a.zone  = {x0, y0, x1 - x0, y1 - y0};
        a.debut = maintenant();
        a.pret  = true;
        TRACE("parti : zone %.0f %.0f %.0f %.0f icone %.0f %.0f fen %.0f %.0f", a.zone.x, a.zone.y, a.zone.l, a.zone.h, a.ix, a.iy, a.fen.x, a.fen.y);
        if (!a.vol.empty())
        {
            if (FILE *t = fopen(a.vol.c_str(), "we"))
            {
                fclose(t);
            }
        }

        if (a.epingle)
        {
            signaler(&a);
        }

        return true;
    }

    void lancer(wayfire_view v, bool ouvre)
    {
        TRACE("lancer %s ouvre=%d sortie=%d", v->get_app_id().c_str(), ouvre, !!v->get_output());
        if (!v->get_output() || verrouille())
        {
            return;
        }

        const auto top = wf::toplevel_cast(v);
        const bool carte = !top && (v->get_app_id() == "pontis-applications");
        if ((!top && !carte) || (top && top->parent) || (anims.size() >= 8))
        {
            return;
        }

        finir_vue(v);
        auto a = std::make_unique<anim>();
        a->vue    = v;
        a->sortie = v->get_output();
        a->ouvre  = ouvre;
        if (ouvre)
        {
            cacher(*a);                 /* la place est connue à la prochaine image */
        } else
        {
            if (!demarrer(*a))
            {
                finir(*a);
                return;
            }

            a->vue = nullptr;           /* la photo continue seule */
        }

        brancher(a->sortie);
        anims.push_back(std::move(a));
    }

    /* la fenêtre Applications s'efface sous l'app qui sort d'une de ses icônes */
    void fondre(wayfire_view v)
    {
        char ligne[1200];
        double x = 0, y = 0, l = 0, h = 0, fin_clic = 0, cx = 0, cy = 0, ct = 0;
        finir_vue(v);
        FILE *f = fopen((dossier + "/liste").c_str(), "re");
        if (!f)
        {
            return;
        }

        while (fgets(ligne, sizeof ligne, f))
        {
            if (sscanf(ligne, "carte %lf %lf %lf %lf", &x, &y, &l, &h) != 4)
            {
                sscanf(ligne, "clic %lf %lf %lf %lf", &fin_clic, &cx, &cy, &ct);
            }
        }

        fclose(f);
        if ((l < 40) || (h < 40))
        {
            return;
        }

        auto a = std::make_unique<anim>();
        a->vue    = v;
        a->sortie = v->get_output();
        a->fondu  = true;
        a->ouvre  = false;
        a->fen    = {x, y, l, h};
        photographier(*a);
        a->zone = {x - 90, y - 70, l + 180, h + 180};
        texture place;
        if ((maintenant() < fin_clic) && (ct >= 8) && (place = lire_png(dossier + "/clic.png")).ok)
        {
            const double c = ct + 2;
            const auto o = a->sortie->get_layout_geometry();
            a->photo.geometry = {int(a->ext.x), int(a->ext.y), int(a->ext.l), int(a->ext.h)};
            OpenGL::render_begin(a->photo);
            GL_CALL(glDisable(GL_BLEND));
            OpenGL::render_texture(wf::texture_t{place.id}, a->photo,
                wf::geometry_t{int(std::lround(cx - c / 2)), int(std::lround(cy - c / 2)), int(c), int(c)},
                glm::vec4(1.f), OpenGL::TEXTURE_TRANSFORM_INVERT_Y);
            GL_CALL(glEnable(GL_BLEND));
            preparer(a->photo.tex);
            GL_CALL(glDeleteTextures(1, &place.id));
            OpenGL::render_end();
        }

        a->pret  = true;
        a->debut = maintenant();
        cacher(*a);
        wf::scene::set_node_enabled(v->get_root_node(), false);      /* reste cachée jusqu'à sa fermeture */
        a->cachee = false;
        a->vue    = nullptr;
        effacees.insert(v->get_id());
        brancher(a->sortie);
        anims.push_back(std::move(a));
    }

    std::set<uint32_t> effacees;

    void preparer_image(wf::output_t *o)
    {
        for (auto it = anims.begin(); it != anims.end();)
        {
            anim& a = **it;
            if (a.sortie != o)
            {
                ++it;
                continue;
            }

            bool garde = !verrouille();
            std::vector<wayfire_view> a_effacer;
            if (garde && !a.pret)
            {
                garde = demarrer(a);
                if (garde && a.depuis_clic)
                {
                    for (auto& w : wf::get_core().get_all_views())
                    {
                        if (w->is_mapped() && (w->get_app_id() == "pontis-applications") && !effacees.count(w->get_id()))
                        {
                            a_effacer.push_back(w);
                        }
                    }
                }
            }

            const double t = a.pret ? avancee(a) : 0;
            if (a.pret && a.epingle && (fige() >= 0))
            {
                signaler(&a);
            }

            /* un instant de plus : le dock a le temps de remettre son icône sous la dernière image */
            if (!garde || (t >= 1 + (a.epingle ? 50. / duree(a) : 0)))
            {
                finir(a);
                it = anims.erase(it);
                continue;
            }

            if (a.ouvre && a.vue)
            {
                timespec n;
                clock_gettime(CLOCK_MONOTONIC, &n);
                if (auto s = a.vue->get_wlr_surface())
                {
                    wlr_surface_send_frame_done(s, &n);
                }

                photographier(a);
                if (!a.vol.empty() && (t > .45))
                {
                    unlink(a.vol.c_str());
                    a.vol.clear();
                }
            }

            const auto og = o->get_layout_geometry();
            o->render->damage(wlr_box{int(a.zone.x) - og.x, int(a.zone.y) - og.y, int(a.zone.l) + 1, int(a.zone.h) + 1});
            ++it;
            for (auto& w : a_effacer)
            {
                fondre(w);
            }
        }

        if (!anims.empty())
        {
            o->render->schedule_redraw();
        }
    }

    void plaquer(const wf::render_target_t& cible, const texture& tex, const boite& rect, const boite& img,
        const pose& q, const decoupe& d, double opacite)
    {
        const double gauche = rect.x + d.cote, droite = rect.x + rect.l - d.cote;
        if (!tex.ok || (opacite <= .003) || (droite - gauche < .5) || (q.s <= 0) || (q.sy <= 0))
        {
            return;
        }

        const double r = d.coins ? std::fmax(0, std::fmin(d.rayon, std::fmin((droite - gauche) / 2, rect.h / 2))) : 0;
        const float g = cible.geometry.x, h = cible.geometry.y, l = cible.geometry.width, b = cible.geometry.height;
        const GLfloat coins[] = {g, h, g + l, h, g + l, h + b, g, h + b};
        programme.use(wf::TEXTURE_TYPE_RGBA);
        programme.attrib_pointer("position", 2, 0, coins);
        programme.uniformMatrix4f("mvp", cible.get_orthographic_projection());
        programme.uniform1i("image", 0);
        programme.uniform4f("centre", glm::vec4(q.x - origine.x, q.y - origine.y, q.s, q.sy));
        programme.uniform4f("angles", glm::vec4(std::cos(q.bascule), std::sin(q.bascule), std::tan(q.biais), 0));
        programme.uniform4f("rect", glm::vec4(gauche, rect.y, droite - gauche, rect.h));
        programme.uniform4f("source", glm::vec4(img.x, img.y, img.l, img.h));
        const boite t = d.trou ? boite{d.trou->x + d.marge, d.trou->y + d.marge, d.trou->l - 2 * d.marge,
            d.trou->h - 2 * d.marge} : boite{};
        programme.uniform4f("trou", glm::vec4(t.x, t.y, t.l, t.h));
        programme.uniform1f("avec_trou", d.trou && t.l > 0 && t.h > 0);
        programme.uniform1f("rayon", r);
        programme.uniform1f("voile", borne(opacite));
        programme.uniform1f("echelle", cible.scale);
        programme.uniform1f("retournee", tex.retournee);
        programme.uniform1f("bgra", tex.bgra);
        GL_CALL(glActiveTexture(GL_TEXTURE0));
        GL_CALL(glBindTexture(GL_TEXTURE_2D, tex.id));
        GL_CALL(glDrawArrays(GL_TRIANGLE_FAN, 0, 4));
        programme.deactivate();
    }

    wf::point_t origine{0, 0};

    /* le mouvement : copie de composer() dans pontis-fenetres.c */
    void composer(const wf::render_target_t& cible, anim& a, double t)
    {
        const texture photo{a.photo.tex, true, false, true};
        const double l = a.fen.l, h = a.fen.h, mx = a.fen.x + l / 2, my = a.fen.y + h / 2;
        const boite image{a.ext.x - mx, a.ext.y - my, a.ext.l, a.ext.h};
        if (a.fondu)
        {
            plaquer(cible, photo, image, image, {mx, my, 1, 1, 0, 0}, {}, 1 - doux(t));
            return;
        }

        const double dx = a.ix - mx, dy = a.iy - my, tuile = a.it * TUILE, start = tuile / h;
        const double pente = std::fmax(-600, std::fmin(600, dx));
        const boite rect{-l / 2, -h / 2, l, h};
        pose q;
        decoupe d;
        d.coins = true;
        double ombre, corps = 1;
        if (a.ouvre)
        {
            if (a.bureau)
            {
                t = 1.09 * t * t / (t + .09);
            }

            const double va = elan(7.7 * t) / elan(7.7), croit = elan(9 * std::fmax(0, t - .115)) / elan(9 * .885);
            const double k = .14 * va + .86 * croit, plie = 4 * k * (1 - k), s = start + (1 - start) * k;
            q = {mx + dx * (1 - va), my + dy * (1 - va) * (1 - .28 * va), s, s,
                pente * .012 * plie * DEG, -18 * borne(dy / 320) * plie * DEG};
            d.cote  = std::fmax(0, (l - h) / 2) * std::pow(1 - croit, 5);
            d.rayon = (tuile * .30 * (1 - k) + a.rayon * k + 13 * plie) / s;
            if (a.bureau)
            {
                corps = doux((t - .06) / .1);
            }

            ombre = doux((t - .5) / .5);
        } else
        {
            const double c = std::fmin(1, t * FERME_MS / 360), petit = elan(10 * c) / elan(10);
            const double va = elan(5.75 * t * FERME_MS / 360) / elan(5.75 * FERME_MS / 360), plie = 4 * va * (1 - va);
            const double s = 1 - (1 - start) * petit;
            q = {mx + dx * va, my + dy * va - 52 * plie, s, s, -pente * .012 * plie * DEG, 17 * plie * DEG};
            d.cote  = std::fmax(0, (l - h) / 2) * doux((c - .19) / .31);
            d.rayon = (a.rayon * (1 - petit) + tuile * .30 * petit + 12 * plie) / s;
            ombre   = 1 - doux(c / .2);
            corps   = 1 - doux((c - .30) / .075);
        }

        const boite cache{rect.x + d.cote, rect.y, rect.l - 2 * d.cote, rect.h};
        decoupe sous;
        sous.trou  = corps >= 1 ? &cache : nullptr;
        sous.marge = d.rayon + 2;
        plaquer(cible, photo, image, image, q, sous, ombre * corps);
        plaquer(cible, photo, rect, image, q, d, corps);
        if (a.ouvre)
        {
            const double c = h / TUILE;
            const boite carre{-c / 2, -c / 2, c, c};
            plaquer(cible, a.icone, carre, carre, q, {}, 1 - doux((t - .135) / .145));
        } else
        {
            const double ms = t * FERME_MS, c = a.it;
            const boite carre{-c / 2, -c / 2, c, c};
            int i = 1;
            while (i < 11 && TAILLES[i][0] < ms)
            {
                i++;
            }

            const double *A = TAILLES[i - 1], *B = TAILLES[i], m = borne((ms - A[0]) / (B[0] - A[0]));
            q.s       = A[1] + (B[1] - A[1]) * m;
            q.sy      = A[2] + (B[2] - A[2]) * m;
            q.bascule = 0;
            q.biais  *= .75;
            plaquer(cible, a.icone, carre, carre, q, {},
                doux((std::fmin(1, ms / 360) - .25) / .112) * (a.epingle || a.bureau ? 1 : 1 - doux((t - .7) / .3)));
        }
    }

    void dessiner(wf::output_t *o)
    {
        auto cible = o->render->get_target_framebuffer();
        const auto g = o->get_layout_geometry();
        origine = {g.x, g.y};
        OpenGL::render_begin(cible);
        GL_CALL(glEnable(GL_BLEND));
        GL_CALL(glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA));
        for (auto& a : anims)
        {
            if ((a->sortie == o) && a->pret)
            {
                composer(cible, *a, borne(avancee(*a)));
            }
        }

        OpenGL::render_end();
    }

    wf::signal::connection_t<wf::view_mapped_signal> a_montree = [=] (wf::view_mapped_signal *ev)
    {
        lancer(ev->view, true);
    };
    wf::signal::connection_t<wf::view_pre_unmap_signal> a_partante = [=] (wf::view_pre_unmap_signal *ev)
    {
        if (effacees.erase(ev->view->get_id()))
        {
            return;
        }

        auto top = wf::toplevel_cast(ev->view);
        if (!top || !top->minimized)
        {
            lancer(ev->view, false);
        }

        bureaux.erase(ev->view->get_id());
    };
    wf::signal::connection_t<wf::view_unmapped_signal> a_partie = [=] (wf::view_unmapped_signal *ev)
    {
        finir_vue(ev->view);
    };
    wf::signal::connection_t<wf::view_minimized_signal> a_reduite = [=] (wf::view_minimized_signal *ev)
    {
        lancer(ev->view, !ev->view->minimized);
    };

  public:
    void init() override
    {
        const char *base = getenv("XDG_RUNTIME_DIR");
        if (!base)
        {
            return;
        }

        dossier = std::string(base) + "/pontis-dock";
        OpenGL::render_begin();
        programme.set_simple(OpenGL::compile_program(SOMMET, FRAGMENT));
        OpenGL::render_end();
        wf::get_core().connect(&a_montree);
        wf::get_core().connect(&a_partante);
        wf::get_core().connect(&a_partie);
        wf::get_core().connect(&a_reduite);
    }

    void fini() override
    {
        for (auto& a : anims)
        {
            finir(*a);
        }

        anims.clear();
        for (auto& [o, c] : crochets)
        {
            o->render->rem_effect(c.first.get());
            o->render->rem_effect(c.second.get());
        }

        OpenGL::render_begin();
        programme.free_resources();
        OpenGL::render_end();
    }
};

DECLARE_WAYFIRE_PLUGIN(wayfire_pontis_anim);
