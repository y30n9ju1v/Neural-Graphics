#!/usr/bin/env python3
"""courtyard_lab: Runnable CPU-fast End-to-End Interface Smoke Harness (NumPy).

Verifies the shared (B, C, H, W) linear HDR & backward-motion conventions
connecting the Neural Graphics modules described in Appendix A:
  1. Render budget calculation (1080p vs 4K)
  2. Latent neural texture decode (NTC proxy) -> Albedo + Roughness
  3. 1 spp noisy HDR lighting + albedo demodulation -> Vectorized edge-aware KPCN denoise -> Remodulate
  4. Bidirectional occlusion-aware mid-frame interpolation (VFI proxy, frame_a != frame_b, non-zero flow)
  5. Final PSNR & Edge MAE verification
"""

from __future__ import annotations

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def render_budget_report(w: int, h: int, spp: int = 1, bounces: int = 2) -> dict:
    pixels = w * h
    rays_per_frame = pixels * spp * bounces
    return {"resolution": f"{w}x{h}", "pixels": pixels, "rays_per_frame": rays_per_frame}


def decode_ntc_latent_grid(
    latent_grid: np.ndarray, out_h: int, out_w: int
) -> tuple[np.ndarray, np.ndarray]:
    """Decode a coarse (B, 4, gH, gW) quantized latent grid via bilinear sampling + linear head.

    Returns:
        albedo: (B, 3, out_h, out_w) in [0.15, 0.90]
        roughness: (B, 1, out_h, out_w) in [0.05, 1.0]
    """
    B, C, gH, gW = latent_grid.shape
    assert C == 4, "Expected 4-channel latent grid (3 albedo + 1 roughness proxy)"
    # Uniform int8-like quantization proxy (step=0.05)
    q_grid = np.clip(np.round(latent_grid / 0.05), -127.0, 127.0) * 0.05

    ys = np.linspace(0.0, gH - 1, out_h)
    xs = np.linspace(0.0, gW - 1, out_w)
    y0 = np.floor(ys).astype(np.int64)
    x0 = np.floor(xs).astype(np.int64)
    y1 = np.minimum(y0 + 1, gH - 1)
    x1 = np.minimum(x0 + 1, gW - 1)
    wy = (ys - y0)[None, None, :, None]
    wx = (xs - x0)[None, None, None, :]

    f00 = q_grid[:, :, y0[:, None], x0[None, :]]
    f01 = q_grid[:, :, y0[:, None], x1[None, :]]
    f10 = q_grid[:, :, y1[:, None], x0[None, :]]
    f11 = q_grid[:, :, y1[:, None], x1[None, :]]
    feat = (1.0 - wy) * ((1.0 - wx) * f00 + wx * f01) + wy * ((1.0 - wx) * f10 + wx * f11)

    # Sigmoid-mapped physical albedo & roughness channels
    sig = 1.0 / (1.0 + np.exp(-feat))
    albedo = 0.15 + 0.75 * sig[:, :3]
    roughness = 0.05 + 0.95 * sig[:, 3:4]
    return albedo.astype(np.float32), roughness.astype(np.float32)


def demodulate_and_kpcn_denoise(
    noisy_hdr: np.ndarray, albedo: np.ndarray, depth: np.ndarray
) -> np.ndarray:
    """(B, 3, H, W) safe albedo demodulation + vectorized 5x5 depth-guided softmax kernel denoise."""
    # Protect dark surfaces (albedo <= 0.05) from division blow-up during demodulation
    denom = np.where(albedo > 0.05, albedo, 1.0)
    demod = noisy_hdr / denom

    # Vectorized 5x5 sliding window (no nested Python loops)
    p_demod = np.pad(demod, ((0, 0), (0, 0), (2, 2), (2, 2)), mode="edge")
    p_depth = np.pad(depth, ((0, 0), (0, 0), (2, 2), (2, 2)), mode="edge")
    # sliding_window_view over (H, W) -> (B, C, H, W, 5, 5)
    patches_i = sliding_window_view(p_demod, (5, 5), axis=(-2, -1))
    patches_d = sliding_window_view(p_depth, (5, 5), axis=(-2, -1))

    d0 = depth[..., None, None]  # (B, 1, H, W, 1, 1)
    logits = -((patches_d - d0) ** 2) / 0.12
    logits = logits - np.max(logits, axis=(-2, -1), keepdims=True)
    w = np.exp(logits)
    w /= np.sum(w, axis=(-2, -1), keepdims=True)

    out = np.sum(w * patches_i, axis=(-2, -1))
    # Clamp only after reconstruction to preserve unbiased zero-mean noise averaging before filtering
    return np.clip(out * denom, 0.0, None)


def backward_warp_numpy(img: np.ndarray, flow_px: np.ndarray) -> np.ndarray:
    """Bilinear backward warp for (B, C, H, W) image using pixel offset flow_px (B, 2, H, W)."""
    B, C, H, W = img.shape
    yy, xx = np.meshgrid(np.arange(H, dtype=np.float32), np.arange(W, dtype=np.float32), indexing="ij")
    src_x = np.clip(xx[None, :, :] + flow_px[:, 0], 0.0, W - 1.0)
    src_y = np.clip(yy[None, :, :] + flow_px[:, 1], 0.0, H - 1.0)

    x0 = np.floor(src_x).astype(np.int64)
    y0 = np.floor(src_y).astype(np.int64)
    x1 = np.minimum(x0 + 1, W - 1)
    y1 = np.minimum(y0 + 1, H - 1)
    wx = (src_x - x0)[:, None, :, :]
    wy = (src_y - y0)[:, None, :, :]

    out = np.empty_like(img)
    for b in range(B):
        i00 = img[b][:, y0[b], x0[b]]
        i01 = img[b][:, y0[b], x1[b]]
        i10 = img[b][:, y1[b], x0[b]]
        i11 = img[b][:, y1[b], x1[b]]
        out[b] = (1.0 - wy[b]) * ((1.0 - wx[b]) * i00 + wx[b] * i01) + wy[b] * (
            (1.0 - wx[b]) * i10 + wx[b] * i11
        )
    return out


def bidirectional_vfi_occlusion_blend(
    frame_a: np.ndarray,
    frame_b: np.ndarray,
    flow_ab: np.ndarray,
    flow_ba: np.ndarray,
    t: float = 0.5,
) -> tuple[np.ndarray, np.ndarray]:
    """Motion-vector backward warping + forward-backward consistency occlusion mask."""
    warp_a = backward_warp_numpy(frame_a, -t * flow_ab)
    warp_b = backward_warp_numpy(frame_b, -(1.0 - t) * flow_ba)
    # Forward-backward flow consistency error
    fb_err = np.linalg.norm(flow_ab + backward_warp_numpy(flow_ba, flow_ab), axis=1, keepdims=True)
    occ_mask = 1.0 / (1.0 + np.exp(-2.0 * (fb_err - 0.5)))
    w_a = (1.0 - t) * (1.0 - occ_mask) + 0.5 * occ_mask
    mid_frame = w_a * warp_a + (1.0 - w_a) * warp_b
    return mid_frame, occ_mask


def compute_edge_mae(pred: np.ndarray, target: np.ndarray, depth: np.ndarray) -> float:
    """Compute Mean Absolute Error strictly along depth-discontinuity edges."""
    grad_x = np.abs(depth[:, :, :, 1:] - depth[:, :, :, :-1])
    edge_mask = np.zeros_like(depth, dtype=bool)
    edge_mask[:, :, :, :-1] |= grad_x > 0.5
    edge_mask[:, :, :, 1:] |= grad_x > 0.5
    edge_mask_3 = np.broadcast_to(edge_mask, pred.shape)
    return float(np.mean(np.abs(pred[edge_mask_3] - target[edge_mask_3])))


def main() -> None:
    rng = np.random.default_rng(42)

    # [1] Render budget calculation (1080p vs 4K)
    b1080 = render_budget_report(1920, 1080, spp=1, bounces=2)
    b4k = render_budget_report(3840, 2160, spp=1, bounces=2)
    print(
        f"[1] 4K Budget: {b4k['pixels']:,} px, {b4k['rays_per_frame']:,} rays/frame "
        f"(vs 1080p: {b1080['pixels']:,} px, {b4k['pixels'] // b1080['pixels']}x)"
    )

    # [2] NTC latent grid decode proxy -> Albedo + Roughness
    B, H, W = 1, 32, 32
    latent = np.zeros((B, 4, 8, 8), dtype=np.float32)
    latent[:, :3, :, :4] = 1.8    # sunlit brick wall side (higher albedo)
    latent[:, :3, :, 4:] = -0.8   # shaded courtyard stone side (lower albedo)
    latent[:, 3:, :, :4] = 0.6    # rougher brick
    latent[:, 3:, :, 4:] = -0.6   # smoother stone
    ntc_albedo, ntc_roughness = decode_ntc_latent_grid(latent, H, W)
    assert ntc_albedo.shape == (B, 3, H, W) and ntc_roughness.shape == (B, 1, H, W)
    assert float(ntc_albedo.min()) >= 0.0 and float(ntc_albedo.max()) <= 1.0
    assert float(ntc_roughness.min()) >= 0.05 and float(ntc_roughness.max()) <= 1.0
    print(
        f"[2] NTC Latent Decode: albedo={ntc_albedo.shape} "
        f"[{ntc_albedo.min():.2f}, {ntc_albedo.max():.2f}], "
        f"roughness={ntc_roughness.shape} [{ntc_roughness.min():.2f}, {ntc_roughness.max():.2f}]"
    )

    # [3] 1 spp noisy HDR lighting + albedo demodulation -> Vectorized KPCN denoise -> Remodulate
    xx = np.arange(W)[None, None, None, :]
    albedo = np.where(xx < 16, 0.80, 0.35).astype(np.float32) * np.ones((B, 3, H, W), dtype=np.float32)
    depth = np.where(xx < 16, 2.0, 5.0).astype(np.float32) * np.ones((B, 1, H, W), dtype=np.float32)
    gt_illum = np.where(xx < 16, 1.4, 0.6).astype(np.float32) * np.ones((B, 3, H, W), dtype=np.float32)
    gt_hdr = gt_illum * albedo

    # Keep zero-mean Gaussian noise unclipped before filtering to avoid positive-clipping bias
    noisy_hdr = gt_hdr + rng.normal(0.0, 0.16, size=gt_hdr.shape).astype(np.float32)
    denoised = demodulate_and_kpcn_denoise(noisy_hdr, albedo, depth)

    psnr_in = -10.0 * np.log10(max(float(np.mean((noisy_hdr - gt_hdr) ** 2)), 1e-10))
    psnr_out = -10.0 * np.log10(max(float(np.mean((denoised - gt_hdr) ** 2)), 1e-10))
    edge_mae_in = compute_edge_mae(noisy_hdr, gt_hdr, depth)
    edge_mae_out = compute_edge_mae(denoised, gt_hdr, depth)
    rmse_gain = 10.0 ** ((psnr_out - psnr_in) / 20.0)
    print(
        f"[3] KPCN Demod Denoise: PSNR {psnr_in:.2f} dB -> {psnr_out:.2f} dB "
        f"({rmse_gain:.1f}x RMSE reduction) | Edge MAE {edge_mae_in:.4f} -> {edge_mae_out:.4f}"
    )
    assert psnr_out > psnr_in + 5.0
    assert edge_mae_out < edge_mae_in * 0.5

    # [4] Bidirectional occlusion-aware mid-frame interpolation (real 2-frame shift, frame_a != frame_b)
    # Courtyard pillar edge shifts right by +2 px from frame_a (x=14) to frame_b (x=16); gt_mid is at x=15
    frame_a = np.where(xx < 14, 0.90, 0.20).astype(np.float32) * np.ones((B, 3, H, W), dtype=np.float32)
    gt_mid = np.where(xx < 15, 0.90, 0.20).astype(np.float32) * np.ones((B, 3, H, W), dtype=np.float32)
    frame_b = np.where(xx < 16, 0.90, 0.20).astype(np.float32) * np.ones((B, 3, H, W), dtype=np.float32)
    assert not np.allclose(frame_a, frame_b), "VFI frames must be distinct!"

    flow_ab = np.zeros((B, 2, H, W), dtype=np.float32)
    flow_ab[:, 0] = 2.0  # +2 px horizontal motion from frame_a -> frame_b
    flow_ba = -flow_ab

    naive_mid = 0.5 * (frame_a + frame_b)
    mid_frame, occ_mask = bidirectional_vfi_occlusion_blend(frame_a, frame_b, flow_ab, flow_ba, t=0.5)
    psnr_naive = -10.0 * np.log10(max(float(np.mean((naive_mid - gt_mid) ** 2)), 1e-10))
    psnr_vfi = -10.0 * np.log10(max(float(np.mean((mid_frame - gt_mid) ** 2)), 1e-10))
    assert mid_frame.shape == (B, 3, H, W)
    assert psnr_vfi > psnr_naive + 5.0, f"Warped VFI ({psnr_vfi:.2f} dB) did not beat naive blend ({psnr_naive:.2f} dB)"
    print(
        f"[4] VFI Mid-Frame (t=0.5): shape={mid_frame.shape} | "
        f"Naive PSNR={psnr_naive:.2f} dB -> Warped VFI PSNR={psnr_vfi:.2f} dB | "
        f"mean_occ={float(occ_mask.mean()):.3f} (OK)"
    )


if __name__ == "__main__":
    main()
