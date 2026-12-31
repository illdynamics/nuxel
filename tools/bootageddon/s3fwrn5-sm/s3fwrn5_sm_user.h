/*
 * NUXEL — host-side fake kernel surface for the S3FWRN5 / S3NRN82 driver.
 *
 * The real drivers/nfc/s3fwrn5/core.c is compiled unchanged against these
 * declarations so the duplicate-init guard, the bounded retry budget, the
 * autostart gate and the post_setup takeover can be exercised by
 * s3fwrn5_sm_user.c without a handset.  This is a mockable state-machine
 * unit harness, NOT physical validation.
 */
#ifndef _NUXEL_S3FWRN5_SM_USER_H
#define _NUXEL_S3FWRN5_SM_USER_H

#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#ifndef ENOTSUPP
#define ENOTSUPP 524
#endif

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef int64_t s64;
typedef unsigned long size_t;

#ifndef min_t
#define min_t(type, x, y) ({ type __x = (x), __y = (y); __x < __y ? __x : __y; })
#endif
#ifndef ARRAY_SIZE
#define ARRAY_SIZE(x) (sizeof(x) / sizeof((x)[0]))
#endif
#define __must_check
#define __init
#define __exit
#define EXPORT_SYMBOL(x)
#define MODULE_LICENSE(x)
#define MODULE_DESCRIPTION(x)
#define MODULE_AUTHOR(x)
#define MODULE_PARM_DESC(x, y)
#define module_param_named(a, b, c, d)
#define HZ 100
extern unsigned long s3fwrn5_fake_jiffies(void);
#define jiffies (s3fwrn5_fake_jiffies())
#define time_before(a, b) ((long)((a) - (b)) < 0)
#define msecs_to_jiffies(ms) ((unsigned long)(ms) * HZ / 1000)
#define jiffies_to_msecs(j) ((unsigned long)(j) * 1000 / HZ)

struct work_struct { void (*func)(struct work_struct *); int armed; };
struct delayed_work { struct work_struct work; unsigned long delay; };
static inline void INIT_WORK(struct work_struct *w, void (*f)(struct work_struct *)) { w->func = f; w->armed = 0; }
static inline void INIT_DELAYED_WORK(struct delayed_work *w, void (*f)(struct work_struct *)) { w->work.func = f; w->work.armed = 0; w->delay = 0; }
static inline struct work_struct *to_delayed_work(struct delayed_work *w) { return &w->work; }
static inline void schedule_work(struct work_struct *w) { w->armed++; w->func(w); }
static inline void schedule_delayed_work(struct delayed_work *w, unsigned long d) { w->work.armed++; w->delay = d; w->work.func(&w->work); }
static inline bool cancel_delayed_work_sync(struct delayed_work *w) { bool armed = w->work.armed != 0; w->work.armed = 0; return armed; }
static inline bool cancel_work_sync(struct work_struct *w) { bool armed = w->armed != 0; w->armed = 0; return armed; }
#define container_of(ptr, type, member) ((type *)((char *)(ptr) - offsetof(type, member)))

struct mutex { int v; };
#ifndef ENXIO
#define ENXIO 6
#endif
#ifndef EREMOTEIO
#define EREMOTEIO 121
#endif
static inline void mutex_init(struct mutex *m) { m->v = 0; }
static inline void mutex_lock(struct mutex *m) { m->v++; }
static inline void mutex_unlock(struct mutex *m) { m->v--; }

struct completion { int dummy; };
static inline void init_completion(struct completion *c) { (void)c; }
static inline void reinit_completion(struct completion *c) { (void)c; }

struct device_emb { int dummy; };
struct device { const char *name; struct device_emb dev; };
struct nfc_dev { struct device dev; u32 supported_protocols; int target_mode; };
struct sk_buff { u8 *data; unsigned int len; };

struct nci_dev {
	int n_prop_ops;
	struct nci_driver_ops *prop_ops;
	struct nfc_dev *nfc_dev;
	void *driver_data;
	int reset_calls;
	int init_calls;
	int map_calls;
	u32 manufact_specific_info;
	struct mutex req_lock;
	int core_reset_rsp_ok;
	int core_init_rsp_ok;
};
struct nci_driver_ops { u16 opcode; };
static inline void kfree_skb(struct sk_buff *s) { (void)s; }
static inline void nci_clear_target_list(struct nci_dev *n) { (void)n; }


struct nci_ops {
	int (*init)(struct nci_dev *ndev);
	int (*open)(struct nci_dev *ndev);
	int (*close)(struct nci_dev *ndev);
	int (*send)(struct nci_dev *ndev, struct sk_buff *skb);
	int (*post_setup)(struct nci_dev *ndev);
	void *prop_ops;
	int n_prop_ops;
};

struct nci_dev *nci_allocate_device(struct nci_ops *ops, unsigned long supported_protocols,
				    int max_cmd_payload, int max_data_payload);
void nci_set_parent_dev(struct nci_dev *ndev, struct device *parent);
void nci_set_drvdata(struct nci_dev *ndev, void *data);
void *nci_get_drvdata(struct nci_dev *ndev);
int nci_register_device(struct nci_dev *ndev);
void nci_unregister_device(struct nci_dev *ndev);
void nci_free_device(struct nci_dev *ndev);
int nci_recv_frame(struct nci_dev *ndev, struct sk_buff *skb);
int nci_core_reset(struct nci_dev *ndev);
int nci_core_init(struct nci_dev *ndev);
int nfc_dev_up(struct nfc_dev *dev);
int nfc_dev_down(struct nfc_dev *dev);
void s3fwrn5_nci_get_prop_ops(struct nci_driver_ops **ops, size_t *n);

static inline struct device *dev_of(const struct device *d) { return (struct device *)d; }
#define dev_info(d, ...) do { (void)(d); } while (0)
#define dev_err(d, ...) do { (void)(d); } while (0)
#define dev_warn(d, ...) do { (void)(d); } while (0)
#define dev_dbg(d, ...) do { (void)(d); } while (0)
#define dev_info_ratelimited(d, ...) do { (void)(d); } while (0)
static inline void pr_info(const char *fmt, ...) { (void)fmt; }
static inline void msleep(unsigned int ms) { (void)ms; }
static inline void *devm_kzalloc(struct device *d, size_t n, int gfp) { (void)d; (void)gfp; return calloc(1, n); }
#define GFP_KERNEL 0
#define to_delayed_work(w) ((struct delayed_work *)(w))

/* driver constants that live in i2c.c in the real tree */
#define S3FWRN5_AUTOSTART_DEFAULT 0
#define S3FWRN5_BOARD_VEN_WAIT_MS 20

/* the driver's own headers (the real ones) */
#include "s3fwrn5.h"
#include "firmware.h"

#endif
