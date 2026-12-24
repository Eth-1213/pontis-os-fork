/* Pontis Boot : l'animation de Pontis dès l'allumage, avant Linux. Notre propre programme UEFI,
 * sans aucune bibliothèque. Il dessine, puis rend la main au chargeur (GRUB, invisible), qui
 * démarre le système ; si ce programme échoue, le démarrage continue sans lui. GPL-3.0.
 *
 * Options : « live » (clé ou ISO) joue toujours la version longue. Une touche passe l'animation.
 *
 * Si Windows est sur la machine, on propose ensuite Pontis OS ou Windows (flèches et Entrée). Pour
 * Windows on demande au micrologiciel de le lancer au prochain démarrage (BootNext) puis on redémarre :
 * Windows démarre alors exactement comme sans Pontis. */
#include <efi.h>
#include <stdint.h>
#include <stddef.h>

#define PONTIS_UEFI
static EFI_BOOT_SERVICES *BS;
int _fltused = 1;

/* --- le minimum de bibliothèque --------------------------------------------------------- */
void *memset(void *d, int v, size_t n) { volatile uint8_t *o = d; while (n--) *o++ = v; return d; }
void *memcpy(void *d, const void *s, size_t n) { uint8_t *o = d; const volatile uint8_t *i = s; while (n--) *o++ = *i++; return d; }
static void *p_malloc(size_t n) { void *p = 0; BS->AllocatePool(EfiLoaderData, n, &p); return p; }
static void *p_calloc(size_t n, size_t t) { void *p = p_malloc(n*t); if (p) BS->SetMem(p, n*t, 0); return p; }
static void p_free(void *p) { if (p) BS->FreePool(p); }
#define malloc p_malloc
#define calloc p_calloc
#define free p_free
#define memset(d, v, n) (BS->SetMem((d), (n), (v)), (d))

#define M_PI 3.14159265358979323846
#define sqrtf __builtin_sqrtf
static float p_fminf(float a, float b) { return a < b ? a : b; }
static float p_fmaxf(float a, float b) { return a > b ? a : b; }
static float p_sinf(float x) {
    float k = x*0.15915494f; k = (float)(int)(k + (k < 0 ? -.5f : .5f));
    x -= k*6.2831853f;
    if (x > 1.5707963f) x = 3.1415927f - x; else if (x < -1.5707963f) x = -3.1415927f - x;
    float c = x*x;
    return x*(1 + c*(-1.6666667e-1f + c*(8.3333310e-3f + c*(-1.9840874e-4f + c*2.7525562e-6f))));
}
static float p_expf(float x) {
    if (x < -87) return 0;
    if (x > 87) x = 87;
    float k = x*1.4426950f; int n = (int)(k + (k < 0 ? -.5f : .5f));
    float r = x - n*0.69314718f;
    union { uint32_t u; float f; } d = { (uint32_t)(n+127) << 23 };
    return d.f*(1 + r*(1 + r*(.5f + r*(.16666667f + r*(.041666667f + r*(.0083333333f + r*.0013888889f))))));
}
static float p_logf(float x) {
    union { float f; uint32_t u; } d = { x };
    int e = (int)(d.u >> 23) - 127; d.u = (d.u & 0x7fffff) | 0x3f800000;
    if (d.f > 1.4142136f) { d.f *= .5f; e++; }
    float t = (d.f-1)/(d.f+1), c = t*t;
    return e*0.69314718f + 2*t*(1 + c*(.33333333f + c*(.2f + c*.14285714f)));
}
#define fminf p_fminf
#define fmaxf p_fmaxf
#define sinf p_sinf
#define cosf(x) p_sinf((x) + 1.5707963f)
#define expf p_expf
#define powf(a, b) ((a) <= 0 ? 0.f : p_expf((b)*p_logf(a)))
#define hypotf(a, b) sqrtf((a)*(a) + (b)*(b))

/* un seul cœur avant Linux : les « fils » du moteur s'exécutent l'un après l'autre */
typedef int pthread_t;
#define pthread_create(t, a, f, x) ((void)(t), (f)(x))
#define pthread_join(t, r) ((void)(t))
#define sysconf(x) 1

#include "pontis-demarrage.c"

/* les grains sont dans le programme lui-même */
__asm__(".section .rdata,\"dr\"\n.balign 16\n.globl grains_data\ngrains_data:\n.incbin \"" GRAINS "\"\n.text\n");
extern const unsigned char grains_data[];
__asm__(".section .rdata,\"dr\"\n.balign 16\n.globl choix_data\nchoix_data:\n.incbin \"" CHOIX "\"\n.text\n");
extern const unsigned char choix_data[];

/* --- le programme ------------------------------------------------------------------------ */
static uint64_t horloge(void) {
#ifdef __aarch64__
    uint64_t v; __asm__ volatile("isb; mrs %0, cntvct_el0" : "=r"(v)); return v;
#else
    return __builtin_ia32_rdtsc();
#endif
}

static uint64_t frequence(void) {
#ifdef __aarch64__
    uint64_t v; __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(v)); return v;
#else
    uint64_t a = horloge(); BS->Stall(50000); return (horloge() - a)*20;
#endif
}

static EFI_GUID PONTIS = {0x70a7b1e5, 0x0b07, 0x4c6e, {0x9b, 0x3a, 0x50, 0x6f, 0x6e, 0x74, 0x69, 0x73}};

static int option(EFI_LOADED_IMAGE *moi, const CHAR16 *mot) {
    const CHAR16 *o = moi->LoadOptions;
    for (UINTN i = 0; o && i + 4 <= moi->LoadOptionsSize/2; i++)
        if (o[i] == mot[0] && o[i+1] == mot[1] && o[i+2] == mot[2] && o[i+3] == mot[3]) return 1;
    return 0;
}

/* --- Windows à côté ----------------------------------------------------------------------- */
#define CHOIX_L 400
#define CHOIX_H 510
#define CHOIX_LIGNE 30
static EFI_GUID GLOBALE = {0x8be4df61, 0x93ca, 0x11d2, {0xaa, 0x0d, 0x00, 0xe0, 0x98, 0x03, 0x2b, 0x8c}};

/* le numéro de l'entrée de démarrage « Windows Boot Manager », ou -1 */
static int entree_windows(EFI_RUNTIME_SERVICES *rt) {
    static UINT16 ordre[128];
    static UINT8 entree[4096];
    static const CHAR16 cherche[] = L"Windows Boot Manager";
    UINTN t = sizeof ordre;
    if (EFI_ERROR(rt->GetVariable(L"BootOrder", &GLOBALE, 0, &t, ordre))) return -1;
    for (UINTN i = 0; i < t/2; i++) {
        CHAR16 nom[] = L"Boot0000";
        for (int c = 0; c < 4; c++) nom[4+c] = L"0123456789ABCDEF"[(ordre[i] >> (12 - 4*c)) & 15];
        UINTN n = sizeof entree;
        if (EFI_ERROR(rt->GetVariable(nom, &GLOBALE, 0, &n, entree)) || n < 6 + sizeof cherche) continue;
        const CHAR16 *d = (const CHAR16 *)(entree + 6);      /* après les attributs et la longueur du chemin */
        UINTN j = 0;
        while (cherche[j] && d[j] == cherche[j]) j++;
        if (!cherche[j]) return ordre[i];
    }
    return -1;
}

static void coller(EFI_GRAPHICS_OUTPUT_PROTOCOL *gop, const unsigned char *image, int x, int y, int l, int h) {
    gop->Blt(gop, (EFI_GRAPHICS_OUTPUT_BLT_PIXEL *)image, EfiBltBufferToVideo, 0, 0, x, y, l, h, 0);
}

/* 0 : Pontis OS, 1 : Windows. Sans touche pendant 8 secondes : Pontis OS. */
static int choisir(EFI_SYSTEM_TABLE *st, EFI_GRAPHICS_OUTPUT_PROTOCOL *gop, int L, int H) {
    if (L < CHOIX_L || H < CHOIX_H) return 0;
    const unsigned char *ecrans = choix_data, *lignes = choix_data + 2*CHOIX_L*CHOIX_H*4;
    EFI_GRAPHICS_OUTPUT_BLT_PIXEL noir = {0, 0, 0, 0};
    gop->Blt(gop, &noir, EfiBltVideoFill, 0, 0, 0, 0, L, H, 0);
    int x = (L - CHOIX_L)/2, y = (H - CHOIX_H)/2 + (H >= CHOIX_H + 70 ? 35 : 0);
    int choisi = 0, reste = 80, attend = 1, redessine = 1;
    st->ConIn->Reset(st->ConIn, FALSE);
    for (;;) {
        if (redessine) coller(gop, ecrans + (size_t)choisi*CHOIX_L*CHOIX_H*4, x, y, CHOIX_L, CHOIX_H);
        if (attend && (redessine || reste % 10 == 0))
            coller(gop, lignes + (size_t)(8 - (reste + 9)/10)*CHOIX_L*CHOIX_LIGNE*4, x, y + 465, CHOIX_L, CHOIX_LIGNE);
        redessine = 0;
        EFI_INPUT_KEY k;
        if (!EFI_ERROR(st->ConIn->ReadKeyStroke(st->ConIn, &k))) {
            if (k.UnicodeChar == 13) return choisi;
            if (k.ScanCode == 1 || k.ScanCode == 2) choisi = k.ScanCode == 2;     /* haut, bas */
            attend = 0; redessine = 1;               /* la personne est là : on attend son choix */
            continue;
        }
        BS->Stall(100000);
        if (attend && --reste <= 0) return choisi;
    }
}

EFI_STATUS EFIAPI efi_main(EFI_HANDLE image_efi, EFI_SYSTEM_TABLE *st) {
    BS = st->BootServices;
    EFI_GUID gop_guid = EFI_GRAPHICS_OUTPUT_PROTOCOL_GUID, moi_guid = EFI_LOADED_IMAGE_PROTOCOL_GUID;
    EFI_GRAPHICS_OUTPUT_PROTOCOL *gop = 0;
    EFI_LOADED_IMAGE *moi = 0;
    if (EFI_ERROR(BS->LocateProtocol(&gop_guid, 0, (void **)&gop))) return EFI_SUCCESS;
    BS->HandleProtocol(image_efi, &moi_guid, (void **)&moi);
    int live = moi && option(moi, L"live");

    UINT8 vu = 0; UINTN taille = 1;
    int courte = !live && !EFI_ERROR(st->RuntimeServices->GetVariable(L"PontisVu", &PONTIS, 0, &taille, &vu));
    float vitesse = courte ? 1.2f : 1;            /* 10 ou 12 secondes */

    int L = gop->Mode->Info->HorizontalResolution, H = gop->Mode->Info->VerticalResolution;
    int reduit = L > 1440 ? 2 : 1, l = L/reduit, h = H/reduit;     /* grand écran : dessin à moitié */
    grain = (Grain *)grains_data;
    for (int i = 0; i <= 4096; i++) lut[i] = 1 - expf(-1.5f*i/512);
    Image *im = creer(l, h);
    uint32_t *px = malloc((size_t)l*h*4), *grand = reduit > 1 ? p_calloc((size_t)L*H, 4) : 0;
    if (!im || !px || (reduit > 1 && !grand)) return EFI_SUCCESS;

    st->ConOut->EnableCursor(st->ConOut, FALSE);
    st->ConOut->ClearScreen(st->ConOut);
    uint64_t hz = frequence(), debut = horloge();
    for (;;) {
        float passe = (float)(horloge() - debut)/(float)hz, fin = DUREE/vitesse;
        image(im, fminf(passe, fin)*vitesse, vitesse, px, l);
        uint32_t *sortie = px;
        if (reduit > 1) {
            for (int y = 0; y < h*2; y++)
                for (int x = 0; x < l*2; x++) grand[(size_t)y*L+x] = px[(size_t)(y/2)*l + x/2];
            sortie = grand;
        }
        gop->Blt(gop, (EFI_GRAPHICS_OUTPUT_BLT_PIXEL *)sortie, EfiBltBufferToVideo, 0, 0, 0, 0, L, H, 0);
        EFI_INPUT_KEY k;
        if (passe >= fin || !EFI_ERROR(st->ConIn->ReadKeyStroke(st->ConIn, &k))) break;
    }
    UINT32 garder = EFI_VARIABLE_BOOTSERVICE_ACCESS | EFI_VARIABLE_RUNTIME_ACCESS;
    vu = 1;
    if (!live) st->RuntimeServices->SetVariable(L"PontisVu", &PONTIS, garder | EFI_VARIABLE_NON_VOLATILE, 1, &vu);
    /* jusqu'à l'extinction seulement : dit à Linux de ne pas rejouer l'animation */
    st->RuntimeServices->SetVariable(L"PontisJoue", &PONTIS, garder, 1, &vu);

    int windows = live ? -1 : entree_windows(st->RuntimeServices);
    if (windows >= 0 && choisir(st, gop, L, H)) {
        UINT16 suivant = (UINT16)windows;
        if (!EFI_ERROR(st->RuntimeServices->SetVariable(L"BootNext", &GLOBALE, garder | EFI_VARIABLE_NON_VOLATILE,
                                                        sizeof suivant, &suivant)))
            st->RuntimeServices->ResetSystem(EfiResetCold, EFI_SUCCESS, 0, 0);
    }
    if (windows >= 0) st->ConOut->ClearScreen(st->ConOut);
    return EFI_SUCCESS;
}
