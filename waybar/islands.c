/* Waybar plugin (GTK module): only the islands catch the mouse.
 *
 * Waybar's window is as wide as the screen, so the transparent gaps between the islands
 * would block clicks on the windows below. This module, loaded into Waybar with GTK_MODULES
 * (see hypr/scripts/waybar-autohide.sh, which also compiles it), sets the window's
 * "input region" to the islands only: a click anywhere else goes through to what is below.
 * The region is recomputed whenever the bar redraws (a module appears, a title gets longer…).
 *
 * Islands = each visible module, i.e. each child of the boxes with the CSS class
 * modules-left, modules-center or modules-right. Windows without such boxes are untouched.
 */
#include <gtk/gtk.h>

static void add_islands(GtkWidget *widget, GtkWidget *top, cairo_region_t *region, gboolean *found);

static void add_child(GtkWidget *child, gpointer data)
{
    gpointer *args = data;
    add_islands(child, args[0], args[1], args[2]);
}

static void add_islands(GtkWidget *widget, GtkWidget *top, cairo_region_t *region, gboolean *found)
{
    GtkStyleContext *style = gtk_widget_get_style_context(widget);
    if (gtk_style_context_has_class(style, "modules-left") ||
        gtk_style_context_has_class(style, "modules-center") ||
        gtk_style_context_has_class(style, "modules-right")) {
        *found = TRUE;
        GList *children = gtk_container_get_children(GTK_CONTAINER(widget));
        for (GList *l = children; l; l = l->next) {
            GtkWidget *module = l->data;
            GtkAllocation a;
            int x, y;
            if (!gtk_widget_get_mapped(module)) continue;          /* hidden module: no island */
            gtk_widget_get_allocation(module, &a);
            if (a.width <= 1 || a.height <= 1) continue;
            if (!gtk_widget_translate_coordinates(module, top, 0, 0, &x, &y)) continue;
            cairo_rectangle_int_t r = { x, y, a.width, a.height };
            cairo_region_union_rectangle(region, &r);
        }
        g_list_free(children);
        return;
    }
    if (GTK_IS_CONTAINER(widget)) {
        gpointer args[3] = { top, region, found };
        gtk_container_forall(GTK_CONTAINER(widget), add_child, args);
    }
}

/* after each redraw: compare with the last region, update it if it changed */
static gboolean on_draw(GtkWidget *top, cairo_t *cr, gpointer data)
{
    GdkWindow *gdk = gtk_widget_get_window(top);
    if (!gdk) return FALSE;
    cairo_region_t *region = cairo_region_create();
    gboolean found = FALSE;
    add_islands(top, top, region, &found);
    cairo_region_t *last = g_object_get_data(G_OBJECT(top), "islands-region");
    if (found && (!last || !cairo_region_equal(last, region))) {
        gdk_window_input_shape_combine_region(gdk, region, 0, 0);
        g_object_set_data_full(G_OBJECT(top), "islands-region", cairo_region_copy(region),
                               (GDestroyNotify)cairo_region_destroy);
    }
    cairo_region_destroy(region);
    return FALSE;
}

static void forget(GtkWidget *top, gpointer data)
{
    g_object_set_data(G_OBJECT(top), "islands-region", NULL);
}

/* every new toplevel window gets the draw hook */
static gboolean on_map(GSignalInvocationHint *hint, guint n, const GValue *values, gpointer data)
{
    GtkWidget *w = g_value_get_object(&values[0]);
    if (GTK_IS_WINDOW(w) && gtk_widget_is_toplevel(w) &&
        gtk_window_get_window_type(GTK_WINDOW(w)) == GTK_WINDOW_TOPLEVEL &&
        !g_object_get_data(G_OBJECT(w), "islands-hooked")) {
        g_object_set_data(G_OBJECT(w), "islands-hooked", GINT_TO_POINTER(1));
        g_signal_connect_after(w, "draw", G_CALLBACK(on_draw), NULL);
        /* hidden: GTK forgets the region; forget ours too so the next show sets it again */
        g_signal_connect(w, "unmap", G_CALLBACK(forget), NULL);
        gtk_widget_queue_draw(w);
    }
    return TRUE;
}

G_MODULE_EXPORT void gtk_module_init(gint *argc, gchar ***argv)
{
    g_type_class_ref(GTK_TYPE_WIDGET);              /* the "map" signal exists once the class is loaded */
    g_signal_add_emission_hook(g_signal_lookup("map", GTK_TYPE_WIDGET), 0, on_map, NULL, NULL);
}
