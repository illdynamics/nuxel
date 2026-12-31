#ifndef SMOOTH_STUB_PANGO_H
#define SMOOTH_STUB_PANGO_H
#include <cairo.h>
#include <stdint.h>
typedef struct _PangoLayout PangoLayout;
typedef struct _PangoFontDescription PangoFontDescription;
typedef struct _PangoContext PangoContext;
typedef struct _PangoFont PangoFont;
typedef int gboolean; typedef int pango_language_t; typedef PangoContext pango_context_t; typedef PangoFontDescription pango_font_description_t; typedef PangoLayout pango_layout_t; typedef struct _pango_font pango_font_t; typedef struct _pango_attr_list pango_attr_list_t; typedef struct _pango_attribute pango_attribute_t; typedef struct _pango_attr_iterator pango_attr_iterator_t; typedef struct _pango_matrix pango_matrix_t;
#define TRUE 1
#define FALSE 0
#define PANGO_SCALE 1024
#define PANGO_WEIGHT_NORMAL 400
#define PANGO_WEIGHT_SEMIBOLD 600
#define PANGO_WEIGHT_BOLD 700
#define PANGO_ELLIPSIZE_NONE 0
#define PANGO_ELLIPSIZE_END 3
#define PANGO_ALIGN_LEFT 0
#define PANGO_WRAP_WORD_CHAR 2
#define PANGO_ATTR_FOREGROUND 7
#define PANGO_ATTR_FOREGROUND_ALPHA 22
#define PANGO_ATTR_WEIGHT 12
#define PANGO_ATTR_SIZE 10
#define PANGO_ATTR_STYLE 6
#define PANGO_ATTR_FAMILY 1
struct PangoRectangle { int x,y,width,height; };
struct PangoFontMetrics { int ascent,descent,height,approximate_char_width; };
static inline pango_font_description_t *pango_font_description_from_string(const char *s){(void)s;return NULL;}
static inline void pango_font_description_free(pango_font_description_t *d){(void)d;}
static inline pango_font_description_t *pango_font_description_copy(const pango_font_description_t *d){(void)d;return NULL;}
static inline void pango_font_description_set_weight(pango_font_description_t *d,int w){(void)d;(void)w;}
static inline int pango_font_description_get_weight(const pango_font_description_t *d){(void)d;return 400;}
static inline void pango_font_description_set_size(pango_font_description_t *d,int s){(void)d;(void)s;}
static inline void pango_font_description_set_absolute_size(pango_font_description_t *d,double s){(void)d;(void)s;}
static inline pango_font_description_t *pango_font_description_new(void){return NULL;}
static inline pango_layout_t *pango_cairo_create_layout(cairo_t *c){(void)c;return NULL;}
static inline void pango_layout_set_font_description(pango_layout_t *l,const pango_font_description_t *d){(void)l;(void)d;}
static inline void pango_layout_set_text(pango_layout_t *l,const char *t,int n){(void)l;(void)t;(void)n;}
static inline void pango_layout_get_pixel_size(pango_layout_t *l,int *w,int *h){(void)l;(void)w;(void)h;}
static inline void pango_layout_set_width(pango_layout_t *l,int w){(void)l;(void)w;}
static inline void pango_layout_set_ellipsize(pango_layout_t *l,int e){(void)l;(void)e;}
static inline void pango_layout_set_alignment(pango_layout_t *l,int a){(void)l;(void)a;}
static inline void pango_layout_set_wrap(pango_layout_t *l,int w){(void)l;(void)w;}
static inline void pango_layout_set_spacing(pango_layout_t *l,int s){(void)l;(void)s;}
static inline void pango_layout_set_attributes(pango_layout_t *l,pango_attr_list_t *a){(void)l;(void)a;}
static inline void pango_layout_set_markup(pango_layout_t *l,const char *m,int n){(void)l;(void)m;(void)n;}
static inline void pango_layout_get_pixel_extents(pango_layout_t *l,struct PangoRectangle *a,struct PangoRectangle *b){(void)l;(void)a;(void)b;}
static inline void pango_layout_get_baseline(pango_layout_t *l){(void)l;}
static inline pango_context_t *pango_layout_get_context(pango_layout_t *l){(void)l;return NULL;}
static inline void pango_cairo_update_layout(cairo_t *c,pango_layout_t *l){(void)c;(void)l;}
static inline void pango_cairo_show_layout(cairo_t *c,pango_layout_t *l){(void)c;(void)l;}
static inline void pango_cairo_layout_path(cairo_t *c,pango_layout_t *l){(void)c;(void)l;}
static inline pango_language_t pango_language_from_string(const char *s){(void)s;return 0;}
static inline void pango_context_set_language(pango_context_t *c,int l){(void)c;(void)l;}
static inline void pango_context_set_font_description(pango_context_t *c,const pango_font_description_t *d){(void)c;(void)d;}
static inline pango_font_description_t *pango_context_get_font_description(pango_context_t *c){(void)c;return NULL;}
static inline void pango_font_description_set_family(pango_font_description_t *d,const char *f){(void)d;(void)f;}
static inline void pango_context_set_base_gravity(pango_context_t *c,int g){(void)c;(void)g;}
static inline void pango_context_set_round_glyph_positions(pango_context_t *c,int g){(void)c;(void)g;}
static inline void pango_context_set_matrix(pango_context_t *c,const pango_matrix_t *m){(void)c;(void)m;}
static inline void pango_matrix_init_scale(pango_matrix_t *m,double x,double y){(void)m;(void)x;(void)y;}
static inline void pango_matrix_translate(pango_matrix_t *m,double x,double y){(void)m;(void)x;(void)y;}
static inline gboolean pango_context_get_round_glyph_positions(pango_context_t *c){(void)c;return FALSE;}
static inline void pango_layout_context_changed(pango_layout_t *l){(void)l;}
static inline void g_object_unref(void *o){(void)o;}
static inline pango_attr_list_t *pango_attr_list_new(void){return NULL;}
static inline void pango_attr_list_unref(pango_attr_list_t *a){(void)a;}
static inline void pango_attr_list_insert(pango_attr_list_t *a,pango_attribute_t *x){(void)a;(void)x;}
static inline pango_attribute_t *pango_attr_foreground_new(uint16_t r,uint16_t g,uint16_t b){(void)r;(void)g;(void)b;return NULL;}
static inline pango_attribute_t *pango_attr_foreground_alpha_new(uint16_t a){(void)a;return NULL;}
static inline pango_attribute_t *pango_attr_weight_new(int w){(void)w;return NULL;}
static inline pango_attribute_t *pango_attr_size_new(int s){(void)s;return NULL;}
static inline pango_attribute_t *pango_attr_size_new_absolute(int s){(void)s;return NULL;}
static inline pango_attribute_t *pango_attr_family_new(const char *s){(void)s;return NULL;}
static inline pango_attribute_t *pango_attr_style_new(int s){(void)s;return NULL;}
static inline pango_attribute_t *pango_attr_shape_new(void *a,void *b){(void)a;(void)b;return NULL;}
static inline pango_attr_iterator_t *pango_attr_list_get_iterator(pango_attr_list_t *a){(void)a;return NULL;}
static inline gboolean pango_attr_iterator_next(pango_attr_iterator_t *i){(void)i;return FALSE;}
static inline void pango_attr_iterator_destroy(pango_attr_iterator_t *i){(void)i;}
static inline pango_attribute_t *pango_attr_iterator_get(pango_attr_iterator_t *i,int t){(void)i;(void)t;return NULL;}
static inline void pango_attr_iterator_range(pango_attr_iterator_t *i,int *a,int *b){(void)i;(void)a;(void)b;}
static inline void pango_font_description_set_family_static(pango_font_description_t *d,const char *f){(void)d;(void)f;}
static inline void pango_font_description_set_weight_static(pango_font_description_t *d,int w){(void)d;(void)w;}
static inline void pango_font_description_set_size_static(pango_font_description_t *d,int s){(void)d;(void)s;}
static inline void pango_font_description_set_stretch(pango_font_description_t *d,int s){(void)d;(void)s;}
static inline void pango_font_description_set_style(pango_font_description_t *d,int s){(void)d;(void)s;}
static inline int pango_font_description_get_size(pango_font_description_t *d){(void)d;return 0;}
static inline int pango_font_description_get_style(pango_font_description_t *d){(void)d;return 0;}
static inline int pango_font_description_get_family(pango_font_description_t *d){(void)d;return 0;}
static inline void pango_font_description_set_variations(pango_font_description_t *d,const char *s){(void)d;(void)s;}
static inline int pango_layout_get_line_count(pango_layout_t *l){(void)l;return 0;}
static inline void pango_layout_get_lines_readonly(pango_layout_t *l){(void)l;}
static inline void pango_cairo_context_set_font_options(pango_context_t *c,const cairo_font_options_t *o){(void)c;(void)o;}
static inline void pango_layout_set_single_paragraph_mode(pango_layout_t *l,int s){(void)l;(void)s;}
static inline void pango_context_set_base_dir(pango_context_t *c,int d){(void)c;(void)d;}
#endif
