#ifndef SMOOTH_STUB_CAIRO_H
#define SMOOTH_STUB_CAIRO_H
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
typedef int cairo_status_t;
#define CAIRO_FONT_WEIGHT_NORMAL 0
#define CAIRO_FONT_WEIGHT_BOLD 1
#define CAIRO_FORMAT_ARGB32 0
#define CAIRO_FORMAT_RGB24 1
#define CAIRO_FORMAT_A8 2
#define CAIRO_FORMAT_A1 3
#define CAIRO_FORMAT_RGB16_565 4
#define CAIRO_FORMAT_RGB30 5
#define CAIRO_LINE_CAP_BUTT 0
#define CAIRO_LINE_CAP_ROUND 1
#define CAIRO_LINE_CAP_SQUARE 2
#define CAIRO_LINE_JOIN_MITER 0
#define CAIRO_LINE_JOIN_ROUND 1
#define CAIRO_LINE_JOIN_BEVEL 2
#define CAIRO_OPERATOR_OVER 2
#define CAIRO_OPERATOR_SOURCE 1
#define CAIRO_OPERATOR_CLEAR 0
#define CAIRO_ANTIALIAS_DEFAULT 0
#define CAIRO_ANTIALIAS_SUBPIXEL 3
#define CAIRO_ANTIALIAS_GRAY 2
#define CAIRO_HINT_STYLE_DEFAULT 0
#define CAIRO_HINT_STYLE_NONE 1
#define CAIRO_HINT_STYLE_SLIGHT 2
#define CAIRO_HINT_STYLE_MEDIUM 3
#define CAIRO_HINT_STYLE_FULL 4
#define CAIRO_SUBPIXEL_ORDER_DEFAULT 0
#define CAIRO_SUBPIXEL_ORDER_RGB 1
#define CAIRO_HINT_METRICS_DEFAULT 0
#define CAIRO_HINT_METRICS_OFF 1
#define CAIRO_HINT_METRICS_ON 2

typedef struct _cairo_surface cairo_surface_t;
typedef struct _cairo_t cairo_t;
typedef struct _cairo_font_options cairo_font_options_t;
typedef struct _cairo_pattern cairo_pattern_t;
typedef struct _cairo_matrix cairo_matrix_t;
typedef struct _cairo_scaled_font cairo_scaled_font_t;
static inline cairo_surface_t *cairo_image_surface_create(int f,int w,int h){(void)f;(void)w;(void)h;return NULL;}
static inline cairo_surface_t *cairo_image_surface_create_for_data(unsigned char *d,int f,int w,int h,int s){(void)d;(void)f;(void)w;(void)h;(void)s;return NULL;}
static inline cairo_t *cairo_create(cairo_surface_t *s){(void)s;return NULL;}
static inline void cairo_destroy(cairo_t *c){(void)c;}
static inline void cairo_surface_destroy(cairo_surface_t *s){(void)s;}
static inline void cairo_paint(cairo_t *c){(void)c;}
static inline void cairo_set_source_rgb(cairo_t *c,double r,double g,double b){(void)c;(void)r;(void)g;(void)b;}
static inline void cairo_set_source_rgba(cairo_t *c,double r,double g,double b,double a){(void)c;(void)r;(void)g;(void)b;(void)a;}
static inline void cairo_set_source_surface(cairo_t *c,cairo_surface_t *s,double x,double y){(void)c;(void)s;(void)x;(void)y;}
static inline void cairo_rectangle(cairo_t *c,double x,double y,double w,double h){(void)c;(void)x;(void)y;(void)w;(void)h;}
static inline void cairo_arc(cairo_t *c,double x,double y,double r,double a,double b){(void)c;(void)x;(void)y;(void)r;(void)a;(void)b;}
static inline void cairo_new_sub_path(cairo_t *c){(void)c;}
static inline void cairo_close_path(cairo_t *c){(void)c;}
static inline void cairo_fill(cairo_t *c){(void)c;}
static inline void cairo_stroke(cairo_t *c){(void)c;}
static inline void cairo_stroke_preserve(cairo_t *c){(void)c;}
static inline void cairo_fill_preserve(cairo_t *c){(void)c;}
static inline void cairo_move_to(cairo_t *c,double x,double y){(void)c;(void)x;(void)y;}
static inline void cairo_line_to(cairo_t *c,double x,double y){(void)c;(void)x;(void)y;}
static inline void cairo_set_line_width(cairo_t *c,double w){(void)c;(void)w;}
static inline void cairo_set_line_cap(cairo_t *c,int cap){(void)c;(void)cap;}
static inline void cairo_set_operator(cairo_t *c,int op){(void)c;(void)op;}
static inline void cairo_set_antialias(cairo_t *c,int a){(void)c;(void)a;}
static inline void cairo_clip(cairo_t *c){(void)c;}
static inline void cairo_save(cairo_t *c){(void)c;}
static inline void cairo_restore(cairo_t *c){(void)c;}
static inline void cairo_scale(cairo_t *c,double x,double y){(void)c;(void)x;(void)y;}
static inline void cairo_translate(cairo_t *c,double x,double y){(void)c;(void)x;(void)y;}
static inline void cairo_rotate(cairo_t *c,double a){(void)c;(void)a;}
static inline void cairo_show_text(cairo_t *c,const char *t){(void)c;(void)t;}
static inline void cairo_surface_flush(cairo_surface_t *s){(void)s;}
static inline void cairo_surface_mark_dirty(cairo_surface_t *s){(void)s;}
static inline unsigned char *cairo_image_surface_get_data(cairo_surface_t *s){(void)s;return NULL;}
static inline int cairo_image_surface_get_stride(cairo_surface_t *s){(void)s;return 0;}
static inline void cairo_surface_write_to_png(cairo_surface_t *s,const char *p){(void)s;(void)p;}
static inline const char *cairo_status_to_string(int s){(void)s;return "";}
static inline cairo_surface_t *cairo_surface_reference(cairo_surface_t *s){return s;}
static inline cairo_t *cairo_reference(cairo_t *c){return c;}
static inline void cairo_set_font_options(cairo_t *c,const cairo_font_options_t *o){(void)c;(void)o;}
static inline cairo_font_options_t *cairo_font_options_create(void){return NULL;}
static inline void cairo_font_options_destroy(cairo_font_options_t *o){(void)o;}
static inline cairo_status_t cairo_font_options_status(cairo_font_options_t *o){(void)o;return 0;}
static inline void cairo_font_options_set_antialias(cairo_font_options_t *o,int a){(void)o;(void)a;}
static inline void cairo_font_options_set_hint_style(cairo_font_options_t *o,int a){(void)o;(void)a;}
static inline void cairo_font_options_set_subpixel_order(cairo_font_options_t *o,int a){(void)o;(void)a;}
static inline void cairo_font_options_set_hint_metrics(cairo_font_options_t *o,int a){(void)o;(void)a;}
static inline void cairo_set_source(cairo_t *c,cairo_pattern_t *p){(void)c;(void)p;}
static inline void cairo_pattern_destroy(cairo_pattern_t *p){(void)p;}
static inline void cairo_pattern_set_matrix(cairo_pattern_t *p,const cairo_matrix_t *m){(void)p;(void)m;}
static inline cairo_pattern_t *cairo_pattern_create_linear(double x0,double y0,double x1,double y1){(void)x0;(void)y0;(void)x1;(void)y1;return NULL;}
static inline void cairo_pattern_add_color_stop_rgba(cairo_pattern_t *p,double o,double r,double g,double b,double a){(void)p;(void)o;(void)r;(void)g;(void)b;(void)a;}
static inline void cairo_matrix_init_scale(cairo_matrix_t *m,double x,double y){(void)m;(void)x;(void)y;}
static inline void cairo_device_to_user(cairo_t *c,double *x,double *y){(void)c;(void)x;(void)y;}
static inline void cairo_user_to_device(cairo_t *c,double *x,double *y){(void)c;(void)x;(void)y;}
static inline void cairo_set_dash(cairo_t *c,const double *d,int n,double o){(void)c;(void)d;(void)n;(void)o;}
static inline void cairo_curve_to(cairo_t *c,double x1,double y1,double x2,double y2,double x3,double y3){(void)c;(void)x1;(void)y1;(void)x2;(void)y2;(void)x3;(void)y3;}
static inline void cairo_set_line_join(cairo_t *c,int j){(void)c;(void)j;}


static inline void cairo_set_font_size(cairo_t *c,double s){(void)c;(void)s;}
#endif
