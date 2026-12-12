#!/usr/bin/env python3
"""
CMU 15-474/674 Neural Graphics Ultralearning Drills Verifier (Labs 1-3)
=======================================================================
Usage:
    python examples/verify_all_drills.py           # Run all 3 labs
    python examples/verify_all_drills.py --lab 1   # Run a specific lab
"""

import argparse
import math
import numpy as np

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False


def verify_lab1():
    """Lab 1: STE int8 quantization gradient & KPCN local constant-field/range preservation."""
    print("[Lab 1] NTC STE 양자화 & KPCN 국소 상수장·범위 보존 드릴 검증...")
    if not HAS_TORCH:
        # NumPy fallback: verify softmax kernel energy conservation & constant-field invariance
        rng = np.random.default_rng(0)
        logits = rng.normal(size=(9, 8, 8))
        e = np.exp(logits - logits.max(axis=0, keepdims=True))
        w = e / e.sum(axis=0, keepdims=True)
        assert np.allclose(w.sum(axis=0), 1.0, atol=1e-6)
        const_val = 0.73
        out = (w * const_val).sum(axis=0)
        assert np.allclose(out, const_val, atol=1e-6)
        print("  -> PASS (NumPy fallback): KPCN 가중치 합=1 및 상수장 불변성 확인.")
        return

    torch.manual_seed(0)
    x = torch.randn(1, 8, 8, 8, requires_grad=True)
    scale = 0.05
    q = torch.clamp(torch.round(x / scale), -127.0, 127.0) * scale
    y = x + (q - x).detach()
    loss = (y ** 2).mean()
    loss.backward()
    assert x.grad is not None and torch.isfinite(x.grad).all() and x.grad.abs().sum() > 0

    # KPCN constant-field invariance
    B, C, H, W, K = 1, 3, 8, 8, 3
    const_img = torch.full((B, C, H, W), 0.42)
    weights = F.softmax(torch.randn(B, K * K, H, W), dim=1)
    assert torch.allclose(weights.sum(dim=1), torch.ones(B, H, W), atol=1e-6)
    pad = K // 2
    padded = F.pad(const_img, (pad, pad, pad, pad), mode="replicate")
    patches = F.unfold(padded, kernel_size=K, padding=0).view(B, C, K * K, H, W)
    denoised = (patches * weights.unsqueeze(1)).sum(dim=2)
    assert torch.allclose(denoised, const_img, atol=1e-5)
    print("  -> PASS: STE 양자화 역전파 및 KPCN 국소 범위 보존·상수장 불변성 검증 완료.")


def verify_lab2():
    """Lab 2: Differentiable Lambertian inverse rendering & Reciprocal Neural BRDF."""
    print("[Lab 2] 역렌더링 수렴 & 뉴럴 BRDF 상반성·비음수성 드릴 검증...")
    if not HAS_TORCH:
        rng = np.random.default_rng(1)
        wi = rng.normal(size=(32, 3))
        wo = rng.normal(size=(32, 3))
        f1 = np.concatenate([wi + wo, wi * wo], axis=-1)
        f2 = np.concatenate([wo + wi, wo * wi], axis=-1)
        assert np.allclose(f1, f2, atol=1e-7)
        print("  -> PASS (NumPy fallback): 대칭 BRDF 입력 특징 상반성 확인.")
        return

    torch.manual_seed(42)
    # 1) Reciprocal Neural BRDF
    mlp = nn.Sequential(nn.Linear(6, 16), nn.ReLU(), nn.Linear(16, 3)).eval()
    wi = F.normalize(torch.randn(64, 3), dim=-1)
    wo = F.normalize(torch.randn(64, 3), dim=-1)
    with torch.no_grad():
        brdf_io = F.softplus(mlp(torch.cat([wi + wo, wi * wo], dim=-1)))
        brdf_oi = F.softplus(mlp(torch.cat([wo + wi, wo * wi], dim=-1)))
    assert torch.allclose(brdf_io, brdf_oi, atol=1e-6), "Helmholtz reciprocity violated!"
    assert (brdf_io >= 0).all(), "BRDF negativity violated!"

    # 2) Differentiable Lambertian inverse rendering convergence
    ys, xs = torch.meshgrid(torch.linspace(-1, 1, 16), torch.linspace(-1, 1, 16), indexing="ij")
    r2 = xs ** 2 + ys ** 2
    mask = (r2 <= 0.9).float().unsqueeze(-1)
    zs = torch.sqrt(torch.clamp(1.0 - r2, min=1e-6))
    normals = F.normalize(torch.stack([xs, ys, zs], dim=-1), dim=-1)
    gt_albedo = torch.tensor([0.8, 0.3, 0.2])
    gt_light = F.normalize(torch.tensor([0.4, -0.3, 0.85]), dim=-1)
    target = mask * torch.clamp((normals * gt_light).sum(-1, keepdim=True), min=0.0) * gt_albedo.view(1, 1, 3)

    a_p = torch.zeros(3, requires_grad=True)
    l_p = torch.tensor([0.0, 0.0, 1.0], requires_grad=True)
    opt = torch.optim.Adam([a_p, l_p], lr=0.08)
    for _ in range(150):
        opt.zero_grad()
        pred = mask * torch.clamp((normals * F.normalize(l_p, dim=-1)).sum(-1, keepdim=True), min=0.0) * torch.sigmoid(a_p).view(1, 1, 3)
        loss = F.mse_loss(pred, target)
        loss.backward()
        opt.step()
    assert loss.item() < 1e-3, f"Inverse rendering did not converge: {loss.item()}"
    print(f"  -> PASS: 역렌더링 수렴(MSE={loss.item():.2e}) 및 뉴럴 BRDF 상반성·비음수성 검증 완료.")


def verify_lab3():
    """Lab 3: DLS IK convergence & singularity safety, PPO clip, MIS power heuristic."""
    print("[Lab 3] DLS IK 특이점 안정성, PPO 클리핑, MIS 휴리스틱 드릴 검증...")

    # 1) DLS IK (NumPy)
    def fk(th):
        return np.array([math.cos(th[0]) + math.cos(th[0] + th[1]), math.sin(th[0]) + math.sin(th[0] + th[1])])

    def solve_dls(target, th_init, damping=0.1, steps=100):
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
    assert np.linalg.norm(fk(th_reach) - np.array([1.2, 0.8])) < 1e-3, "DLS IK failed to reach target"
    th_sing = solve_dls(np.array([3.0, 0.0]), np.array([0.0, 0.0]))
    assert np.all(np.isfinite(th_sing)), "DLS IK diverged at singularity!"

    # 2) PPO clip bound
    ratio = np.array([1.5, 0.5])
    adv = np.array([2.0, -2.0])
    eps = 0.2
    surr = np.minimum(ratio * adv, np.clip(ratio, 1 - eps, 1 + eps) * adv)
    assert abs(surr[0] - 1.2 * 2.0) < 1e-6 and abs(surr[1] - 0.8 * (-2.0)) < 1e-6

    # 3) MIS power heuristic partition of unity
    p1 = np.array([0.8, 0.01, 0.5])
    p2 = np.array([0.2, 0.99, 0.5])
    w1 = (p1 ** 2) / (p1 ** 2 + p2 ** 2)
    w2 = (p2 ** 2) / (p1 ** 2 + p2 ** 2)
    assert np.allclose(w1 + w2, 1.0, atol=1e-7)
    assert w1[0] > 0.9 and w1[1] < 0.01
    print("  -> PASS: DLS IK 수렴·특이점 안정성, PPO 클리핑, MIS 파티션 불변량 검증 완료.")


def main():
    parser = argparse.ArgumentParser(description="Neural Graphics Ultralearning Drills Verifier")
    parser.add_argument("--lab", type=int, choices=[1, 2, 3], default=None)
    args = parser.parse_args()
    labs = {1: verify_lab1, 2: verify_lab2, 3: verify_lab3}
    targets = [args.lab] if args.lab else [1, 2, 3]
    print(f"=== CMU 15-474/674 뉴럴 그래픽스 드릴 검증 (PyTorch={'ON' if HAS_TORCH else 'OFF/NumPy'}) ===")
    for k in targets:
        labs[k]()
    print("=== 모든 선택된 드릴 검증을 통과했습니다! ===")


if __name__ == "__main__":
    main()
