#!/usr/bin/env python3
"""
CMU 15-474/674 Neural Graphics Ultralearning Drills Verifier (Labs 1-3)
=======================================================================
Usage:
    python3 examples/verify_all_drills.py           # Run all 3 labs
    python3 examples/verify_all_drills.py --lab 1   # Run a specific lab
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print(
        "[ERROR] NumPy가 설치되어 있지 않습니다.\n"
        "프로젝트 가상환경을 활성화한 뒤 다시 실행하십시오:\n"
        "  macOS / Linux : source .venv/bin/activate\n"
        "  Windows (PS)  : .venv\\Scripts\\Activate.ps1\n"
        "  설치 명령     : pip install -r requirements.txt",
        file=sys.stderr,
    )
    raise SystemExit(1)

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False

ROOT = Path(__file__).resolve().parent.parent
PYTHON_BLOCK_RE = re.compile(r"\[source,\s*python[^\]]*\]\s*\n----\n(.*?)\n----", re.DOTALL)

# Unified numeric thresholds across labs and book text
INV_RENDER_MSE_THRESHOLD = 1e-4
BRDF_RECIPROCITY_TOL = 1e-6
IK_REACH_TOL = 1e-3
KPCN_WEIGHT_TOL = 1e-6
KPCN_CONST_TOL = 1e-5


def _load_lab_namespace(adoc_filename: str) -> dict:
    """Load function/class definitions from a lab .adoc file without running __main__ blocks."""
    path = ROOT / adoc_filename
    ns: dict = {"__name__": f"_lab_import_{path.stem}"}
    if not path.exists():
        return ns
    text = path.read_text(encoding="utf-8")
    for m in PYTHON_BLOCK_RE.finditer(text):
        code = m.group(1)
        exec(compile(code, f"{adoc_filename}", "exec"), ns)
    return ns


def verify_lab1() -> str:
    """Lab 1: NTC batch(B>1) & STE quantization, KPCN constant-field/range preservation, VFI warp."""
    print("[Lab 1] NTC 배치·STE 양자화, KPCN 상수장·범위 보존, VFI 워핑 드릴 검증...")
    if not HAS_TORCH:
        # NumPy invariant check only; PyTorch lab modules cannot be verified without torch
        rng = np.random.default_rng(0)
        logits = rng.normal(size=(9, 8, 8))
        e = np.exp(logits - logits.max(axis=0, keepdims=True))
        w = e / e.sum(axis=0, keepdims=True)
        assert np.allclose(w.sum(axis=0), 1.0, atol=KPCN_WEIGHT_TOL)
        const_val = 0.73
        out = (w * const_val).sum(axis=0)
        assert np.allclose(out, const_val, atol=KPCN_CONST_TOL)
        print(
            "  -> SKIP (PyTorch 미설치): NumPy KPCN 상수장 불변성만 확인됨. "
            "전체 Lab 1(NTC·KPCN·VFI) 검증은 `.venv` 활성화 후 실행하십시오."
        )
        return "SKIP"

    lab1 = _load_lab_namespace("L1-lab-realtime-ntc-and-denoising.adoc")
    MiniNeuralTexture = lab1["MiniNeuralTexture"]
    MiniKPCN = lab1["MiniKPCN"]
    backward_warp = lab1["backward_warp"]
    bidirectional_vfi_blend = lab1["bidirectional_vfi_blend"]

    torch.manual_seed(0)

    # 1) Mini-NTC: batch B=2 (>1) support, STE int8 gradient flow, albedo in [0,1], unit normal
    B, H, W = 2, 16, 16
    ys, xs = torch.meshgrid(torch.linspace(-1.0, 1.0, H), torch.linspace(-1.0, 1.0, W), indexing="ij")
    uv = torch.stack([xs, ys], dim=-1).unsqueeze(0).expand(B, -1, -1, -1)
    ntc = MiniNeuralTexture(grid_res=16, latent_ch=8, out_ch=6)
    pred = ntc(uv, quantize=True)
    assert pred.shape == (B, 6, H, W), f"Unexpected NTC output shape: {pred.shape}"
    assert (pred[:, :3] >= 0.0).all() and (pred[:, :3] <= 1.0).all(), "Albedo out of [0, 1]"
    norm_err = (pred[:, 3:6].norm(dim=1) - 1.0).abs().max().item()
    assert norm_err < 1e-5, f"Unit normal invariant violated: {norm_err}"
    loss = (pred ** 2).mean()
    loss.backward()
    assert ntc.grid_fine.grad is not None and torch.isfinite(ntc.grid_fine.grad).all()
    assert ntc.grid_fine.grad.abs().sum() > 0, "STE gradient did not flow to latent grid"

    # 2) Mini-KPCN: weight sum == 1 and boundary-inclusive constant-field preservation
    kpcn = MiniKPCN(in_ch=7, kernel_size=5)
    const_img = torch.full((B, 3, H, W), 0.42)
    gbuf = torch.randn(B, 4, H, W)
    denoised, weights = kpcn(const_img, gbuf)
    assert torch.allclose(weights.sum(dim=1), torch.ones(B, H, W), atol=KPCN_WEIGHT_TOL)
    assert torch.allclose(denoised, const_img, atol=KPCN_CONST_TOL)

    # 3) VFI: bidirectional backward warp + occlusion mask beats naive 50/50 blend
    def make_square(cx: float) -> torch.Tensor:
        yy, xx = torch.meshgrid(torch.arange(32).float(), torch.arange(32).float(), indexing="ij")
        sq = ((xx - cx).abs() <= 4.0) & ((yy - 16.0).abs() <= 4.0)
        return sq.float().view(1, 1, 32, 32).repeat(1, 3, 1, 1)

    f0, gt_mid, f1 = make_square(12.0), make_square(14.0), make_square(16.0)
    flow_01 = torch.zeros(1, 2, 32, 32)
    flow_01[:, 0] = 4.0
    vfi_mid, occ = bidirectional_vfi_blend(f0, f1, flow_01, -flow_01, t=0.5)
    assert vfi_mid.shape == (1, 3, 32, 32) and occ.shape == (1, 1, 32, 32)
    mse_naive = F.mse_loss(0.5 * (f0 + f1), gt_mid).item()
    mse_vfi = F.mse_loss(vfi_mid, gt_mid).item()
    assert mse_vfi < mse_naive * 0.1, f"VFI did not beat naive blend: {mse_vfi} vs {mse_naive}"
    _ = backward_warp

    print("  -> PASS: Mini-NTC(B=2·STE·단위법선), Mini-KPCN(상수장·가중치합=1), VFI(워핑·가림) 검증 완료.")
    return "PASS"


def verify_lab2() -> str:
    """Lab 2: Differentiable inverse rendering, 3DGS EWA projection & alpha blending, Neural BRDF."""
    print("[Lab 2] 역렌더링 수렴, 3DGS EWA 투영·알파 블렌딩, 뉴럴 BRDF 드릴 검증...")
    if not HAS_TORCH:
        rng = np.random.default_rng(1)
        wi = rng.normal(size=(32, 3))
        wo = rng.normal(size=(32, 3))
        f1 = np.concatenate([wi + wo, wi * wo], axis=-1)
        f2 = np.concatenate([wo + wi, wo * wi], axis=-1)
        assert np.allclose(f1, f2, atol=1e-7)
        print(
            "  -> SKIP (PyTorch 미설치): NumPy 대칭 BRDF 특징만 확인됨. "
            "전체 Lab 2(역렌더링·3DGS·BRDF) 검증은 `.venv` 활성화 후 실행하십시오."
        )
        return "SKIP"

    lab2 = _load_lab_namespace("L2-lab-inverse-rendering-and-neural-brdf.adoc")
    render_lambert_sphere = lab2["render_lambert_sphere"]
    inverse_render_demo = lab2["inverse_render_demo"]
    ReciprocalNeuralBRDF = lab2["ReciprocalNeuralBRDF"]
    project_3dgs_covariance = lab2["project_3dgs_covariance"]
    alpha_blend_front_to_back = lab2["alpha_blend_front_to_back"]
    mini_nerf_volume_render = lab2["mini_nerf_volume_render"]

    torch.manual_seed(42)

    # 1) Reciprocal Neural BRDF
    brdf = ReciprocalNeuralBRDF(hidden=32).eval()
    wi = F.normalize(torch.randn(64, 3), dim=-1)
    wo = F.normalize(torch.randn(64, 3), dim=-1)
    with torch.no_grad():
        brdf_io = brdf(wi, wo)
        brdf_oi = brdf(wo, wi)
    assert torch.allclose(brdf_io, brdf_oi, atol=BRDF_RECIPROCITY_TOL), "Helmholtz reciprocity violated!"
    assert (brdf_io >= 0.0).all(), "BRDF non-negativity violated!"

    # 2) Differentiable Lambertian inverse rendering (unified threshold < 1e-4)
    ys, xs = torch.meshgrid(torch.linspace(-1.0, 1.0, 24), torch.linspace(-1.0, 1.0, 24), indexing="ij")
    r2 = xs ** 2 + ys ** 2
    mask = (r2 <= 0.9).float().unsqueeze(-1)
    zs = torch.sqrt(torch.clamp(1.0 - r2, min=1e-6))
    normals = F.normalize(torch.stack([xs, ys, zs], dim=-1), dim=-1)
    gt_albedo = torch.tensor([0.80, 0.30, 0.20])
    gt_light = F.normalize(torch.tensor([0.40, -0.30, 0.85]), dim=-1)
    target = render_lambert_sphere(normals, mask, gt_albedo, gt_light)

    est_albedo, est_light, final_mse = inverse_render_demo(normals, mask, target, steps=200, lr=0.05)
    assert final_mse < INV_RENDER_MSE_THRESHOLD, (
        f"Inverse rendering did not meet unified threshold ({INV_RENDER_MSE_THRESHOLD:.1e}): {final_mse:.2e}"
    )
    assert (est_albedo >= 0.0).all() and (est_albedo <= 1.0).all()
    assert abs(est_light.norm().item() - 1.0) < 1e-5

    # 3) 3DGS EWA covariance projection + front-to-back alpha blending + mini-NeRF volume render
    means = torch.tensor([[0.0, 0.0, 2.0], [0.4, -0.2, 3.0], [-0.3, 0.25, 4.0]])
    scales = torch.tensor([[0.12, 0.08, 0.10], [0.20, 0.15, 0.10], [0.18, 0.18, 0.12]])
    rot = torch.eye(3).unsqueeze(0).repeat(3, 1, 1)
    cov2d, radii = project_3dgs_covariance(means, scales, rot, fx=64.0, fy=64.0)
    dets = cov2d[:, 0, 0] * cov2d[:, 1, 1] - cov2d[:, 0, 1] * cov2d[:, 1, 0]
    traces = cov2d[:, 0, 0] + cov2d[:, 1, 1]
    assert (dets > 0).all() and (traces > 0).all() and torch.isfinite(radii).all() and (radii > 0).all()

    splat_colors = torch.tensor([[1.0, 0.2, 0.2], [0.2, 1.0, 0.2], [0.2, 0.2, 1.0]])
    splat_alphas = torch.tensor([0.5, 0.5, 0.5])
    _, weights = alpha_blend_front_to_back(splat_colors, splat_alphas)
    assert torch.allclose(weights, torch.tensor([0.5, 0.25, 0.125]), atol=1e-6)
    assert weights.sum().item() <= 1.0 + 1e-6

    nerf_rgb = mini_nerf_volume_render(
        sigmas=torch.tensor([1.0, 2.0]),
        deltas=torch.tensor([0.5, 0.5]),
        colors=torch.tensor([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]),
    )
    expected_r = 1.0 - math.exp(-0.5)
    expected_b = math.exp(-0.5) * (1.0 - math.exp(-1.0))
    assert abs(nerf_rgb[0].item() - expected_r) < 1e-5 and abs(nerf_rgb[2].item() - expected_b) < 1e-5

    print(
        f"  -> PASS: 역렌더링 수렴(MSE={final_mse:.2e} < {INV_RENDER_MSE_THRESHOLD:.0e}), "
        "3DGS EWA 투영·알파 블렌딩, 뉴럴 BRDF 상반성·비음수성 검증 완료."
    )
    return "PASS"


def verify_lab3() -> str:
    """Lab 3: DLS IK convergence & non-zero singularity safety, PPO clip, learnable 1D NIS + MIS."""
    print("[Lab 3] DLS IK 특이점 안정성, PPO 클리핑, 학습형 1D NIS+MIS 드릴 검증...")

    # 1) DLS IK (NumPy baseline — starts from non-zero [0.3, -0.3] so singularity damping actually runs)
    def fk(th: np.ndarray) -> np.ndarray:
        return np.array(
            [math.cos(th[0]) + math.cos(th[0] + th[1]), math.sin(th[0]) + math.sin(th[0] + th[1])]
        )

    def solve_dls(target: np.ndarray, th_init: np.ndarray, damping: float = 0.1, steps: int = 100) -> np.ndarray:
        th = th_init.copy()
        for _ in range(steps):
            s1, c1 = math.sin(th[0]), math.cos(th[0])
            s12, c12 = math.sin(th[0] + th[1]), math.cos(th[0] + th[1])
            J = np.array([[-s1 - s12, -s12], [c1 + c12, c12]])
            err = target - fk(th)
            if np.linalg.norm(err) < 1e-4:
                break
            dth = J.T @ np.linalg.solve(J @ J.T + (damping ** 2) * np.eye(2), err)
            th = th + 0.5 * dth
        return th

    th_reach = solve_dls(np.array([1.2, 0.8]), np.array([0.2, 0.5]))
    assert np.linalg.norm(fk(th_reach) - np.array([1.2, 0.8])) < IK_REACH_TOL, "DLS IK failed to reach target"

    # Non-zero initial angles so the arm actively drives into full-extension singularity (r=2.0 toward [3.0, 0.0])
    th_sing_init = np.array([0.3, -0.3])
    th_sing = solve_dls(np.array([3.0, 0.0]), th_sing_init)
    assert np.all(np.isfinite(th_sing)), "DLS IK diverged at singularity!"
    assert not np.allclose(th_sing, th_sing_init), "Singularity test was a no-op!"
    assert np.linalg.norm(fk(th_sing)) <= 2.0 + 1e-6, "DLS IK exceeded arm max reach!"

    # 2) PPO clip bound (NumPy)
    ratio = np.array([1.5, 0.5])
    adv = np.array([2.0, -2.0])
    eps = 0.2
    surr = np.minimum(ratio * adv, np.clip(ratio, 1.0 - eps, 1.0 + eps) * adv)
    assert abs(surr[0] - 1.2 * 2.0) < 1e-6 and abs(surr[1] - 0.8 * (-2.0)) < 1e-6

    # 3) MIS power heuristic partition of unity (NumPy)
    p1 = np.array([0.8, 0.01, 0.5])
    p2 = np.array([0.2, 0.99, 0.5])
    w1 = (p1 ** 2) / (p1 ** 2 + p2 ** 2)
    w2 = (p2 ** 2) / (p1 ** 2 + p2 ** 2)
    assert np.allclose(w1 + w2, 1.0, atol=1e-7)
    assert w1[0] > 0.9 and w1[1] < 0.01

    if not HAS_TORCH:
        print(
            "  -> SKIP (PyTorch 미설치): NumPy DLS IK(비영 특이점)·PPO·MIS 불변량 통과, "
            "학습형 1D NIS+MIS 검증은 `.venv` 활성화 후 실행하십시오."
        )
        return "SKIP"

    # 4) PyTorch Lab 3 modules: solve_ik_dls, ppo_clip_loss, Learnable1DNISProposal + MIS RMSE reduction
    lab3 = _load_lab_namespace("L3-lab-ik-rl-nis.adoc")
    solve_ik_dls = lab3["solve_ik_dls"]
    fk_2link = lab3["fk_2link"]
    ppo_clip_loss = lab3["ppo_clip_loss"]
    mis_power_heuristic_weight = lab3["mis_power_heuristic_weight"]
    Learnable1DNISProposal = lab3["Learnable1DNISProposal"]
    target_integrand = lab3["target_integrand"]

    torch.manual_seed(42)
    th_t_init = torch.tensor([0.3, -0.3])
    th_t = solve_ik_dls(torch.tensor([3.0, 0.0]), th_t_init, damping=0.1, steps=80)
    assert torch.isfinite(th_t).all() and not torch.allclose(th_t, th_t_init)
    assert fk_2link(th_t).norm().item() <= 2.0 + 1e-5

    ppo_val = ppo_clip_loss(
        torch.log(torch.tensor([1.5, 0.5])), torch.zeros(2), torch.tensor([2.0, -2.0]), eps=0.2
    ).item()
    assert abs(ppo_val - (-0.4)) < 1e-5

    grid = torch.linspace(0.0, 1.0, 10001)
    true_I = torch.trapezoid(target_integrand(grid), grid).item()
    nis = Learnable1DNISProposal(num_bins=32)
    opt = torch.optim.Adam(nis.parameters(), lr=2e-2)
    for _ in range(100):
        x_tr = torch.rand(512)
        f_tr = target_integrand(x_tr)
        loss = -(f_tr * torch.log(nis.pdf(x_tr).clamp(min=1e-12))).mean()
        opt.zero_grad()
        loss.backward()
        opt.step()

    N = 256
    est_unif, est_mis = [], []
    with torch.no_grad():
        for _ in range(30):
            xu = torch.rand(N)
            est_unif.append(target_integrand(xu).mean().item())
            x1, p1_x1 = nis.sample(N // 2)
            p2_x1 = torch.ones_like(x1)
            w1_t = mis_power_heuristic_weight(p1_x1, p2_x1, beta=2.0)
            x2 = torch.rand(N // 2)
            p1_x2 = nis.pdf(x2)
            p2_x2 = torch.ones_like(x2)
            w2_t = mis_power_heuristic_weight(p2_x2, p1_x2, beta=2.0)
            val_mis = (w1_t * target_integrand(x1) / p1_x1).mean() + (w2_t * target_integrand(x2) / p2_x2).mean()
            est_mis.append(val_mis.item())

    rmse_unif = math.sqrt(sum((v - true_I) ** 2 for v in est_unif) / len(est_unif))
    rmse_mis = math.sqrt(sum((v - true_I) ** 2 for v in est_mis) / len(est_mis))
    assert rmse_mis < rmse_unif * 0.5, f"Learnable 1D NIS+MIS did not reduce RMSE: {rmse_mis:.4f} vs {rmse_unif:.4f}"

    print(
        f"  -> PASS: DLS IK(비영 특이점)·PPO 클리핑·학습형 1D NIS+MIS "
        f"(RMSE {rmse_unif:.4f} -> {rmse_mis:.4f}, {rmse_unif / max(rmse_mis, 1e-9):.1f}x 감소) 검증 완료."
    )
    return "PASS"


def main() -> int:
    parser = argparse.ArgumentParser(description="Neural Graphics Ultralearning Drills Verifier")
    parser.add_argument("--lab", type=int, choices=[1, 2, 3], default=None)
    args = parser.parse_args()
    labs = {1: verify_lab1, 2: verify_lab2, 3: verify_lab3}
    targets = [args.lab] if args.lab else [1, 2, 3]
    print(f"=== CMU 15-474/674 뉴럴 그래픽스 드릴 검증 (PyTorch={'ON' if HAS_TORCH else 'OFF'}) ===")
    if not HAS_TORCH:
        print(
            "[INFO] PyTorch가 현재 환경에 없어 PyTorch 기반 드릴은 SKIP 처리됩니다.\n"
            "       전체 검증을 위해 가상환경을 활성화하십시오:\n"
            "         macOS / Linux : source .venv/bin/activate\n"
            "         Windows (PS)  : .venv\\Scripts\\Activate.ps1"
        )
    statuses = [labs[k]() for k in targets]
    n_pass = sum(s == "PASS" for s in statuses)
    n_skip = sum(s == "SKIP" for s in statuses)
    if n_skip > 0:
        print(f"=== 검증 요약: {n_pass} PASS, {n_skip} SKIP (PyTorch 미설치로 일부 생략) ===")
    else:
        print(f"=== 모든 선택된 드릴 검증({n_pass}/{len(statuses)} PASS)을 통과했습니다! ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
