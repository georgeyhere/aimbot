/*
 * Shows colour bars on HDMI, then checks the video path and reports on the console.
 *
 * prj/tpg_vdma/tests/ reads the report. Keep the check names and the last
 * line in step with it. The video keeps running after main returns.
 */

#include <string.h>

#include "sleep.h"
#include "video.h"
#include "xgpiops.h"
#include "xil_cache.h"
#include "xil_printf.h"
#include "xparameters.h"
#include "xstatus.h"
#include "xiltimer.h"

#define LOCKED_PIN 54 /* EMIO GPIO 0: "locked" from the AXI4-Stream to Video Out block */
#define SETTLE_US 500000
#define MEASURED_FRAMES 120
#define MEASURE_TIMEOUT_S 5
#define UNWRITTEN 0xA5 /* not a byte that colour bars contain */

typedef struct {
    int complete;      /* MEASURED_FRAMES were sent before the timeout */
    u32 centihertz;    /* rate of frames sent to HDMI, in 0.01 Hz */
    u32 written;       /* frames the TPG wrote to memory meanwhile */
    u32 samples;       /* times the lock signal was read */
    u32 unlocked;      /* times it was low */
} Measurement;

static int checks, passed;

/* Prints the start of a report line. The caller adds the details and the newline. */
static void report(const char *name, int ok)
{
    checks++;
    passed += ok;
    xil_printf("[%s] %s: ", ok ? "PASS" : "FAIL", name);
}

static int finish(void)
{
    xil_printf("Self-test finished: %d of %d checks passed\r\n", passed, checks);
    return passed == checks ? XST_SUCCESS : XST_FAILURE;
}

/* Memory survives a reload, so make sure bars from an earlier run cannot pass. */
static void clear_frames(void)
{
    memset(frames, UNWRITTEN, sizeof(frames));
    Xil_DCacheFlushRange((INTPTR)frames, sizeof(frames));
}

static int frame_done(XAxiVdma *vdma, u16 direction)
{
    if (!(XAxiVdma_IntrGetPending(vdma, direction) & XAXIVDMA_IXR_FRMCNT_MASK))
        return 0;
    XAxiVdma_IntrClear(vdma, XAXIVDMA_IXR_FRMCNT_MASK, direction);
    return 1;
}

static Measurement measure(Video *video, XGpioPs *gpio)
{
    Measurement m = {0};
    XTime begin, first = 0, now;
    u32 sent = 0;

    frame_done(&video->vdma, XAXIVDMA_READ);
    frame_done(&video->vdma, XAXIVDMA_WRITE);
    XTime_GetTime(&begin);
    do {
        XTime_GetTime(&now);
        if (frame_done(&video->vdma, XAXIVDMA_READ)) {
            if (sent++ == 0)
                first = now;
        }
        m.written += frame_done(&video->vdma, XAXIVDMA_WRITE);
        m.samples++;
        m.unlocked += !XGpioPs_ReadPin(gpio, LOCKED_PIN);
    } while (sent <= MEASURED_FRAMES && now - begin < (XTime)MEASURE_TIMEOUT_S * COUNTS_PER_SECOND);

    m.complete = sent > MEASURED_FRAMES;
    if (m.complete)
        m.centihertz = (u32)((u64)MEASURED_FRAMES * 100 * COUNTS_PER_SECOND / (now - first));
    return m;
}

/* Returns the number of wrong pixels in a frame. */
static u32 count_wrong_pixels(const u8 *frame)
{
    /* Bytes are in memory order: green, blue, red. */
    static const u8 bars[8][BYTES_PER_PIXEL] = {
        {0xFF, 0xFF, 0xFF}, /* white */
        {0xFF, 0x00, 0xFF}, /* yellow */
        {0xFF, 0xFF, 0x00}, /* cyan */
        {0xFF, 0x00, 0x00}, /* green */
        {0x00, 0xFF, 0xFF}, /* magenta */
        {0x00, 0x00, 0xFF}, /* red */
        {0x00, 0xFF, 0x00}, /* blue */
        {0x00, 0x00, 0x00}, /* black */
    };
    u32 wrong = 0;

    Xil_DCacheInvalidateRange((INTPTR)frame, FRAME_BYTES);
    for (int y = 0; y < VIDEO_HEIGHT; y++) {
        for (int x = 0; x < VIDEO_WIDTH; x++, frame += BYTES_PER_PIXEL) {
            const u8 *bar = bars[x / (VIDEO_WIDTH / 8)];
            wrong += frame[0] != bar[0] || frame[1] != bar[1] || frame[2] != bar[2];
        }
    }
    return wrong;
}

int main(void)
{
    static Video video;
    static XGpioPs gpio;

    xil_printf("\r\ntpg_vdma self-test: %dx%d at %d Hz\r\n", VIDEO_WIDTH, VIDEO_HEIGHT, VIDEO_FPS);

    XGpioPs_Config *gpio_config = XGpioPs_LookupConfig(XPAR_XGPIOPS_0_BASEADDR);
    int ok = gpio_config && XGpioPs_CfgInitialize(&gpio, gpio_config, gpio_config->BaseAddr) == XST_SUCCESS &&
             video_init(&video) == XST_SUCCESS;
    if (ok) {
        clear_frames();
        ok = video_start(&video) == XST_SUCCESS;
    }
    report("start", ok);
    xil_printf("TPG, VDMA and VTC %s\r\n", ok ? "configured" : "could not be configured");
    if (!ok)
        return finish();

    /* Ignore errors from the first, partial frames. */
    usleep(SETTLE_US);
    XAxiVdma_ClearDmaChannelErrors(&video.vdma, XAXIVDMA_WRITE, XAXIVDMA_SR_ERR_ALL_MASK);
    XAxiVdma_ClearDmaChannelErrors(&video.vdma, XAXIVDMA_READ, XAXIVDMA_SR_ERR_ALL_MASK);
    XVtc_IntrClear(&video.vtc, XVTC_IXR_G_ALL_MASK);

    Measurement m = measure(&video, &gpio);
    int generator = (XVtc_StatusGetPending(&video.vtc) & XVTC_IXR_G_AV_MASK) != 0;

    report("running", generator && m.written > 0);
    xil_printf("timing generator %s, %d frames written to memory\r\n", generator ? "active" : "stopped", m.written);

    report("lock", m.unlocked == 0);
    xil_printf("video output unlocked in %d of %d samples\r\n", m.unlocked, m.samples);

    u32 expected = VIDEO_FPS * 100;
    report("frame-rate", m.complete && m.centihertz >= expected - 30 && m.centihertz <= expected + 30);
    if (m.complete)
        xil_printf("%d.%02d Hz to HDMI\r\n", m.centihertz / 100, m.centihertz % 100);
    else
        xil_printf("fewer than %d frames to HDMI in %d s\r\n", MEASURED_FRAMES, MEASURE_TIMEOUT_S);

    u32 wrong[FRAME_COUNT];
    for (int i = 0; i < FRAME_COUNT; i++)
        wrong[i] = count_wrong_pixels(frames[i]);
    report("frames", !wrong[0] && !wrong[1] && !wrong[2]);
    xil_printf("wrong pixels per buffer: %d, %d, %d\r\n", wrong[0], wrong[1], wrong[2]);

    int write_errors = XAxiVdma_GetDmaChannelErrors(&video.vdma, XAXIVDMA_WRITE);
    int read_errors = XAxiVdma_GetDmaChannelErrors(&video.vdma, XAXIVDMA_READ);
    report("vdma-errors", !write_errors && !read_errors);
    xil_printf("write 0x%x, read 0x%x\r\n", write_errors, read_errors);

    return finish();
}
