/*
 *  Copyright (C) 2012, Samsung Electronics Co. Ltd. All Rights Reserved.
 *
 *  This program is free software; you can redistribute it and/or modify
 *  it under the terms of the GNU General Public License as published by
 *  the Free Software Foundation; either version 2 of the License, or
 *  (at your option) any later version.
 *
 *  This program is distributed in the hope that it will be useful,
 *  but WITHOUT ANY WARRANTY; without even the implied warranty of
 *  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *  GNU General Public License for more details.
 *
 */

#include "ssp.h"


bool ssp_dbg;
bool ssp_pkt_dbg;

#define dprint(fmt, args...) \
	do { \
		if (unlikely(ssp_dbg)) \
			pr_debug("[SSPBBD]:(%s:%d): " fmt, \
			__func__, __LINE__, ##args); \
	} while (0)

#define DEBUG_SHOW_HEX_SEND(msg, len) \
	do { \
		if (unlikely(ssp_pkt_dbg)) { \
			print_hex_dump(KERN_INFO, "SSP->MCU: ", \
			DUMP_PREFIX_NONE, 16, 1, (msg), (len), true); \
		} \
	} while (0)

#define DEBUG_SHOW_HEX_RECV(msg, len) \
	do { \
		if (unlikely(ssp_pkt_dbg)) {\
			print_hex_dump(KERN_INFO, "SSP<-MCU: ", \
			DUMP_PREFIX_NONE, 16, 1, (msg), (len), true); \
		} \
	} while (0)

enum packet_state_e {
	WAITFOR_PKT_HEADER = 0,
	WAITFOR_PKT_COMPLETE
};

/*
 * Nuxel PWNAGE-SSP: honest debug counters for the native BBD bridge.
 * They are printed once per session; a zero transfer count with a live MCU
 * stream means the ttyBCM work queue is not being kicked by the hub IRQ.
 */
unsigned long ssp_bcm_spi_tx;
unsigned long ssp_bcm_spi_rx;
unsigned long ssp_bcm_irq_count;

static struct ssp_data *nuxel_ssp_data;

/* Nuxel PWNAGE-SSP: native BBD peer (see definition below). */
int callback_bbd_on_packet(void *ssh_data, const char *buf, size_t size);
int bbd_nuxel_peer_open(void);
int bbd_nuxel_peer_release(void);
int bbd_nuxel_peer_active(void);
ssize_t bbd_nuxel_peer_rx(const u8 *buf, size_t size);
ssize_t bbd_on_read_nuxel_peer(const unsigned char *buf, size_t size);

/*
 * Nuxel PWNAGE-SSP: install the SSP device for the native bring-up path.
 * Called once from ssp_probe() after bProbeIsDone is set.  The vendor path
 * learns the pointer from BBD callbacks (lhd-driven); the native path has no
 * such driver, so probe success is the right place.
 */
void nuxel_ssp_register_data(struct ssp_data *data)
{
	if (!data)
		return;
	nuxel_ssp_data = data;
	pr_info("[SSPBBD] Nuxel bring-up target registered (%s probe=%d)\n",
		"ssp", !!data->bProbeIsDone);
}
EXPORT_SYMBOL_GPL(nuxel_ssp_register_data);

/*
 * Bring the sensor hub out of the post-probe shutdown state without the
 * Android vendor lhd daemon.  This performs only the kernel's own documented
 * bring-up sequence (enable + initialize_mcu).  It returns the real result of
 * initialize_mcu(); it never reports success for a silent hub.
 */
int nuxel_ssp_bringup_hw(void)
{
	struct ssp_data *data = nuxel_ssp_data;
	int ret;

	if (!data) {
		pr_err("[SSPBBD] Nuxel bring-up: SSP device not registered\n");
		return -ENODEV;
	}
	if (!data->bProbeIsDone) {
		pr_err("[SSPBBD] Nuxel bring-up: probe not complete\n");
		return -EAGAIN;
	}
	if (data->resetting) {
		pr_err("[SSPBBD] Nuxel bring-up: MCU is already resetting\n");
		return -EBUSY;
	}

	clean_pending_list(data);
	/*
	 * Bring-up is an explicit recovery point: force the transport up even
	 * if a previous failed attempt left bSspShutdown set, otherwise every
	 * later message is refused with "ssp_down == true" and the retry loop
	 * can never recover.  Also clear the reset flag the failed handshake
	 * raises (bbd_mcu_reset -> callback_bbd_on_mcu_reset).
	 */
	data->resetting = false;
	/*
	 * Keep the cached shutdown state truthful and let ssp_enable() own the
	 * shub-int line exactly once.  (Forcing bSspShutdown=true here caused a
	 * second, unbalanced enable_irq("Unbalanced enable for IRQ 443").)
	 */
	if (data->bSspShutdown)
		ssp_enable(data, true);

	/*
	 * The AP->MCU frames are delivered asynchronously to /dev/bbd_sensor.
	 * Give the attached peer a moment to start its read loop so the first
	 * WHOAMI is not queued before anyone can consume it (a userspace peer
	 * cannot be scheduled from inside this syscall).
	 */
	if (bbd_nuxel_peer_active())
		msleep(150);

	ret = initialize_mcu(data);
	pr_err("[SSPBBD] Nuxel bring-up: initialize_mcu -> %d\n", ret);
	if (ret == SUCCESS) {
		sync_sensor_state(data);
		ssp_sensorhub_report_notice(data, MSG2SSP_AP_STATUS_RESET);
		return 0;
	}

	/*
	 * The hub did not complete the AP handshake.  The most common cause on
	 * this board is that a previous failed attempt (or the vendor reset
	 * request the BBD transport still raises) left the MCU halted, so it
	 * stops answering even its MCU_REQ line.  A full rail power-cycle is the
	 * documented recovery for a halted BCM4775x: drop vdd_mcu_1p8, wait for
	 * the rail to actually fall, bring it back and let the MCU boot again.
	 * Only attempt this when we own the rail; otherwise report the honest
	 * error and let userspace retry.
	 */
	if (data->regulator_vdd_mcu_1p8 &&
	    !IS_ERR(data->regulator_vdd_mcu_1p8)) {
		pr_err("[SSPBBD] Nuxel bring-up: retrying after MCU power-cycle\n");
		if (regulator_is_enabled(data->regulator_vdd_mcu_1p8))
			regulator_force_disable(data->regulator_vdd_mcu_1p8);
		msleep(120);
		ret = regulator_force_enable(data->regulator_vdd_mcu_1p8);
		pr_info("[SSPBBD] Nuxel bring-up: vdd_mcu_1p8 re-enabled -> %d (enabled=%d)\n",
			ret, regulator_is_enabled(data->regulator_vdd_mcu_1p8));
		msleep(300);	/* MCU boot time after rail settle */

		clean_pending_list(data);
		data->resetting = false;
		if (data->bSspShutdown)
			ssp_enable(data, true);
		ret = initialize_mcu(data);
		pr_err("[SSPBBD] Nuxel bring-up: initialize_mcu after power-cycle -> %d\n",
		       ret);
		if (ret == SUCCESS) {
			sync_sensor_state(data);
			ssp_sensorhub_report_notice(data, MSG2SSP_AP_STATUS_RESET);
			return 0;
		}
	}

	data->resetting = false;
	ssp_enable(data, false);
	return -EIO;
}

#define MAX_SSP_DATA_SIZE	(4*BBD_MAX_DATA_SIZE)
struct ssp_packet_state {
	u8 buf[MAX_SSP_DATA_SIZE];
	s32 rxlen;

	enum packet_state_e state;
	bool islocked;

	u8 type;
	u16 opts;
	u16 required;
	struct ssp_msg *msg;
};
struct ssp_packet_state ssp_pkt;

/*
 * Nuxel PWNAGE-SSP: userspace BBD peer (the native nuxel-ssp-bridge).
 *
 * The vendor transport is symmetric and daemon-driven:
 *   AP  -> MCU : bbd_send_packet()   pushes [u16 len][ssp_msg] into
 *                 /dev/bbd_sensor for lhd; lhd wraps it in RPC and writes
 *                 the SSI bytes to the hub.
 *   MCU -> AP  : lhd unwraps the RPC reply and calls bbd_sensor_write(),
 *                 which drives callback_bbd_on_packet().
 *
 * When a native peer holds /dev/bbd_sensor open we mirror that exactly, but
 * without RPC: the same [u16 len][ssp_msg] frames are delivered to the peer,
 * and the peer's replies are accepted from a write to the same node.  With no
 * peer, the kernel keeps BBD's own legacy path untouched.
 */
static atomic_t nuxel_bbd_peer_open = ATOMIC_INIT(0);
static atomic_t nuxel_shub_irq_armed = ATOMIC_INIT(0);


int bbd_nuxel_peer_open(void)
{
	atomic_set(&nuxel_bbd_peer_open, 1);
	/*
	 * ttyBCM keeps its own host-req line disabled until bcm_spi_open(); the
	 * *shub-int* GPIO is the hub's data-ready line and ssp_probe() leaves it
	 * disabled too.  With a peer attached nothing else unmasks it, so arm it
	 * here once; the SSP IRQ handler only feeds diagnostic accounting.
	 */
	/*
	 * shub-int is left disabled by ssp_probe(); with a peer attached arm it
	 * exactly once.  Track it so repeated attach/release cycles cannot
	 * unbalance the IRQ depth (the 4.14 core WARNs and ignores the second
	 * enable, leaving the line stuck disabled).
	 */
	if (nuxel_ssp_data && nuxel_ssp_data->irq_shub_int > 0 &&
	    atomic_xchg(&nuxel_shub_irq_armed, 1) == 0)
		enable_irq(nuxel_ssp_data->irq_shub_int);
	pr_info("[SSPBBD] Nuxel BBD peer attached (userspace bridge)\n");
	return 0;
}

int bbd_nuxel_peer_release(void)
{
	atomic_set(&nuxel_bbd_peer_open, 0);
	pr_info("[SSPBBD] Nuxel BBD peer detached\n");
	return 0;
}

int bbd_nuxel_peer_active(void)
{
	return atomic_read(&nuxel_bbd_peer_open);
}

/* MCU -> AP frames written by the native peer, same path lhd used. */
ssize_t bbd_nuxel_peer_rx(const u8 *buf, size_t size)
{
	if (!nuxel_ssp_data)
		return -ENODEV;
	pr_info("[SSPBBD] Nuxel peer rx %zu bytes: %*ph\n", size,
		(int)min(size, (size_t)8), buf);
	return callback_bbd_on_packet(nuxel_ssp_data, (const char *)buf, size);
}
EXPORT_SYMBOL_GPL(bbd_nuxel_peer_rx);

/*
 * Deliver one AP->MCU message to the native peer as
 *     [u16 size][packed struct ssp_msg (9 bytes)][payload...]
 * where size counts the ssp_msg header plus payload.  This is the same
 * information lhd received through bbd_send_packet() plus the payload it
 * fetched from the ssp_msg it was handed.
 */
static ssize_t nuxel_bbd_peer_send(const u8 *hdr, size_t hdr_len,
				   const u8 *payload, size_t payload_len)
{
	u8 frame[1024];
	u8 header[9];
	u16 total;

	if (hdr_len > sizeof(header) || hdr_len + payload_len > sizeof(frame) - 2)
		return -EINVAL;
	total = (u16)(hdr_len + payload_len);
	/*
	 * struct ssp_msg carries a `data` word whose meaning is a kernel
	 * pointer for write commands.  The peer only needs cmd/length/options
	 * and the payload bytes, so never hand a kernel address to userspace.
	 */
	memset(header, 0, sizeof(header));
	memcpy(header, hdr, hdr_len);
	if (hdr_len > 7)
		memset(header + 7, 0, hdr_len - 7);	/* `data` word */
	memcpy(frame, &total, sizeof(total));	/* little-endian on this SoC */
	memcpy(frame + 2, header, hdr_len);
	if (payload_len)
		memcpy(frame + 2 + hdr_len, payload, payload_len);
	{
		int rc = bbd_on_read_nuxel_peer(frame, total + 2);
		pr_info("[SSPBBD] Nuxel peer tx hdr=%02x len=%u opt=%04x payload=%u -> %d\n",
			hdr[0], (unsigned)(hdr[1] | (hdr[2] << 8)),
			(unsigned)(hdr[3] | (hdr[4] << 8)),
			(unsigned)payload_len, rc);
		return rc;
	}
}

/**
 * transfer ssp data to mcu thru bbd driver.
 *
 * @data:	ssp data pointer
 * @msg:	ssp message
 * @done:	completion
 * @timeout:	wait response time (ms)
 *
 * @return:	 1 = success, -1 = failed to send data to bbd
 *		-2 = failed to get response from mcu
 */
int bbd_do_transfer(struct ssp_data *data, struct ssp_msg *msg,
		struct completion *done, int timeout) {
	int status = 0;
	bool msg_dead = false, ssp_down = false;
	bool use_no_irq = false;
	int ssp_packet_size = 0;
	int ssp_msg_type = 0;

	if (data == NULL || msg == NULL) {
		pr_err("%s():[SSPBBD] data or msg is NULL\n", __func__);
		return -1;
	}

	ssp_packet_size = msg->length;
	ssp_msg_type = msg->options  & SSP_SPI_MASK;

	mutex_lock(&data->comm_mutex);

	if (timeout)
		wake_lock(&data->ssp_comm_wake_lock);

	ssp_down = data->bSspShutdown;

	if (ssp_down) {
		pr_err("[SSPBBD]: ssp_down == true. returning\n");
		clean_msg(msg);
		mdelay(5);
		if (timeout)
			wake_unlock(&data->ssp_comm_wake_lock);

		mutex_unlock(&data->comm_mutex);
		return -1;
	}

	msg->dead_hook = &msg_dead;
	msg->dead = false;
	msg->done = done;
	use_no_irq = (msg->length == 0);

	mutex_lock(&data->pending_mutex);

	if (bbd_nuxel_peer_active()) {
		/* Native peer: one frame carries header + payload (if any). */
		status = (ssp_msg_type != AP2HUB_WRITE ||
			  ssp_packet_size <= MAX_SSP_PACKET_SIZE);
		if (status)
			status = nuxel_bbd_peer_send((u8 *)msg, 9,
				(u8 *)msg->buffer,
				(ssp_msg_type == AP2HUB_READ) ? 0 : msg->length) > 0;
	} else {
		/* Vendor path: lhd fetches the payload itself via ssp_msg. */
		status = (ssp_msg_type != AP2HUB_WRITE ||
			  ssp_packet_size <= MAX_SSP_PACKET_SIZE) &&
			 bbd_send_packet((unsigned char *)msg, 9) > 0;
	}

	if (status) {
		DEBUG_SHOW_HEX_SEND(msg, 9);
	} else {
		pr_err("[SSP]: %s bbd_send_packet fail!!\n", __func__);
		if (ssp_packet_size <= MAX_SSP_PACKET_SIZE)
			data->uTimeOutCnt++;
		else
			pr_err("[SSPBBD]: packet size of ssp must be less than %d, but %d\n",
					MAX_SSP_PACKET_SIZE, (int)msg->length);
		if (timeout)
			wake_unlock(&data->ssp_comm_wake_lock);

		mutex_unlock(&data->comm_mutex);
		/*
		 * Nuxel: this is a single failed transfer, not a reason to mark
		 * the whole SSP as shut down.  The vendor code called
		 * clean_msg(), which flips bSspShutdown=true through the dead
		 * hook; under the native bring-up that turned one bad frame into
		 * "ssp_down" for every later attempt.  Drop this message while
		 * keeping the transport enabled.
		 */
		if (msg != NULL) {
			/*
			 * pending_mutex is ALREADY held here (acquired at entry,
			 * above).  Do NOT re-lock it: that is a guaranteed
			 * self-deadlock (raw mutex, non-recursive).  Remove the
			 * message from the pending list under the lock we already
			 * own, then free it only after every lock is released so
			 * clean_msg()'s kfree() cannot race the list.
			 */
			msg->done = NULL;
			msg->dead_hook = NULL;
			if (!use_no_irq && msg->list.next != NULL &&
			    msg->list.next != LIST_POISON1)
				list_del(&msg->list);
		}

		mutex_unlock(&data->pending_mutex);
		mutex_unlock(&data->comm_mutex);

		if (msg != NULL)
			clean_msg(msg);

		return -1;
	}

	if (!use_no_irq) {
		/* moved UP */
		/* mutex_lock(&data->pending_mutex);*/
		list_add_tail(&msg->list, &data->pending_list);
		/* moved down */
		/* mutex_unlock(&data->pending_mutex);*/
	}

	mutex_unlock(&data->pending_mutex);

	if (status == 1 && done != NULL) {
		dprint("waiting completion ...\n");
		if (wait_for_completion_timeout(done,
				msecs_to_jiffies(timeout)) == 0) {

			pr_err("[SSPBBD] %s(): completion is timeout!\n",
				__func__);

			if (data->regulator_vdd_mcu_1p8 != NULL) {
				pr_err("[SSPBBD] %s(): state of mcu power(%d)\n", __func__,
						regulator_is_enabled(data->regulator_vdd_mcu_1p8));
			} else if (data->shub_en >= 0) {
				pr_err("[SSPBBD] %s: shub_en(%d), is enabled %d\n", __func__,
						data->shub_en, gpio_get_value(data->shub_en));
			}

			bcm4773_debug_info();

			status = -2;
                        
			mutex_lock(&data->pending_mutex);
			if (!use_no_irq && !msg_dead) {
				if ((msg->list.next != NULL) &&
					(msg->list.next != LIST_POISON1))
					list_del(&msg->list);
			}
			mutex_unlock(&data->pending_mutex);
		} else {
			dprint("completion is cleared !\n");
		}
	}

	mutex_lock(&data->pending_mutex);
	if (msg != NULL && !msg_dead) {
		msg->done = NULL;
		msg->dead_hook = NULL;

		if (status != 1)
			msg->dead = true;
		if (status == -2)
			data->uTimeOutCnt++;
	}
	mutex_unlock(&data->pending_mutex);

	if (use_no_irq)
		clean_msg(msg);

	if (timeout)
		wake_unlock(&data->ssp_comm_wake_lock);

	mutex_unlock(&data->comm_mutex);

	if (status == -2) {
		u64 current_timestamp = get_current_timestamp();

		pr_err("[SSPBBD] %s(): queue work to sensorhub reset(%lld, %lld)\n",
				__func__, data->resumeTimestamp, current_timestamp);
		schedule_delayed_work(&data->work_ssp_reset, msecs_to_jiffies(100));
	}

	return status;
}

/****************************************************************
 *
 * Callback functios
 *
 ****************************************************************/

/**
 * callback function:
 *	called this function by bbdpl when packet comes from MCU
 *
 * @ssh_data:	ssh data pointer
 *
 * @return:	0 = success, -1 = failure
 *
 */
int callback_bbd_on_packet_alarm(void *ssh_data)
{
	struct ssp_data *data = (struct ssp_data *)ssh_data;

	if (ssh_data == NULL)
		return -1;
#if 0
	/* check if already processing work queue */
	if (mutex_is_locked(&data->pending_mutex)) {
		dprint("already processing work queue\n");
		return 0;
	}
#endif
	/*data->bbd_on_packet_wq could be destroyed while shutdown. */
	mutex_lock(&shutdown_lock);

	if (data->bbd_on_packet_wq &&
		queue_work(data->bbd_on_packet_wq,
			&data->work_bbd_on_packet)) {

		/* in case of adding the work to queue */
		mutex_unlock(&shutdown_lock);
		dprint("queue_work ok!!\n");
		return 0;
	}
	mutex_unlock(&shutdown_lock);

	return 0;
}

/**
 * callback function
 *	called this function by bbdpl whenever mcu is(not) ready
 *
 * @ssh_data:	ssh data pointer
 * @ready:	true = ready, false = not ready
 *
 * @return:	0 = success, -1 = failure
 */
int callback_bbd_on_mcu_ready(void *ssh_data, bool ready)
{
	struct ssp_data *data = (struct ssp_data *)ssh_data;

	if (data == NULL)
		return -1;
	nuxel_ssp_data = data;

	if (ready == true) {
		/* Start queue work for initializing MCU */
		data->bFirstRef == true ? data->bFirstRef = false : data->uResetCnt++;
		if (data->IsGpsWorking)
			data->resetCntGPSisOn++;
		memset(&ssp_pkt, 0, sizeof(ssp_pkt));
		ssp_pkt.required = 4;
		wake_lock_timeout(&data->ssp_wake_lock, HZ);
		queue_work(data->bbd_mcu_ready_wq, &data->work_bbd_mcu_ready);
	} else {
		/* Disable SSP */
		ssp_enable(data, false);
		dprint("MCU is not ready and disabled SSP\n");
	}

	return 0;
}

/**
 * callback function
 *	called this function by bbdpl when received control command from LHD
 *
 * @ssh_data:	ssh data pointer
 * @str_ctrl:	string type control command
 *
 * @return:	0 = success, -1 = failure
 */
 void makeResetInfoString(char *src, char *dst)
{
        int i, idx = 0, dstLen = (int)strlen(dst), totalLen = (int)strlen(src);
        
        for(i = 0; i < totalLen && idx < dstLen; i++) {
            if(src[i] == '"' || src[i] == '<' || src[i] == '>')
                continue;
            if(src[i] == ';')
                break;
            dst[idx++] = src[i];
        }
}
int callback_bbd_on_control(void *ssh_data, const char *str_ctrl)
{
	struct ssp_data *data = (struct ssp_data *)ssh_data;

	if (!ssh_data || !str_ctrl)
		return -1;

	if (strstr(str_ctrl, ESW_CTRL_CRASHED)) {
		data->IsMcuCrashed = true;
		data->mcuCrashedCnt++;
	} else if (strstr(str_ctrl, BBD_CTRL_GPS_OFF) || strstr(str_ctrl, BBD_CTRL_GPS_ON)) {
		data->IsGpsWorking = (strstr(str_ctrl, "CORE_OFF") ? 0 : 1);
	} else if (strstr(str_ctrl, BBD_CTRL_LHD_STOP)) {
		int prefixLen = (int)strlen(BBD_CTRL_LHD_STOP) + 1; //puls one is for blank ex) "LHD:STOP "
		int totalLen = (int)strlen(str_ctrl);
		int copyLen = totalLen - prefixLen <= sizeof(data->resetInfo) ? totalLen - prefixLen : sizeof(data->resetInfo);

		memcpy(data->resetInfo, str_ctrl + prefixLen, copyLen);
		
		if(totalLen != prefixLen) {			
			/* this value is used on debug work func */
			memset(data->resetInfoDebug, 0, sizeof(data->resetInfoDebug));
			makeResetInfoString(data->resetInfo, data->resetInfoDebug);
			data->resetInfoDebugTime = get_current_timestamp();
		}

	} else if (strstr(str_ctrl, SSP_GET_HW_REV)) {
		return data->ap_rev;
	} else if (strstr(str_ctrl, SSP_GET_AP_REV)) {
                return data->ap_type;
        } else if (strstr(str_ctrl, SSP_OIS_NOTIFY_RESET)) {
		if (data->ois_reset->ois_func != NULL) {
			data->ois_reset->ois_func(data->ois_reset->core);
		}
	}
	dprint("Received string command from LHD(=%s)\n", str_ctrl);

	return 0;
}
/**
 * callback function
 *	called this function by bbdpl when reset mcu from bbd
 *
 * @ssh_data:	ssh data pointer
 *
 * @return:	0 = success, -1 = failure
 */
int callback_bbd_on_mcu_reset(void *ssh_data, bool IsNoResp)
{
	struct ssp_data *data = (struct ssp_data *)ssh_data;

	if (!data)
		return -1;
	nuxel_ssp_data = data;
        if(IsNoResp && !data->resetting)
            data->IsNoRespCnt++;

	data->resetting = true;
	//data->uResetCnt++;

	return 0;
}

/****************************************************************
 *
 * Work queue functios
 *
 ****************************************************************/

/**
 * Work queue function for MCU ready
 *	This is called by bbdpl when MCU is ready and then
 *	initialize MCU

 * @work:	work structure
 *
 * @return:	none
 */
void bbd_mcu_ready_work_func(struct work_struct *work)
{
	struct ssp_data *data = container_of(work,
					struct ssp_data, work_bbd_mcu_ready);
	int ret = 0;
	int retries = 0;


	if (data->vdd_mcu_1p8_name != NULL) {
		//clean_pending_list(data);
		ret = wait_for_completion_timeout(&data->hub_data->mcu_init_done, COMPLETION_TIMEOUT);
		if (unlikely(!ret))
			pr_err("[SSPBBD] Sensors of MCU are not ready!\n");
		else
			pr_err("[SSPBBD] Sensors of MCU are ready!\n");
	} else
		msleep(1000); //this model doesn't vdd divided

	dprint("MCU is ready.(work_queue)\n");

	clean_pending_list(data);
	ssp_enable(data, true);
retries:
	ret = initialize_mcu(data);
	if (ret != SUCCESS) {
		mdelay(100);
		if (++retries > 3) {
			pr_err("[SSPBBD] fail to initialize mcu\n");
			ssp_enable(data, false);
                        data->resetting = false;
			return;
		}
		goto retries;
	}
	dprint("mcu is initiialized (retries=%d)\n", retries);

#ifdef CONFIG_SENSORS_SSP_HIFI_BATCHING
	/* initialize variables for timestamp */
	ssp_reset_batching_resources(data);
#endif

	/* recover previous state */
	sync_sensor_state(data);
	ssp_sensorhub_report_notice(data, MSG2SSP_AP_STATUS_RESET);

	if (data->uLastAPState != 0)
		ssp_send_cmd(data, data->uLastAPState, 0);
	if (data->uLastResumeState != 0)
		ssp_send_cmd(data, data->uLastResumeState, 0);

	data->resetting = false;
}

/**
 * This work queue function starts from alarm callback function
 *
 * @work:	work structure
 *
 * @return:	none
 */
/* the timeout for getting data from bbdpl */
#define BBD_PULL_TIMEOUT	1000

#define MAX_SSP_DATA_SIZE	(4*BBD_MAX_DATA_SIZE)
unsigned char rBuff[MAX_SSP_DATA_SIZE] = {-1};

extern s64 get_sensor_time_delta_us(void);
void bbd_on_packet_work_func(struct work_struct *work)
{
	struct ssp_data *data = container_of(work,
					struct ssp_data, work_bbd_on_packet);
	unsigned short chLength = 0, msg_options = 0;
	unsigned char msg_type = 0;
	int iRet = 0;
	unsigned char *pData = NULL, *p, *q;
	int nDataLen = 0;
	u64 timestamp;

	iRet = bbd_pull_packet(rBuff, sizeof(rBuff), BBD_PULL_TIMEOUT);
	if (iRet <= 0) {
		/* This is not error condition because previous run
		 * of this function may have read all packets from BBD
		 * This happens if this work function is scheduled
		 * while it starts running.
		 */
		return;
	}

	p = rBuff;
	q = rBuff + iRet;/* q points end of currently received data bytes */

process_one:
	DEBUG_SHOW_HEX_RECV(p, 4);

	memcpy(&msg_options, p, 2); p += 2;
	msg_type = msg_options & SSP_SPI_MASK;
	memcpy(&chLength, p, 2); p += 2;
	pData = p; /* pData points current frame's data */
	if (msg_type == AP2HUB_READ || msg_type == HUB2AP_WRITE)
		p += chLength;	/* now p points next frame */

	nDataLen = q - pData;

	/* wait until we receive full frame */
	while (q < p && q < rBuff+sizeof(rBuff)) {
		iRet = bbd_pull_packet(q, rBuff+sizeof(rBuff)-q,
					BBD_PULL_TIMEOUT);
		if (iRet <= 0) {
			pr_err("[SSP]: %s bbd_pull_packet fail 2!! (iRet=%d)\n", __func__, iRet);
			return;
		}
		q += iRet;
		nDataLen += iRet;
	}

	switch (msg_type) {
	case AP2HUB_READ:
	case AP2HUB_WRITE:
		mutex_lock(&data->pending_mutex);
		if (!list_empty(&data->pending_list)) {
			struct ssp_msg *msg, *n;
			bool found = false;

			list_for_each_entry_safe(msg, n, &data->pending_list, list) {
				if (msg->options == msg_options) {
					list_del(&msg->list);
					found = true;
					break;
				}
			}

			if (!found) {
				pr_err("[SSP]: %s %d - Not match error\n",
					__func__, msg_options);
				goto exit;
			}

			if (msg->dead && !msg->free_buffer) {
				msg->buffer = kzalloc(msg->length, GFP_KERNEL);
				msg->free_buffer = 1;
			} /* For dead msg, make a temporary buffer to read. */

			if (msg->buffer == NULL) {
				pr_err("[SSPBBD]: %s() : msg->buffer is NULL\n",
					__func__);
				goto exit;
			}
			if (msg_type == AP2HUB_READ) {
				if (nDataLen <= 0) {
					dprint("Waiting 2nd message...(msg=%pK, length=%d)\n",
						msg, msg->length);
					iRet = bbd_pull_packet(msg->buffer, msg->length,
								BBD_PULL_TIMEOUT);
					dprint("Received 2nd message. (iRet=%d)\n", iRet);
				} else {
					memcpy(msg->buffer, pData, msg->length);
					nDataLen -= msg->length;
				}
				DEBUG_SHOW_HEX_RECV(msg->buffer, msg->length);
			}
			if (msg_type == AP2HUB_WRITE) {
				iRet = bbd_send_packet(msg->buffer, msg->length);
				if (iRet <= 0) {
					pr_err("[SSP]: %s bbd_send_packet fail!!(AP2HUB_WRITE)\n",
						 __func__);
					goto exit;
				}

				DEBUG_SHOW_HEX_SEND(msg->buffer, msg->length);

				if (msg_options & AP2HUB_RETURN) {
					msg->options = AP2HUB_READ | AP2HUB_RETURN;
					msg->length = 1;
					list_add_tail(&msg->list, &data->pending_list);
					goto exit;
				}
			}
			if (msg->done != NULL && !completion_done(msg->done)) {
				dprint("complete(mg->done)\n");
				complete(msg->done);
			}
			if (msg->dead_hook != NULL)
				*(msg->dead_hook) = true;

			clean_msg(msg);
		} else
			pr_err("[SSP]List empty error(%d)\n", msg_type);
exit:
		mutex_unlock(&data->pending_mutex);
		break;
	case HUB2AP_WRITE:
		{
		char *buffer = kzalloc(chLength, GFP_KERNEL);

		if (nDataLen <= 0) {
			dprint("Waiting 2nd message...(chLength=%d)\n", chLength);
			iRet = bbd_pull_packet(buffer, chLength, BBD_PULL_TIMEOUT);
			dprint("Received 2nd message. (iRet=%d)\n",  iRet);
		} else {
			memcpy(buffer, pData, chLength);
			iRet = chLength;
		}
		DEBUG_SHOW_HEX_RECV(buffer, chLength);
		if (iRet < 0)
			pr_err("[SSP] %s bbd_pull_packet fail.(iRet=%d)\n", __func__, iRet);
		else {
			timestamp = get_current_timestamp();
			data->timestamp = timestamp;
			parse_dataframe(data, buffer, chLength);
		}
		kfree(buffer);
		break;
		}
	default:
		pr_err("[SSP]No type error(%d)\n", msg_type);
		break;
	}

	if (iRet < 0)
		pr_err("[SSP]: %s - MSG2SSP_SSD error %d\n", __func__, iRet);

	if (p < q)
		goto process_one;
}

#define reset_ssp_pkt() \
do { \
	ssp_pkt.rxlen = 0; \
	ssp_pkt.required = 4; \
	ssp_pkt.state = WAITFOR_PKT_HEADER; \
} while (0)

static inline struct ssp_msg *bbd_find_ssp_msg(struct ssp_data *data)
{
	struct ssp_msg *msg, *n;
	bool found = false;

	mutex_lock(&data->pending_mutex);
	if (list_empty(&data->pending_list)) {
		pr_err("[SSP] list empty error!\n");
	    mutex_unlock(&data->pending_mutex);
		goto errexit;
	}

	list_for_each_entry_safe(msg, n, &data->pending_list, list) {
		if (msg->options == ssp_pkt.opts) {
			list_del(&msg->list);
			found = true;
			break;
		}
	}
	mutex_unlock(&data->pending_mutex);

	if (!found) {
		pr_err("[SSP] %s %d - Not match error\n", __func__, ssp_pkt.opts);
		goto errexit;
	}

	/* For dead msg, make a temporary buffer to read. */
	if (msg->dead && !msg->free_buffer) {
		msg->buffer = kzalloc(msg->length, GFP_KERNEL);
		msg->free_buffer = 1;
	}
	if (msg->buffer == NULL) {
		pr_err("[SSPBBD]: %s() : msg->buffer is NULL\n", __func__);
		goto errexit;
	} else if (msg->length <= 0) {
		pr_err("[SSPBBD]: %s() : msg->length is less than 0\n", __func__);
		goto errexit;
	}
	return msg;

errexit:
	pr_err("[SSPBBD] %s opts:%d, state:%d, type:%d\n", __func__,
			ssp_pkt.opts, ssp_pkt.state, ssp_pkt.type);
	print_hex_dump(KERN_INFO, "[SSPBBD]: ",
			DUMP_PREFIX_NONE, 16, 1, ssp_pkt.buf, 4, true);
	reset_ssp_pkt();

	return NULL;
}

static inline void bbd_complete_ssp_msg(struct ssp_data *data, struct ssp_msg *msg)
{
	if (msg->done != NULL && !completion_done(msg->done)) {
		dprint("complete(mg->done)\n");
		complete(msg->done);
	}
	if (msg->dead_hook != NULL)
		*(msg->dead_hook) = true;

	clean_msg(msg);
}

static inline void bbd_send_timestamp(void)
{
		struct ssp_msg msg;
		unsigned char *bmsg = kzalloc(SSP_INSTRUCTION_PACKET + sizeof(s64), GFP_KERNEL);
		struct timespec curr_ts = ktime_to_timespec(ktime_get_boottime());
		s64 timestamp = timespec_to_ns(&curr_ts);

		memset(&msg, 0, sizeof(struct ssp_msg));
		msg.cmd = MSG2SSP_INST_CURRENT_TIMESTAMP; //you should modify this to proper command
		msg.options = AP2HUB_WRITE;
		msg.length = sizeof(s64);

		memcpy(bmsg, &msg, SSP_INSTRUCTION_PACKET);
		memcpy(bmsg + SSP_INSTRUCTION_PACKET, &timestamp, sizeof(s64));

		bbd_send_packet(bmsg, SSP_INSTRUCTION_PACKET + sizeof(s64));

		kfree(bmsg);
}

static int count = 1;

int callback_bbd_on_packet(void *ssh_data, const char *buf, size_t size)
{
	struct ssp_data *data = (struct ssp_data *)ssh_data;
	/*
	 *static char *str_state[] = {
	 *        "WAITFOR_PKT_HEADER",
	 *        "WAITFOR_PKT_COMPLETE"
	 *};
	 */

	int idx = 0;
	struct ssp_msg *msg;

	   /*
	    *printk("%s() sensor time delta:%lld\n", __func__,
	    *             get_sensor_time_delta_us());
	    */
	while (idx < size) {
		s32 remain = size - idx;
		s32 required = 0;

		/*
		 *printk("[SSPBBD] %s rxlen:%d, required:%d, remain:%d\n",
		 *        str_state[ssp_pkt.state], ssp_pkt.rxlen,
		 *        ssp_pkt.required, remain);
		 */

		required = (remain < ssp_pkt.required) ?
				remain : ssp_pkt.required;

		//BUG_ON(ssp_pkt.rxlen + required >= MAX_SSP_DATA_SIZE);
		if (ssp_pkt.rxlen + required >= MAX_SSP_DATA_SIZE)
			return -1;

		memcpy(&ssp_pkt.buf[ssp_pkt.rxlen], buf + idx, required);
		ssp_pkt.rxlen += required;
		ssp_pkt.required -= required;
		idx += required;

		//BUG_ON(ssp_pkt.required < 0);
		if (ssp_pkt.required)
			continue;

		switch (ssp_pkt.state) {
		case WAITFOR_PKT_HEADER:
			/* header completed */
			DEBUG_SHOW_HEX_RECV(ssp_pkt.buf, 4);
			memcpy(&ssp_pkt.opts, ssp_pkt.buf, 2);
			ssp_pkt.type = ssp_pkt.opts & SSP_SPI_MASK;

			switch (ssp_pkt.type) {
			case AP2HUB_READ:
				msg = bbd_find_ssp_msg(data);
				if (!msg)
					return -1;

				ssp_pkt.state = WAITFOR_PKT_COMPLETE;
				ssp_pkt.msg = msg;
				ssp_pkt.required = msg->length;
				break;
			case HUB2AP_WRITE:
				ssp_pkt.state = WAITFOR_PKT_COMPLETE;
				memcpy(&ssp_pkt.required, &ssp_pkt.buf[2], 2);
				if (count++ % 3 == 0)
					bbd_send_timestamp();
				break;
			case AP2HUB_WRITE:
				msg = bbd_find_ssp_msg(data);
				if (!msg)
					return -1;

				reset_ssp_pkt();
				/*
				 * Nuxel: in peer mode this "AP2HUB_WRITE" frame is the
				 * hub acknowledging a write it already executed, so do
				 * not resend its payload (that would duplicate the
				 * command).  Vendor mode keeps the original resend.
				 */
				if (!bbd_nuxel_peer_active() &&
				    bbd_send_packet(msg->buffer, msg->length) < 0) {
					pr_err("[SSP]: %s bbd_send_packet failed(AP2HUB_WRITE)\n", __func__);
                    break;
				}
				DEBUG_SHOW_HEX_SEND(msg->buffer, msg->length);
                mutex_lock(&data->pending_mutex);
				if (ssp_pkt.opts & AP2HUB_RETURN) {
					msg->options = AP2HUB_READ | AP2HUB_RETURN;
					msg->length = 1;
					list_add_tail(&msg->list, &data->pending_list);
				}
                else
                {
				    bbd_complete_ssp_msg(data, msg);
                }
                mutex_unlock(&data->pending_mutex);
				break;
			default:
				pr_err("[SSP]No type error(%d)\n", ssp_pkt.type);
				print_hex_dump(KERN_INFO, "[SSP] : ",
						DUMP_PREFIX_NONE, 16, 1, ssp_pkt.buf, 4, true);
				reset_ssp_pkt();
				return -1;
			}
			ssp_pkt.rxlen = 0;
			break;
		case WAITFOR_PKT_COMPLETE:
			/* packet completed!! */
			switch (ssp_pkt.type) {
			case AP2HUB_READ:
				//BUG_ON(ssp_pkt.msg == NULL);
				//BUG_ON(ssp_pkt.rxlen != ssp_pkt.msg->length);
				if (ssp_pkt.msg != NULL) {
                    mutex_lock(&data->pending_mutex);

					memcpy(ssp_pkt.msg->buffer, ssp_pkt.buf, ssp_pkt.rxlen);
					bbd_complete_ssp_msg(data, ssp_pkt.msg);

                    mutex_unlock(&data->pending_mutex);
					ssp_pkt.msg = NULL;
				}
				break;
			case HUB2AP_WRITE:
				DEBUG_SHOW_HEX_RECV(ssp_pkt.buf, ssp_pkt.rxlen);
				data->timestamp = get_current_timestamp();
				parse_dataframe(data, ssp_pkt.buf, ssp_pkt.rxlen);
				break;
			default:
				BUG_ON(true);
				break;
			}
			reset_ssp_pkt();
			break;
		}
	}
	return 0;
}
