/*
 * NUXEL S3NRN82 NCI setup state-machine harness (host build).
 *
 * Compiles the REAL drivers/nfc/s3fwrn5/core.c against a small fake kernel
 * surface (s3fwrn5_sm_user.h) so the duplicate-init guard, the bounded retry
 * budget, the autostart gate and the post_setup takeover can be exercised on
 * a host without a phone.  Mocked unit test, NOT physical validation.
 */
#include "s3fwrn5_sm_user.h"
#include "core.c"

#include <assert.h>

static unsigned long s3fwrn5_fake_now = 1000;
unsigned long s3fwrn5_fake_jiffies(void) { return s3fwrn5_fake_now; }

/* ---- fake NCI core: records what the driver actually does ---- */
static struct nci_ops *g_ops;
static struct nci_dev g_ndev;
static struct nfc_dev g_nfcd;
static struct device g_dev;
static int g_dev_up_calls, g_dev_down_calls;
static int g_enable_open = 1;
static int g_up_result = 0;
static int g_reset_result = 0;
static int g_init_result = 0;

struct nci_dev *nci_allocate_device(struct nci_ops *ops, unsigned long supported_protocols,
				    int max_cmd_payload, int max_data_payload)
{
	(void)supported_protocols; (void)max_cmd_payload; (void)max_data_payload;
	g_ops = ops;
	memset(&g_ndev, 0, sizeof(g_ndev));
	g_ndev.nfc_dev = &g_nfcd;
	g_ndev.reset_calls = 0;
	g_ndev.init_calls = 0;
	return &g_ndev;
}
void nci_set_parent_dev(struct nci_dev *ndev, struct device *parent) { (void)ndev; (void)parent; }
void nci_set_drvdata(struct nci_dev *ndev, void *data) { ndev->driver_data = data; }
void *nci_get_drvdata(struct nci_dev *ndev) { return ndev->driver_data; }
int nci_register_device(struct nci_dev *ndev) { (void)ndev; return 0; }
void nci_unregister_device(struct nci_dev *ndev) { (void)ndev; }
void nci_free_device(struct nci_dev *ndev) { (void)ndev; }
int nci_recv_frame(struct nci_dev *ndev, struct sk_buff *skb) { (void)ndev; (void)skb; return 0; }

int nci_core_reset(struct nci_dev *ndev) { ndev->reset_calls++; return g_reset_result; }
int nci_core_init(struct nci_dev *ndev) { ndev->init_calls++; return g_init_result; }

void s3fwrn5_nci_get_prop_ops(struct nci_driver_ops **ops, size_t *n) { *ops = NULL; *n = 0; }
int s3fwrn5_nci_rf_configure(struct s3fwrn5_info *info, const char *name) { (void)info; (void)name; return -ENOENT; }

int nfc_dev_up(struct nfc_dev *dev)
{
	(void)dev;
	g_dev_up_calls++;
	if (g_up_result)
		return g_up_result;
	if (!g_enable_open || !g_ops || !g_ops->open)
		return g_enable_open ? -EIO : -ENODEV;
	if (g_ops->open(&g_ndev))
		return -EIO;
	/* nci_open_device() reset/init happens before post_setup. */
	if (g_ops->init)
		g_ops->init(&g_ndev);
	g_ndev.reset_calls++;
	g_ndev.init_calls++;
	if (g_ops->post_setup)
		g_ops->post_setup(&g_ndev);
	return 0;
}
int nfc_dev_down(struct nfc_dev *dev) { (void)dev; g_dev_down_calls++; return 0; }

/* ---- fake transport ---- */
static int g_phy_mode = S3FWRN5_MODE_COLD;
static int g_ready_check_calls;
static int g_ready_check_result = 0;

static void phy_set_wake(void *id, bool wake) { (void)id; (void)wake; }
static void phy_set_mode(void *id, enum s3fwrn5_mode m) { (void)id; g_phy_mode = m; }
static enum s3fwrn5_mode phy_get_mode(void *id) { (void)id; return g_phy_mode; }
static int phy_write(void *id, struct sk_buff *skb) { (void)id; (void)skb; return 0; }
static int phy_ready_check(void *id) { (void)id; g_ready_check_calls++; return g_ready_check_result; }

static const struct s3fwrn5_phy_ops g_phy = {
	.set_wake = phy_set_wake,
	.set_mode = phy_set_mode,
	.get_mode = phy_get_mode,
	.write = phy_write,
};

/* firmware path stubs the real firmware.c would provide */
void s3fwrn5_fw_init(struct s3fwrn5_fw_info *fw, const char *name) { strncpy(fw->fw_name, name, sizeof(fw->fw_name) - 1); fw->rsp = NULL; }
int s3fwrn5_fw_setup(struct s3fwrn5_fw_info *fw) { (void)fw; return -ENOENT; }
bool s3fwrn5_fw_check_version(struct s3fwrn5_fw_info *fw, u32 v) { (void)fw; (void)v; return false; }
int s3fwrn5_fw_download(struct s3fwrn5_fw_info *fw) { (void)fw; return -EIO; }
void s3fwrn5_fw_cleanup(struct s3fwrn5_fw_info *fw) { (void)fw; }
int s3fwrn5_fw_recv_frame(struct nci_dev *ndev, struct sk_buff *skb) { (void)ndev; (void)skb; return 0; }

/* ------------------------------------------------------------------ */
static struct s3fwrn5_info *g_info;

static void reset_world(void)
{
	s3fwrn5_fake_now = 1000;
	g_dev_up_calls = g_dev_down_calls = 0;
	g_phy_mode = S3FWRN5_MODE_COLD;
	g_ndev.reset_calls = g_ndev.init_calls = 0;
	g_ready_check_calls = 0;
	g_ready_check_result = 0;
	g_reset_result = g_init_result = 0;
	g_enable_open = 1;
	g_up_result = 0;
	g_info = NULL;
}

static void bring_up(void)
{
	struct nci_dev *ndev;
	int ret;

	reset_world();
	ret = s3fwrn5_probe(&ndev, NULL, &g_dev, &g_phy, 32);
	assert(ret == 0);
	g_info = nci_get_drvdata(ndev);
	assert(g_info != NULL);
}

static void test_post_setup_does_not_duplicate_core_reset(void)
{
	bring_up();
	g_phy_mode = S3FWRN5_MODE_NCI;
	/* nci_open_device(): open -> CORE_RESET -> CORE_INIT -> post_setup */
	assert(g_ops->open(&g_ndev) == 0);
	g_ndev.reset_calls++;  /* CORE_RESET from nci_open_device */
	g_ndev.init_calls++;   /* CORE_INIT from nci_open_device */
	g_ndev.core_reset_rsp_ok = 1;  /* CORE_RESET_RSP status 0 */
	g_ndev.core_init_rsp_ok = 1;   /* CORE_INIT_RSP status 0 */
	assert(g_ndev.reset_calls == 1 && g_ndev.init_calls == 1);
	assert(g_ops->post_setup(&g_ndev) == 0);
	/* the post_setup takeover MUST NOT have added a second pair */
	assert(g_ndev.reset_calls == 1);
	assert(g_ndev.init_calls == 1);
	/* a second post_setup in the same session is a no-op */
	assert(g_ops->post_setup(&g_ndev) == 0);
	assert(g_ndev.reset_calls == 1 && g_ndev.init_calls == 1);
	printf("PASS post_setup does not duplicate CORE_RESET/CORE_INIT (1/1)\n");
}

static void test_post_setup_cold_takeover_is_bounded(void)
{
	bring_up();
	g_phy_mode = S3FWRN5_MODE_COLD;
	g_ndev.core_reset_rsp_ok = 0;
	g_ndev.core_init_rsp_ok = 0;
	g_reset_result = 0;
	g_init_result = 0;
	assert(g_ops->post_setup(&g_ndev) == 0);
	assert(g_ndev.reset_calls == 1 && g_ndev.init_calls == 1);
	/* a second call must not take over again (budget 1) */
	assert(g_ops->post_setup(&g_ndev) == 0);
	assert(g_ndev.reset_calls == 1);
	printf("PASS post_setup cold takeover is single-shot (budget 1)\n");
}

static void test_autostart_off_by_default(void)
{
	int i;
	bring_up();
	for (i = 0; i < 5; i++)
		s3fwrn5_nci_setup_work(&g_info->setup_work);
	assert(g_dev_up_calls == 0);
	printf("PASS boot-time auto bring-up is off by default (0 dev_up calls in 5 work runs)\n");
}

static void test_retry_budget_and_backoff(void)
{
	int before;
	unsigned long last_delay = 0;

	bring_up();
	s3fwrn5_autostart = 1;
	g_up_result = -EIO;
	g_ready_check_result = 0;

	/* schedule_delayed_work() re-enters setup_work synchronously in this
	 * fake, so the first call drains the whole chain up to the budget;
	 * a further arm after exhaustion must not add another attempt. */
	s3fwrn5_nci_setup_work(&g_info->setup_work);
	assert(g_info->setup_attempts == S3FWRN5_SETUP_RETRY_MAX);
	assert(g_dev_up_calls == S3FWRN5_SETUP_RETRY_MAX);
	assert(g_info->setup_failures == S3FWRN5_SETUP_RETRY_MAX);
	/* the backoff is not a fixed 3 s: the last arm was the 8 s step */
	last_delay = g_info->setup_retry.delay;
	assert(last_delay == msecs_to_jiffies(S3FWRN5_SETUP_BACKOFF_MS(2)));
	g_info->setup_retry.work.armed = 0;

	/* an extra arming after the budget is exhausted must be inert */
	before = g_dev_up_calls;
	s3fwrn5_nci_setup_work(&g_info->setup_work);
	assert(g_dev_up_calls == before);
	printf("PASS bounded retry budget: %d attempts, %d dev_up, no unbounded loop\n",
	       g_info->setup_attempts, g_dev_up_calls);
}

static void test_failed_controller_is_suppressed(void)
{
	int rc = 0;

	bring_up();
	s3fwrn5_autostart = 1;
	g_up_result = -EIO;
	/* one failed attempt, then the chain is rate limited: the second arm
	 * is suppressed (-EBUSY) while the cooldown holds, and never retries
	 * past S3FWRN5_SETUP_RETRY_MAX. */
	s3fwrn5_autostart = 1;
	s3fwrn5_nci_setup_work(&g_info->setup_work);
	assert(g_info->setup_failures == S3FWRN5_SETUP_RETRY_MAX);
	assert(g_info->setup_attempts == S3FWRN5_SETUP_RETRY_MAX);

	/* a fresh controller in the cooldown window after ONE failure */
	bring_up();
	g_up_result = -EIO;
	s3fwrn5_autostart = 1;
	g_info->setup_state = S3FWRN5_SETUP_ACTIVE;   /* simulates an in-flight attempt */
	g_info->setup_attempts = 1;
	s3fwrn5_setup_result(g_info, -EIO);
	assert(g_info->setup_failures == 1);
	assert(s3fwrn5_setup_suppressed(g_info, &rc) == true);
	assert(rc == -EBUSY);
	/* after the cooldown it may try again */
	s3fwrn5_fake_now += 100 * HZ;
	assert(s3fwrn5_setup_suppressed(g_info, &rc) == false);
	/* but never beyond the budget */
	g_info->setup_failures = S3FWRN5_SETUP_RETRY_MAX;
	assert(s3fwrn5_setup_suppressed(g_info, &rc) == true);
	assert(rc == -EHOSTDOWN);
	printf("PASS failed controller is rate limited (-EBUSY) and budget-exhausted (-EHOSTDOWN)\n");
}

int main(void)
{
	test_post_setup_does_not_duplicate_core_reset();
	test_post_setup_cold_takeover_is_bounded();
	test_autostart_off_by_default();
	test_retry_budget_and_backoff();
	test_failed_controller_is_suppressed();
	printf("s3fwrn5_sm_user: PASS\n");
	return 0;
}
