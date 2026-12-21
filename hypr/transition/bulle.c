/* Transition de fond d'écran : le nouveau fond s'ouvre comme une bulle de savon,
 * par-dessus l'ancien (qui continue de bouger), depuis la position du curseur.
 *
 *   bulle IMAGE.rgba LARGEUR HAUTEUR R G B [ÉCRAN X Y]
 *
 * IMAGE.rgba : pixels bruts (magick … rgba:FICHIER). R G B : couleur du reflet (0-255).
 * ÉCRAN X Y : la bulle part de (X, Y) sur cet écran, en fraction de sa taille ; sinon du centre.
 *
 * Affiche « covered » quand le nouveau fond recouvre tout l'écran, puis attend que
 * l'entrée standard soit fermée (le vrai fond est alors en place) pour s'effacer.
 * Compilé par build.sh, lancé par scripts/wallpaper.sh.
 */
#define _GNU_SOURCE
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <math.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <wayland-client.h>
#include <wayland-egl.h>

#include "viewporter-client-protocol.h"
#include "wlr-layer-shell-unstable-v1-client-protocol.h"

#define REVEAL 1.3      /* durée de l'ouverture (s) */
#define FADE   0.35     /* durée de l'effacement final (s) */
#define WAIT   10.0     /* au plus, attente du vrai fond (s) */
#define MAXOUT 8

struct out {
    struct wl_output *wl;
    char name[64];
    int mode_w, mode_h, transform, scale;
    struct wl_surface *surf;
    struct zwlr_layer_surface_v1 *layer;
    struct wp_viewport *vp;
    struct wl_egl_window *ew;
    EGLSurface es;
    struct wl_callback *frame;
    double frame_asked;
    int w, h, bw, bh, ready, gone;
    float ox, oy;
};

static struct out outs[MAXOUT];
static int nout;
static struct wl_compositor *compositor;
static struct zwlr_layer_shell_v1 *shell;
static struct wp_viewporter *viewporter;
static EGLDisplay dpy;
static EGLConfig cfg;
static EGLContext ctx;
static GLuint prog, tex;
static int img_w, img_h, quit;
static unsigned char *pixels;
static float rim[3];
static double t0 = -1, covered_at = -1, fade_at = -1;

static double now(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* ── Dessin ───────────────────────────────────── */
static const char *VS =
    "attribute vec2 p; varying vec2 uv;\n"
    "void main() { uv = vec2(p.x, -p.y) * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }\n";

static const char *FS =
    "precision highp float;\n"
    "varying vec2 uv;\n"
    "uniform sampler2D img;\n"
    "uniform vec2 res, org;\n"
    "uniform float t, alpha, img_aspect;\n"
    "uniform vec3 rim;\n"
    "vec3 pick(vec2 q) {\n"                         /* image recadrée pour couvrir l'écran */
    "    vec2 c = q / res - 0.5;\n"
    "    float a = res.x / res.y;\n"
    "    if (a > img_aspect) c.y *= img_aspect / a; else c.x *= a / img_aspect;\n"
    "    return texture2D(img, clamp(c + 0.5, 0.0, 1.0)).rgb;\n"
    "}\n"
    "void main() {\n"
    "    vec2 pos = uv * res, o = org * res, dv = pos - o;\n"
    "    float d = length(dv);\n"
    "    float e = t < 0.5 ? 4.0 * t * t * t : 1.0 - pow(-2.0 * t + 2.0, 3.0) / 2.0;\n"
    "    float k = 1.0 - e;\n"
    "    float R = e * (length(max(o, res - o)) + 90.0);\n"
    "    float a = atan(dv.y, dv.x);\n"
    "    float wob = (sin(a * 5.0 + t * 7.0) * 7.0 + sin(a * 3.0 - t * 5.0) * 5.0) * min(1.0, R / 150.0) * k;\n"
    "    float edge = R + wob - d;\n"                  /* > 0 : dans la bulle */
    "    float mask = smoothstep(-1.0, 1.0, edge);\n"
    "    vec2 dir = d > 0.0 ? dv / d : vec2(0.0);\n"
    "    float lens = exp(-max(edge, 0.0) / 45.0) * k;\n"   /* bord bombé, comme une loupe */
    "    vec3 col = pick(o + dv * (1.0 - 0.06 * k) - dir * lens * 28.0);\n"
    "    float band = exp(-pow(edge / 5.0, 2.0)) * (1.0 - smoothstep(0.8, 1.0, e));\n"
    "    vec3 iri = 0.5 + 0.5 * cos(6.2832 * (vec3(0.0, 0.33, 0.67) + a / 3.1416 + t * 0.8));\n"
    "    vec3 ring = mix(rim, iri, 0.4) * band * 0.9;\n"    /* reflets irisés du film de savon */
    "    float shine = pow(max(dot(dir, vec2(-0.707)), 0.0), 6.0) * exp(-pow((edge - 16.0) / 9.0, 2.0)) * 0.5 * k;\n"
    "    float glow = exp(-max(-edge, 0.0) / 30.0) * (1.0 - mask) * 0.25 * k;\n"
    "    gl_FragColor = vec4(col * mask + ring + shine + rim * glow,\n"
    "                        clamp(mask + band * 0.9 + glow, 0.0, 1.0)) * alpha;\n"
    "}\n";

static GLuint shader(GLenum type, const char *src)
{
    GLuint s = glCreateShader(type);
    glShaderSource(s, 1, &src, NULL);
    glCompileShader(s);
    GLint ok;
    glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[2048];
        glGetShaderInfoLog(s, sizeof log, NULL, log);
        fprintf(stderr, "bulle : shader : %s\n", log);
        exit(1);
    }
    return s;
}

static void gl_setup(void)
{
    prog = glCreateProgram();
    glAttachShader(prog, shader(GL_VERTEX_SHADER, VS));
    glAttachShader(prog, shader(GL_FRAGMENT_SHADER, FS));
    glBindAttribLocation(prog, 0, "p");
    glLinkProgram(prog);
    glUseProgram(prog);

    static const float quad[] = { -1, -1, 1, -1, -1, 1, 1, 1 };
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, quad);
    glEnableVertexAttribArray(0);

    glGenTextures(1, &tex);
    glBindTexture(GL_TEXTURE_2D, tex);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img_w, img_h, 0, GL_RGBA, GL_UNSIGNED_BYTE, pixels);
    free(pixels);
    glUniform1f(glGetUniformLocation(prog, "img_aspect"), (float)img_w / img_h);
    glUniform3fv(glGetUniformLocation(prog, "rim"), 1, rim);
}

static const struct wl_callback_listener frame_listener;

static void draw(struct out *o)
{
    if (!o->ready || o->gone)
        return;
    double n = now();
    if (t0 < 0)
        t0 = n;
    float t = fminf((n - t0) / REVEAL, 1);
    float alpha = fade_at < 0 ? 1 : fmaxf(0, 1 - (n - fade_at) / FADE);

    eglMakeCurrent(dpy, o->es, o->es, ctx);
    glViewport(0, 0, o->bw, o->bh);
    glClearColor(0, 0, 0, 0);
    glClear(GL_COLOR_BUFFER_BIT);
    glUniform2f(glGetUniformLocation(prog, "res"), o->w, o->h);
    glUniform2f(glGetUniformLocation(prog, "org"), o->ox, o->oy);
    glUniform1f(glGetUniformLocation(prog, "t"), t);
    glUniform1f(glGetUniformLocation(prog, "alpha"), alpha);
    glDrawArrays(GL_TRIANGLE_STRIP, 0, 4);

    if (alpha <= 0)
        o->gone = 1;
    else if (t < 1 || fade_at >= 0) {           /* image suivante, au rythme de l'écran */
        o->frame = wl_surface_frame(o->surf);
        o->frame_asked = n;
        wl_callback_add_listener(o->frame, &frame_listener, o);
    }
    eglSwapBuffers(dpy, o->es);
}

static void frame_done(void *data, struct wl_callback *cb, uint32_t time)
{
    struct out *o = data;
    wl_callback_destroy(cb);
    o->frame = NULL;
    draw(o);
}
static const struct wl_callback_listener frame_listener = { frame_done };

/* ── Surfaces ─────────────────────────────────── */
static void layer_configure(void *data, struct zwlr_layer_surface_v1 *l, uint32_t serial, uint32_t w, uint32_t h)
{
    struct out *o = data;
    zwlr_layer_surface_v1_ack_configure(l, serial);
    o->w = w;
    o->h = h;
    /* tampon à la vraie définition de l'écran (mise à l'échelle 1.25 comprise) */
    o->bw = o->mode_w ? o->mode_w : (int)w * o->scale;
    o->bh = o->mode_h ? o->mode_h : (int)h * o->scale;
    if (o->transform & 1) {
        int x = o->bw; o->bw = o->bh; o->bh = x;
    }
    wp_viewport_set_destination(o->vp, w, h);
    if (!o->ew) {
        o->ew = wl_egl_window_create(o->surf, o->bw, o->bh);
        o->es = eglCreateWindowSurface(dpy, cfg, (EGLNativeWindowType)o->ew, NULL);
        eglMakeCurrent(dpy, o->es, o->es, ctx);
        eglSwapInterval(dpy, 0);
        if (!prog)
            gl_setup();
    } else
        wl_egl_window_resize(o->ew, o->bw, o->bh, 0, 0);
    o->ready = 1;
    if (!o->frame)
        draw(o);
}

static void layer_closed(void *data, struct zwlr_layer_surface_v1 *l) { quit = 1; }
static const struct zwlr_layer_surface_v1_listener layer_listener = { layer_configure, layer_closed };

static void out_geometry(void *data, struct wl_output *w, int32_t x, int32_t y, int32_t pw, int32_t ph,
                         int32_t sub, const char *make, const char *model, int32_t transform)
{
    ((struct out *)data)->transform = transform;
}
static void out_mode(void *data, struct wl_output *w, uint32_t flags, int32_t mw, int32_t mh, int32_t r)
{
    struct out *o = data;
    if (flags & WL_OUTPUT_MODE_CURRENT) {
        o->mode_w = mw;
        o->mode_h = mh;
    }
}
static void out_done(void *data, struct wl_output *w) {}
static void out_scale(void *data, struct wl_output *w, int32_t s) { ((struct out *)data)->scale = s; }
static void out_name(void *data, struct wl_output *w, const char *name)
{
    snprintf(((struct out *)data)->name, sizeof ((struct out *)data)->name, "%s", name);
}
static void out_desc(void *data, struct wl_output *w, const char *d) {}
static const struct wl_output_listener out_listener = { out_geometry, out_mode, out_done, out_scale, out_name, out_desc };

static void global(void *data, struct wl_registry *r, uint32_t id, const char *iface, uint32_t ver)
{
    if (!strcmp(iface, wl_compositor_interface.name))
        compositor = wl_registry_bind(r, id, &wl_compositor_interface, 4);
    else if (!strcmp(iface, zwlr_layer_shell_v1_interface.name))
        shell = wl_registry_bind(r, id, &zwlr_layer_shell_v1_interface, 1);
    else if (!strcmp(iface, wp_viewporter_interface.name))
        viewporter = wl_registry_bind(r, id, &wp_viewporter_interface, 1);
    else if (!strcmp(iface, wl_output_interface.name) && nout < MAXOUT && ver >= 4) {
        struct out *o = &outs[nout++];
        o->scale = 1;
        o->ox = o->oy = 0.5;
        o->wl = wl_registry_bind(r, id, &wl_output_interface, 4);
        wl_output_add_listener(o->wl, &out_listener, o);
    }
}
static void global_remove(void *data, struct wl_registry *r, uint32_t id) {}
static const struct wl_registry_listener reg_listener = { global, global_remove };

int main(int argc, char **argv)
{
    if (argc != 7 && argc != 10) {
        fprintf(stderr, "usage : bulle IMAGE.rgba LARGEUR HAUTEUR R G B [ÉCRAN X Y]\n");
        return 2;
    }
    img_w = atoi(argv[2]);
    img_h = atoi(argv[3]);
    for (int i = 0; i < 3; i++)
        rim[i] = atoi(argv[4 + i]) / 255.0f;
    size_t size = (size_t)img_w * img_h * 4;
    FILE *f = fopen(argv[1], "rb");
    pixels = malloc(size);
    if (img_w <= 0 || img_h <= 0 || !f || !pixels || fread(pixels, 1, size, f) != size) {
        fprintf(stderr, "bulle : image illisible\n");
        return 1;
    }
    fclose(f);

    struct wl_display *display = wl_display_connect(NULL);
    if (!display)
        return 1;
    struct wl_registry *reg = wl_display_get_registry(display);
    wl_registry_add_listener(reg, &reg_listener, NULL);
    wl_display_roundtrip(display);
    wl_display_roundtrip(display);              /* noms et définitions des écrans */
    if (!compositor || !shell || !viewporter || !nout) {
        fprintf(stderr, "bulle : protocoles Wayland manquants\n");
        return 1;
    }

    dpy = eglGetDisplay((EGLNativeDisplayType)display);
    eglInitialize(dpy, NULL, NULL);
    eglBindAPI(EGL_OPENGL_ES_API);
    const EGLint cattr[] = { EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
                             EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE };
    EGLint n;
    const EGLint xattr[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
    if (!eglChooseConfig(dpy, cattr, &cfg, 1, &n) || n < 1 ||
        !(ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, xattr))) {
        fprintf(stderr, "bulle : OpenGL indisponible\n");
        return 1;
    }

    struct wl_region *empty = wl_compositor_create_region(compositor);
    for (int i = 0; i < nout; i++) {
        struct out *o = &outs[i];
        if (argc == 10 && !strcmp(o->name, argv[7])) {
            o->ox = atof(argv[8]);
            o->oy = atof(argv[9]);
        }
        o->surf = wl_compositor_create_surface(compositor);
        wl_surface_set_input_region(o->surf, empty);     /* les clics passent au travers */
        o->vp = wp_viewporter_get_viewport(viewporter, o->surf);
        /* couche « bottom » : au-dessus du fond actuel, sous les fenêtres */
        o->layer = zwlr_layer_shell_v1_get_layer_surface(shell, o->surf, o->wl,
                                                         ZWLR_LAYER_SHELL_V1_LAYER_BOTTOM, "rice-transition");
        zwlr_layer_surface_v1_set_anchor(o->layer, 15);
        zwlr_layer_surface_v1_set_exclusive_zone(o->layer, -1);
        zwlr_layer_surface_v1_add_listener(o->layer, &layer_listener, o);
        wl_surface_commit(o->surf);
    }
    wl_region_destroy(empty);

    struct pollfd fds[2] = { { wl_display_get_fd(display), POLLIN }, { 0, POLLIN } };
    double start = now();
    while (!quit) {
        while (wl_display_prepare_read(display))
            wl_display_dispatch_pending(display);
        wl_display_flush(display);
        if (poll(fds, 2, 16) > 0 && (fds[0].revents & POLLIN))
            wl_display_read_events(display);
        else
            wl_display_cancel_read(display);
        if (fds[0].revents & (POLLERR | POLLHUP))
            return 1;
        wl_display_dispatch_pending(display);

        double t = now();
        if (fds[1].fd >= 0 && fds[1].revents) {    /* entrée fermée : le vrai fond est là */
            char buf[64];
            if (read(0, buf, sizeof buf) <= 0)
                fds[1].fd = -1;
        }
        if (fade_at < 0 && covered_at >= 0 && (fds[1].fd < 0 || t - covered_at > WAIT))
            fade_at = t;

        int all_covered = 1, all_gone = 1;
        for (int i = 0; i < nout; i++) {
            struct out *o = &outs[i];
            /* écran caché (plein écran…) : Hyprland n'envoie plus d'images, on dessine quand même */
            if (o->ready && !o->gone && (o->frame ? t - o->frame_asked > 0.1 : fade_at >= 0)) {
                if (o->frame)
                    wl_callback_destroy(o->frame);
                o->frame = NULL;
                draw(o);
            }
            all_gone &= o->gone;
        }
        all_covered = t0 >= 0 && t - t0 >= REVEAL;
        if (covered_at < 0 && (all_covered || t - start > REVEAL + 2)) {
            covered_at = t;
            puts("covered");
            fflush(stdout);
        }
        if (all_gone || (fade_at >= 0 && t - fade_at > FADE + 1) || t - start > 30)
            break;
    }
    return 0;
}
