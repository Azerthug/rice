/* Squeekboard réserve sa place à l'écran et repousse les fenêtres, sans option pour l'éviter.
 * Ce module, chargé par lui seul (LD_PRELOAD, voir osk.sh), remplace la zone réservée par 0 :
 * le clavier se superpose alors aux fenêtres. Toutes les autres requêtes passent telles quelles.
 */
#include <stdarg.h>
#include <stdint.h>
#include <string.h>
#include <wayland-client-core.h>

#define SET_EXCLUSIVE_ZONE 2    /* zwlr_layer_surface_v1.set_exclusive_zone */

struct wl_proxy *wl_proxy_marshal_flags(struct wl_proxy *proxy, uint32_t opcode,
                                        const struct wl_interface *interface,
                                        uint32_t version, uint32_t flags, ...)
{
    const struct wl_interface *self = *(const struct wl_interface **)proxy;
    union wl_argument args[20];
    int n = 0;
    va_list ap;

    va_start(ap, flags);
    for (const char *s = self->methods[opcode].signature; *s && n < 20; s++) {
        switch (*s) {
        case 'i': args[n++].i = va_arg(ap, int32_t); break;
        case 'u': args[n++].u = va_arg(ap, uint32_t); break;
        case 'f': args[n++].f = va_arg(ap, wl_fixed_t); break;
        case 's': args[n++].s = va_arg(ap, const char *); break;
        case 'o': args[n++].o = va_arg(ap, struct wl_object *); break;
        case 'n': args[n++].o = va_arg(ap, struct wl_object *); break;
        case 'a': args[n++].a = va_arg(ap, struct wl_array *); break;
        case 'h': args[n++].h = va_arg(ap, int32_t); break;
        }                       /* chiffres et '?' : version et « peut être nul » */
    }
    va_end(ap);

    if (opcode == SET_EXCLUSIVE_ZONE && !strcmp(self->name, "zwlr_layer_surface_v1"))
        args[0].i = 0;

    return wl_proxy_marshal_array_flags(proxy, opcode, interface, version, flags, args);
}
