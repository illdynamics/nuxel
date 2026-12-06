/* Bounded GTK/Wayland workload, independent of WebKit and Nuxel Home.
 * Render callback counts are application frames, never display completions.
 * Build: cc -O2 nuxel-gtk-animation.c $(pkg-config --cflags --libs gtk+-3.0 epoxy)
 */
#include <gtk/gtk.h>
#include <epoxy/gl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

static guint64 frames;
static gint64 started;
static guint duration = 65;

static void rect(int x, int y, int w, int h, float r, float g, float b) {
    glScissor(x, y, w, h);
    glClearColor(r, g, b, 1);
    glClear(GL_COLOR_BUFFER_BIT);
}
static gboolean render(GtkGLArea *area, GdkGLContext *context, gpointer data) {
    (void)context; (void)data;
    if (gtk_gl_area_get_error(area)) return FALSE;
    int scale = gtk_widget_get_scale_factor(GTK_WIDGET(area));
    int w = gtk_widget_get_allocated_width(GTK_WIDGET(area)) * scale;
    int h = gtk_widget_get_allocated_height(GTK_WIDGET(area)) * scale;
    if (!frames) {
        printf("GL_RENDERER=%s GL_VERSION=%s width=%d height=%d\n",
            glGetString(GL_RENDERER), glGetString(GL_VERSION), w, h);
        fflush(stdout);
    }
    glEnable(GL_SCISSOR_TEST);
    rect(0, 0, w, h, 0, 0, 0);
    rect(0, h/2, w/3, h/2, 1, 0, 0);
    rect(w/3, h/2, w/3, h/2, 0, 1, 0);
    rect(2*w/3, h/2, w-2*w/3, h/2, 0, 0, 1);
    for (int x = 0; x < w; x += 16)
        rect(x, 0, 16, h/3, (float)x/w, 1-(float)x/w, 1);
    rect((frames*7) % (w > 64 ? w-64 : 1), h/3, 64, h/6, 1, 1, 1);
    /* A binary frame counter ensures visibly distinct contents every frame. */
    for (int i = 0; i < 16; i++)
        rect(i*w/16, h/2-24, w/16, 24, (frames>>i)&1, (frames>>i)&1, 0);
    glDisable(GL_SCISSOR_TEST);
    frames++;
    return TRUE;
}
static gboolean tick(GtkWidget *widget, GdkFrameClock *clock, gpointer data) {
    (void)clock; (void)data;
    gtk_gl_area_queue_render(GTK_GL_AREA(widget));
    return G_SOURCE_CONTINUE;
}
static gboolean finish(gpointer data) {
    (void)data;
    double seconds = (g_get_monotonic_time()-started)/1000000.0;
    printf("APPLICATION rendered=%"PRIu64" seconds=%.3f rate=%.3f\n", frames, seconds, frames/seconds);
    fflush(stdout);
    gtk_main_quit();
    return G_SOURCE_REMOVE;
}
int main(int argc, char **argv) {
    if (argc > 1) duration = (guint)strtoul(argv[1], NULL, 10);
    if (!duration || duration > 3600) return 2;
    gtk_init(&argc, &argv);
    GtkWidget *window = gtk_window_new(GTK_WINDOW_TOPLEVEL);
    GtkWidget *area = gtk_gl_area_new();
    gtk_gl_area_set_use_es(GTK_GL_AREA(area), TRUE);
    gtk_gl_area_set_required_version(GTK_GL_AREA(area), 3, 0);
    gtk_window_set_title(GTK_WINDOW(window), "Nuxel GPU animation qualification");
    gtk_container_add(GTK_CONTAINER(window), area);
    g_signal_connect(area, "render", G_CALLBACK(render), NULL);
    g_signal_connect(window, "destroy", G_CALLBACK(gtk_main_quit), NULL);
    gtk_widget_add_tick_callback(area, tick, NULL, NULL);
    gtk_window_fullscreen(GTK_WINDOW(window));
    gtk_widget_show_all(window);
    started = g_get_monotonic_time();
    g_timeout_add_seconds(duration, finish, NULL);
    gtk_main();
    return frames ? 0 : 1;
}
