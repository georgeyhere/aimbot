#include "video.h"

#include "xparameters.h"
#include "xstatus.h"

u8 frames[FRAME_COUNT][FRAME_BYTES] __attribute__((aligned(64)));

int video_init(Video *video)
{
    XAxiVdma_Config *vdma = XAxiVdma_LookupConfig(XPAR_AXI_VDMA_0_BASEADDR);
    if (!vdma || XAxiVdma_CfgInitialize(&video->vdma, vdma, vdma->BaseAddress) != XST_SUCCESS)
        return XST_FAILURE;

    XVtc_Config *vtc = XVtc_LookupConfig(XPAR_XVTC_0_BASEADDR);
    if (!vtc || XVtc_CfgInitialize(&video->vtc, vtc, vtc->BaseAddress) != XST_SUCCESS)
        return XST_FAILURE;

    XV_tpg_Config *tpg = XV_tpg_LookupConfig(XPAR_V_TPG_0_BASEADDR);
    if (!tpg || XV_tpg_CfgInitialize(&video->tpg, tpg, tpg->BaseAddress) != XST_SUCCESS)
        return XST_FAILURE;

    return XST_SUCCESS;
}

static int start_vdma_channel(XAxiVdma *vdma, u16 direction)
{
    /* Genlock keeps the reader off the frame that is being written. */
    XAxiVdma_DmaSetup setup = {
        .VertSizeInput = VIDEO_HEIGHT,
        .HoriSizeInput = FRAME_STRIDE,
        .Stride = FRAME_STRIDE,
        .EnableCircularBuf = 1,
        .EnableSync = 1,
    };
    UINTPTR addresses[FRAME_COUNT];
    int status;

    for (int i = 0; i < FRAME_COUNT; i++)
        addresses[i] = (UINTPTR)frames[i];

    status = XAxiVdma_DmaConfig(vdma, direction, &setup);
    if (status == XST_SUCCESS)
        status = XAxiVdma_GenLockSourceSelect(vdma, XAXIVDMA_INTERNAL_GENLOCK, direction);
    if (status == XST_SUCCESS)
        status = XAxiVdma_DmaSetBufferAddr(vdma, direction, addresses);
    if (status == XST_SUCCESS)
        status = XAxiVdma_DmaStart(vdma, direction);
    return status;
}

static void start_vtc(XVtc *vtc)
{
    XVtc_Timing timing;
    /* Take every setting from the generator registers, none from the detector. */
    XVtc_SourceSelect source = {
        .FieldIdPolSrc = 1,
        .ActiveChromaPolSrc = 1,
        .ActiveVideoPolSrc = 1,
        .HSyncPolSrc = 1,
        .VSyncPolSrc = 1,
        .HBlankPolSrc = 1,
        .VBlankPolSrc = 1,
        .VChromaSrc = 1,
        .VActiveSrc = 1,
        .VBackPorchSrc = 1,
        .VSyncSrc = 1,
        .VFrontPorchSrc = 1,
        .VTotalSrc = 1,
        .HActiveSrc = 1,
        .HBackPorchSrc = 1,
        .HSyncSrc = 1,
        .HFrontPorchSrc = 1,
        .HTotalSrc = 1,
    };

    XVtc_ConvVideoMode2Timing(vtc, XVTC_VMODE_720P, &timing);
    XVtc_SetGeneratorTiming(vtc, &timing);
    XVtc_SetSource(vtc, &source);
    XVtc_RegUpdateEnable(vtc);
    XVtc_EnableGenerator(vtc);
    XVtc_Enable(vtc);
}

static void start_tpg(XV_tpg *tpg)
{
    XV_tpg_Set_height(tpg, VIDEO_HEIGHT);
    XV_tpg_Set_width(tpg, VIDEO_WIDTH);
    XV_tpg_Set_colorFormat(tpg, 0); /* RGB */
    XV_tpg_Set_bckgndId(tpg, XTPG_BKGND_COLOR_BARS);
    XV_tpg_Set_ovrlayId(tpg, 0);
    XV_tpg_Set_enableInput(tpg, 0);
    XV_tpg_EnableAutoRestart(tpg);
    XV_tpg_Start(tpg);
}

int video_start(Video *video)
{
    /* The source goes last, so that everything after it is ready for the first frame. */
    if (start_vdma_channel(&video->vdma, XAXIVDMA_WRITE) != XST_SUCCESS ||
        start_vdma_channel(&video->vdma, XAXIVDMA_READ) != XST_SUCCESS)
        return XST_FAILURE;
    start_vtc(&video->vtc);
    start_tpg(&video->tpg);
    return XST_SUCCESS;
}
