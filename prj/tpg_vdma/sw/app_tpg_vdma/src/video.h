#ifndef VIDEO_H
#define VIDEO_H

#include "xaxivdma.h"
#include "xil_types.h"
#include "xv_tpg.h"
#include "xvtc.h"

/* The pixel clock is fixed in the hardware design (74.25 MHz), so the mode is too. */
#define VIDEO_WIDTH 1280
#define VIDEO_HEIGHT 720
#define VIDEO_FPS 60
#define BYTES_PER_PIXEL 3
#define FRAME_STRIDE (VIDEO_WIDTH * BYTES_PER_PIXEL)
#define FRAME_BYTES (FRAME_STRIDE * VIDEO_HEIGHT)
#define FRAME_COUNT 3

typedef struct {
    XV_tpg tpg;
    XAxiVdma vdma;
    XVtc vtc;
} Video;

/* Filled by the TPG and read out to HDMI. */
extern u8 frames[FRAME_COUNT][FRAME_BYTES];

/* Finds and initializes the TPG, VDMA and VTC. */
int video_init(Video *video);

/* Starts colour bars: TPG -> VDMA -> memory -> VDMA -> HDMI. */
int video_start(Video *video);

#endif
