#!/usr/bin/env python3
"""Generate 9 unified Korean technical textbook SVG diagrams matching the book's
Navy (#1b365d) + Teal (#117a70) + Ochre Gold (#c27d16) design system."""

from __future__ import annotations
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "images"

NAVY = "#1b365d"
NAVY_BG = "#eef2f7"
TEAL = "#117a70"
TEAL_BG = "#e6f5f3"
GOLD = "#c27d16"
GOLD_BG = "#fef7e8"
TEXT = "#111827"
SUB = "#334155"
MUTED = "#64748b"
WHITE = "#ffffff"
FONT = "'KoPubWorldDotum_Pro', 'KoPubWorld돋움체_Pro', 'Nanum Gothic', 'Apple SD Gothic Neo', sans-serif"


def svg_wrap(body: str, w: int = 1200, h: int = 640) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
  <defs>
    <style>
      text {{ font-family: {FONT}; }}
      .pill-text {{ fill: {WHITE}; font-size: 18px; font-weight: 700; }}
      .box-title {{ fill: {TEXT}; font-size: 16px; font-weight: 700; }}
      .box-title-w {{ fill: {WHITE}; font-size: 16px; font-weight: 700; }}
      .box-sub {{ fill: {SUB}; font-size: 13.5px; font-weight: 500; }}
      .box-sub-w {{ fill: #e2e8f0; font-size: 13px; font-weight: 500; }}
      .badge-text {{ fill: {WHITE}; font-size: 13px; font-weight: 700; }}
      .gold-text {{ fill: #92400e; font-size: 13.5px; font-weight: 700; }}
      .label {{ fill: {SUB}; font-size: 13px; font-weight: 600; }}
      .mono {{ font-family: 'D2Coding', 'Menlo', monospace; font-size: 13px; font-weight: 600; }}
    </style>
    <marker id="arr-navy" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{NAVY}"/>
    </marker>
    <marker id="arr-teal" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{TEAL}"/>
    </marker>
    <marker id="arr-gold" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="{GOLD}"/>
    </marker>
  </defs>
  <rect width="{w}" height="{h}" fill="{WHITE}"/>
{body}
</svg>
"""


def pill_container(x: int, y: int, w: int, h: int, title: str, color: str, bg: str, pill_w: int, dashed: bool = False) -> str:
    dash = ' stroke-dasharray="8,5"' if dashed else ""
    return f"""  <rect x="{x}" y="{y+18}" width="{w}" height="{h-18}" rx="12" fill="{bg}" stroke="{color}" stroke-width="2"{dash}/>
  <rect x="{x+18}" y="{y}" width="{pill_w}" height="36" rx="8" fill="{color}"/>
  <text x="{x+18+pill_w/2}" y="{y+24}" text-anchor="middle" class="pill-text">{title}</text>"""


def card(x: int, y: int, w: int, h: int, title: str, lines: list[str], border: str = NAVY, fill: str = WHITE, header_fill: str | None = None) -> str:
    out = [f'  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="{border}" stroke-width="2"/>']
    if header_fill:
        out.append(f'  <path d="M{x+8},{y} H{x+w-8} Q{x+w},{y} {x+w},{y+8} V{y+34} H{x} V{y+8} Q{x},{y} {x+8},{y} Z" fill="{header_fill}"/>')
        out.append(f'  <text x="{x+w/2}" y="{y+23}" text-anchor="middle" class="box-title-w">{title}</text>')
        ty = y + 58
    else:
        out.append(f'  <text x="{x+w/2}" y="{y+28}" text-anchor="middle" class="box-title">{title}</text>')
        ty = y + 52
    for ln in lines:
        cls = "box-sub-w" if fill in (NAVY, TEAL) else "box-sub"
        out.append(f'  <text x="{x+w/2}" y="{ty}" text-anchor="middle" class="{cls}">{ln}</text>')
        ty += 21
    return "\n".join(out)


def badge(x: int, y: int, w: int, h: int, text: str, fill: str = GOLD) -> str:
    return f"""  <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h//2}" fill="{fill}"/>
  <text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" class="badge-text">{text}</text>"""


def gen_ch05() -> str:
    # Left: Aperture problem; Right: Forward Splatting vs Backward Warping
    parts = [
        pill_container(24, 18, 520, 600, "조리개 문제 (Aperture Problem)", NAVY, NAVY_BG, 310),
        # Brick edge background inside clipped circle
        f'  <rect x="64" y="82" width="440" height="390" rx="10" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>',
        # Vertical brick wall on left half of circle
        f'  <rect x="130" y="110" width="140" height="330" fill="#d6c2b0" stroke="{NAVY}" stroke-width="2"/>',
        # Brick lines
        *[f'  <line x1="130" y1="{yy}" x2="270" y2="{yy}" stroke="#a68a73" stroke-width="1.5"/>' for yy in range(150, 430, 40)],
        # Circular aperture mask ring
        f'  <circle cx="270" cy="275" r="115" fill="none" stroke="{NAVY}" stroke-width="4" stroke-dasharray="9,5"/>',
        f'  <text x="270" y="148" text-anchor="middle" class="label">작은 국소 관측 창 (Aperture)</text>',
        # Normal flow arrow (observable)
        f'  <line x1="270" y1="275" x2="365" y2="275" stroke="{TEAL}" stroke-width="4.5" marker-end="url(#arr-teal)"/>',
        f'  <text x="380" y="268" class="box-title" fill="{TEAL}">법선 흐름 u⊥</text>',
        f'  <text x="380" y="288" class="box-sub">(관측 가능)</text>',
        # Tangential flow arrows (ambiguous)
        f'  <line x1="270" y1="275" x2="270" y2="190" stroke="{GOLD}" stroke-width="3.5" stroke-dasharray="6,4" marker-end="url(#arr-gold)"/>',
        f'  <line x1="270" y1="275" x2="270" y2="360" stroke="{GOLD}" stroke-width="3.5" stroke-dasharray="6,4" marker-end="url(#arr-gold)"/>',
        f'  <text x="284" y="210" class="gold-text">접선 흐름 u∥ (모호)</text>',
        # Diagonal true motion dashed
        f'  <line x1="270" y1="275" x2="355" y2="215" stroke="{NAVY}" stroke-width="2.5" stroke-dasharray="4,4" marker-end="url(#arr-navy)"/>',
        f'  <text x="372" y="215" class="label">실제 이동</text>',
        # Warning callout
        f'  <rect x="64" y="492" width="440" height="102" rx="8" fill="{GOLD_BG}" stroke="{GOLD}" stroke-width="2"/>',
        f'  <text x="284" y="520" text-anchor="middle" class="gold-text">직선 모서리에서는 랭크(Rank) = 1 → 역행렬 불가</text>',
        f'  <text x="284" y="546" text-anchor="middle" class="box-sub">밝기 기울기와 수직인 방향(u⊥)만 관측 가능하며 평행 이동은 구별 불가</text>',
        f'  <text x="284" y="570" text-anchor="middle" class="box-sub">→ 꼭짓점(Corner) · 다중 해상도 피라미드 · 정규화 항 필수</text>',

        # Right Top: Forward Splatting
        pill_container(568, 18, 608, 290, "순방향 스플래팅 (Push: I₀ → Îₜ)", NAVY, NAVY_BG, 330),
        f'  <text x="680" y="88" text-anchor="middle" class="label">원본 프레임 I₀</text>',
        f'  <text x="1040" y="88" text-anchor="middle" class="label">중간 프레임 Îₜ (구멍·충돌 발생)</text>',
        # Source 3x3 grid
        *[f'  <rect x="{620+c*40}" y="{105+r*40}" width="36" height="36" rx="4" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.8"/>' for r in range(3) for c in range(3)],
        # Push arrows
        f'  <line x1="755" y1="145" x2="945" y2="145" stroke="{NAVY}" stroke-width="2.5" marker-end="url(#arr-navy)"/>',
        f'  <line x1="755" y1="185" x2="945" y2="165" stroke="{GOLD}" stroke-width="2.5" marker-end="url(#arr-gold)"/>',
        f'  <text x="850" y="130" text-anchor="middle" class="label">t · F₀→₁ 밀어 넣기</text>',
        # Target 3x3 grid with hole and collision
        *[f'  <rect x="{980+c*40}" y="{105+r*40}" width="36" height="36" rx="4" fill="{WHITE if (r==1 and c==1) else (GOLD_BG if (r==0 and c==2) else NAVY_BG)}" stroke="{GOLD if (r==0 and c==2) else ("#94a3b8" if (r==1 and c==1) else NAVY)}" stroke-width="2" {"stroke-dasharray=\"4,3\"" if (r==1 and c==1) else ""}/>' for r in range(3) for c in range(3)],
        f'  <text x="1038" y="168" text-anchor="middle" class="label">빈칸</text>',
        f'  <text x="1078" y="128" text-anchor="middle" class="gold-text">충돌</text>',
        badge(620, 248, 220, 32, "구멍 (Holes) 발생", GOLD),
        badge(860, 248, 270, 32, "충돌 → 소프트맥스 스플래팅 필요", NAVY),

        # Right Bottom: Backward Warping
        pill_container(568, 328, 608, 290, "역방향 워핑 (Pull: Îₜ → I₀, I₁)", TEAL, TEAL_BG, 330, dashed=True),
        f'  <text x="680" y="398" text-anchor="middle" class="label">참조 프레임 I₀, I₁</text>',
        f'  <text x="1040" y="398" text-anchor="middle" class="label">중간 프레임 Îₜ (빈틈 없음)</text>',
        *[f'  <rect x="{620+c*40}" y="{415+r*40}" width="36" height="36" rx="4" fill="{WHITE}" stroke="{TEAL}" stroke-width="1.8"/>' for r in range(3) for c in range(3)],
        f'  <line x1="965" y1="455" x2="765" y2="455" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <line x1="965" y1="495" x2="765" y2="495" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <text x="865" y="442" text-anchor="middle" class="label">역방향 플로우 Fₜ→₀, Fₜ→₁ 조회</text>',
        *[f'  <rect x="{980+c*40}" y="{415+r*40}" width="36" height="36" rx="4" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2"/>' for r in range(3) for c in range(3)],
        badge(620, 558, 245, 32, "구멍 0% · GPU grid_sample 최적", TEAL),
        badge(885, 558, 250, 32, "가림 마스크 M으로 양방향 합성", NAVY),
    ]
    return svg_wrap("\n".join(parts))


def gen_ch06() -> str:
    parts = [
        pill_container(24, 18, 1152, 290, "SER 워프 재정렬 &amp; Cooperative Vectors 인라인 MLP 추론", NAVY, NAVY_BG, 510),
        card(50, 82, 260, 195, "① 분기된 워프 (Divergent)", ["광선 8개가 서로 다른 재질 충돌", "벽돌 · 벨벳 · 유리 · 벽돌 · 유리", "→ SIMD 레인 절반 이상 유휴"], NAVY, WHITE, NAVY),
        # Mixed thread chips inside card 1
        *[f'  <rect x="{68+i*28}" y="232" width="22" height="24" rx="4" fill="{[GOLD, TEAL, NAVY, GOLD, TEAL, NAVY, TEAL, GOLD][i]}"/>' for i in range(8)],
        f'  <line x1="312" y1="180" x2="418" y2="180" stroke="{GOLD}" stroke-width="3.5" marker-end="url(#arr-gold)"/>',
        badge(320, 134, 92, 28, "SER 정렬", GOLD),
        card(425, 82, 270, 195, "② 정렬된 워프 (Coherent)", ["하드웨어가 재질·셰이더별 묶음", "벽돌×3 · 벨벳×3 · 유리×2 정렬", "→ 워프 실행 효율·캐시 적중 극대화"], TEAL, WHITE, TEAL),
        *[f'  <rect x="{448+i*28}" y="232" width="22" height="24" rx="4" fill="{[GOLD, GOLD, GOLD, TEAL, TEAL, TEAL, NAVY, NAVY][i]}"/>' for i in range(8)],
        f'  <line x1="697" y1="180" x2="778" y2="180" stroke="{TEAL}" stroke-width="3.5" marker-end="url(#arr-teal)"/>',
        card(785, 82, 365, 195, "③ 인라인 Cooperative Vector MLP", ["셰이더 내부에서 소형 행렬곱(16×32) 직접 실행", "Tensor Core / ML 가속기 · 레지스터 상주", "VRAM 왕복 제거 · DX12 SM 6.10 / Vulkan / Metal 4"], TEAL, TEAL_BG, TEAL),

        pill_container(24, 330, 1152, 290, "Slang 단일 소스 자동 미분 학습 &amp; 크로스 플랫폼 배포 파이프라인", TEAL, TEAL_BG, 540, dashed=True),
        card(50, 405, 310, 185, "단일 .slang 셰이더 소스", ["[Differentiable] 자동 미분 속성", "bwd_diff 역방향 커널 자동 생성", "no_diff 고정 기하 변수 명시"], NAVY, WHITE, NAVY),
        # Split arrows
        f'  <path d="M 362,465 H 420 V 435 H 465" fill="none" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <path d="M 362,525 H 420 V 555 H 465" fill="none" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',
        # Upper branch: slangpy training
        card(472, 388, 678, 92, "학습 경로: slangpy + PyTorch 옵티마이저 연동", ["PyTorch 학습 루프에서 Slang GPU 커널을 직접 호출해 역전파 · 재질/신경망 가중치 최적화"], TEAL, WHITE),
        # Lower branch: slangc deployment
        card(472, 502, 240, 92, "slangc 크로스 컴파일러", ["단일 소스 → 4대 GPU 백엔드"], NAVY, WHITE),
        f'  <line x1="714" y1="548" x2="760" y2="548" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',
        *[f'  <rect x="{768+i*97}" y="510" width="89" height="76" rx="8" fill="{WHITE}" stroke="{NAVY}" stroke-width="2"/><text x="{812+i*97}" y="544" text-anchor="middle" class="box-title">{t}</text><text x="{812+i*97}" y="566" text-anchor="middle" class="box-sub">{s}</text>'
          for i, (t, s) in enumerate([("DXIL", "DX12"), ("SPIR-V", "Vulkan"), ("MSL", "Metal 4"), ("CUDA", "NVIDIA")])],
    ]
    return svg_wrap("\n".join(parts))


def gen_ch07() -> str:
    parts = [
        pill_container(24, 18, 600, 600, "레이놀즈 수송 정리: 움직이는 가시성 경계", NAVY, NAVY_BG, 410),
        f'  <rect x="54" y="82" width="540" height="506" rx="10" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>',
        # Grid inside pixel
        *[f'  <line x1="{54+i*60}" y1="82" x2="{54+i*60}" y2="588" stroke="#f1f5f9" stroke-width="1"/>' for i in range(1, 9)],
        *[f'  <line x1="54" y1="{82+i*60}" x2="594" y2="{82+i*60}" stroke="#f1f5f9" stroke-width="1"/>' for i in range(1, 8)],
        # Shifted triangle (dashed)
        f'  <polygon points="180,490 320,165 520,460" fill="{GOLD_BG}" fill-opacity="0.7" stroke="{GOLD}" stroke-width="2.5" stroke-dasharray="8,5"/>',
        # Original triangle Omega(theta)
        f'  <polygon points="130,490 270,165 470,460" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="3"/>',
        # Bold moving edge highlight
        f'  <line x1="270" y1="165" x2="470" y2="460" stroke="{GOLD}" stroke-width="6"/>',
        f'  <text x="275" y="385" text-anchor="middle" class="box-title" fill="{TEAL}">적분 영역 Ω(θ)</text>',
        f'  <text x="275" y="410" text-anchor="middle" class="box-sub">삼각형 내부 / 빛이 드는 영역</text>',
        # Outward normal &amp; velocity on moving edge
        f'  <line x1="370" y1="312" x2="445" y2="262" stroke="{NAVY}" stroke-width="3.5" marker-end="url(#arr-navy)"/>',
        f'  <text x="455" y="256" class="box-title">외향 법선 n_∂</text>',
        f'  <line x1="370" y1="312" x2="455" y2="312" stroke="{GOLD}" stroke-width="3.5" marker-end="url(#arr-gold)"/>',
        f'  <text x="464" y="318" class="gold-text">경계 속도 v = ∂x/∂θ</text>',
        f'  <text x="435" y="518" text-anchor="middle" class="gold-text">이동한 실루엣 경계 ∂Ω(θ)</text>',
        f'  <text x="324" y="120" text-anchor="middle" class="label">파라미터 θ가 증가할 때 적분 영역 Ω(θ)와 경계 ∂Ω(θ)가 함께 이동</text>',

        # Right top: Interior term
        pill_container(648, 18, 528, 285, "① 내부 항 (Interior Term)", TEAL, TEAL_BG, 260),
        f'  <rect x="676" y="84" width="472" height="84" rx="8" fill="{WHITE}" stroke="{TEAL}" stroke-width="2"/>',
        f'  <text x="912" y="133" text-anchor="middle" class="box-title">∫_Ω(θ)  ( ∂f(x, θ) / ∂θ )  dx</text>',
        f'  <text x="912" y="205" text-anchor="middle" class="box-sub">영역 내부의 피적분 함수(재질·조명) 변화율 적분</text>',
        badge(722, 232, 380, 38, "✓ 일반 자동미분(Autodiff)으로 포착 가능", TEAL),

        # Right bottom: Boundary term
        pill_container(648, 326, 528, 292, "② 경계 항 (Boundary Term)", GOLD, GOLD_BG, 270),
        f'  <rect x="676" y="392" width="472" height="84" rx="8" fill="{WHITE}" stroke="{GOLD}" stroke-width="2"/>',
        f'  <text x="912" y="441" text-anchor="middle" class="box-title">∫_∂Ω(θ)  f(x, θ) · ( v · n_∂ )  ds(x)</text>',
        f'  <text x="912" y="510" text-anchor="middle" class="box-sub">가시성 0↔1 불연속 경계(디랙 델타) 이동 기여분</text>',
        badge(692, 540, 440, 38, "! 일반 자동미분 누락 → 에지 샘플링·재매개변수화 복원", GOLD),
    ]
    return svg_wrap("\n".join(parts))


def gen_ch08_nerf() -> str:
    # Bar chart values for transmittance T_i and weights w_i
    sigmas = [0.02, 0.03, 0.02, 0.05, 0.4, 1.4, 2.2, 1.2, 0.3, 0.1]
    T = 1.0
    bars = []
    for idx, s in enumerate(sigmas):
        alpha = 1.0 - math.exp(-s * 0.6)
        w = T * alpha
        bx = 918 + idx * 22
        th = int(T * 110)
        wh = int(w * 200)
        bars.append(f'  <rect x="{bx}" y="{320-th}" width="9" height="{th}" fill="{TEAL}" opacity="0.75"/>')
        bars.append(f'  <rect x="{bx+10}" y="{320-wh}" width="9" height="{wh}" fill="{GOLD}"/>')
        T *= (1.0 - alpha)

    parts = [
        pill_container(24, 18, 1152, 600, "NeRF: 5D 연속 장면 표현 &amp; 미분 가능 볼륨 렌더링 파이프라인", NAVY, NAVY_BG, 530),
        # Stage 1
        card(46, 86, 250, 496, "① 광선 샘플링", ["r(t) = o + t · d", "근거리 tₙ ~ 원거리 t_f 구간", "N개 계층적 샘플 추출"], NAVY, WHITE, NAVY),
        # Camera + Ray graphic inside Stage 1
        f'  <rect x="74" y="255" width="38" height="28" rx="4" fill="{NAVY}"/>',
        f'  <polygon points="112,262 128,252 128,286 112,276" fill="{NAVY}"/>',
        f'  <line x1="128" y1="269" x2="274" y2="269" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <rect x="198" y="220" width="44" height="98" rx="6" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2" stroke-dasharray="5,3"/>',
        *[f'  <circle cx="{150+i*22}" cy="269" r="5" fill="{GOLD if i in (2,3) else TEAL}"/>' for i in range(5)],
        f'  <text x="171" y="348" text-anchor="middle" class="label">위치 x = (x, y, z)</text>',
        f'  <text x="171" y="370" text-anchor="middle" class="label">시선 방향 d = (θ, φ)</text>',
        badge(72, 518, 198, 34, "Coarse → Fine 중요도 샘플", GOLD),

        f'  <line x1="298" y1="330" x2="328" y2="330" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',

        # Stage 2
        card(334, 86, 230, 496, "② 푸리에 위치 인코딩", ["스펙트럼 편향 완화", "고주파 디테일 학습 가속"], TEAL, WHITE, TEAL),
        card(354, 210, 190, 120, "위치 인코딩 γ(x)", ["L = 10 옥타브", "sin(2ᵏπp), cos(2ᵏπp)", "3D → 60D 확장"], TEAL, TEAL_BG),
        card(354, 365, 190, 120, "방향 인코딩 γ(d)", ["L = 4 옥타브", "시점 의존 광택 표현", "3D → 24D 확장"], GOLD, GOLD_BG),

        f'  <line x1="566" y1="270" x2="596" y2="270" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <line x1="566" y1="425" x2="596" y2="425" stroke="{GOLD}" stroke-width="3" marker-end="url(#arr-gold)"/>',

        # Stage 3
        card(602, 86, 250, 496, "③ 분리형 MLP", ["형상(σ)은 위치 x만 의존", "색상(c)은 방향 d까지 결합"], TEAL, WHITE, TEAL),
        card(624, 198, 206, 130, "위치 MLP (8층 × 256)", ["입력: γ(x)", "출력: 부피 밀도 σ ≥ 0", "+ 중간 특징 h ∈ ℝ²⁵⁶"], NAVY, NAVY_BG),
        f'  <line x1="727" y1="330" x2="727" y2="365" stroke="{NAVY}" stroke-width="2.5" marker-end="url(#arr-navy)"/>',
        card(624, 372, 206, 125, "색상 헤드 (Color Head)", ["입력: [ h , γ(d) ]", "출력: 방사 색상 c ∈ [0,1]³"], TEAL, TEAL_BG),
        badge(628, 518, 198, 34, "역전파로 Θ 직접 최적화", TEAL),

        f'  <line x1="854" y1="330" x2="884" y2="330" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',

        # Stage 4
        card(890, 86, 266, 496, "④ 이산 알파 합성", ["Beer-Lambert 투과율 Tᵢ", "표면에서 가중치 wᵢ 집중"], NAVY, WHITE, NAVY),
        f'  <line x1="912" y1="320" x2="1138" y2="320" stroke="{NAVY}" stroke-width="2"/>',
        f'  <line x1="912" y1="190" x2="912" y2="320" stroke="{NAVY}" stroke-width="2"/>',
        *bars,
        f'  <text x="955" y="198" class="label" fill="{TEAL}">■ 투과율 Tᵢ</text>',
        f'  <text x="1062" y="198" class="gold-text">■ 가중치 wᵢ</text>',
        f'  <rect x="908" y="346" width="230" height="72" rx="8" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.5"/>',
        f'  <text x="1023" y="376" text-anchor="middle" class="box-title">Ĉ(r) = Σ Tᵢ αᵢ cᵢ</text>',
        f'  <text x="1023" y="402" text-anchor="middle" class="box-sub">αᵢ = 1 − exp(−σᵢ δᵢ)</text>',
        f'  <rect x="908" y="440" width="230" height="58" rx="8" fill="{GOLD_BG}" stroke="{GOLD}" stroke-width="2"/>',
        f'  <text x="1023" y="466" text-anchor="middle" class="gold-text">손실 L = ‖Ĉ(r) − C_gt(r)‖²</text>',
        f'  <text x="1023" y="486" text-anchor="middle" class="box-sub">실제 사진 픽셀과 오차 역전파</text>',
        badge(924, 518, 198, 34, "최종 픽셀 색상 렌더링", NAVY),
    ]
    return svg_wrap("\n".join(parts))


def gen_ch08_3dgs() -> str:
    parts = [
        pill_container(24, 18, 1152, 600, "3D 가우시안 스플래팅 (3DGS): 공분산 투영 &amp; 타일 래스터화", TEAL, TEAL_BG, 530, dashed=True),
        # Stage 1
        card(46, 86, 250, 496, "① 3D 이방성 가우시안", ["명시적 3D 타원체 프리미티브", "SfM 희소 점군으로 초기화"], NAVY, WHITE, NAVY),
        f'  <ellipse cx="171" cy="275" rx="76" ry="42" transform="rotate(-24 171 275)" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="3"/>',
        f'  <line x1="171" y1="275" x2="235" y2="246" stroke="{NAVY}" stroke-width="2.5" marker-end="url(#arr-navy)"/>',
        f'  <line x1="171" y1="275" x2="154" y2="236" stroke="{GOLD}" stroke-width="2.5" marker-end="url(#arr-gold)"/>',
        f'  <text x="236" y="238" class="label">회전 R</text>',
        f'  <text x="132" y="232" class="gold-text">스케일 S</text>',
        f'  <rect x="66" y="360" width="210" height="74" rx="8" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.5"/>',
        f'  <text x="171" y="390" text-anchor="middle" class="box-title">Σ = R S Sᵀ Rᵀ</text>',
        f'  <text x="171" y="416" text-anchor="middle" class="box-sub">항상 양의 준정부호(PSD) 보장</text>',
        badge(72, 518, 198, 34, "구면 조화(SH)로 색상 표현", NAVY),

        f'  <line x1="298" y1="330" x2="328" y2="330" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',

        # Stage 2
        card(334, 86, 250, 496, "② EWA 2D 야코비안 투영", ["원근 투영의 국소 아핀 근사", "3D 타원체 → 2D 화면 타원"], TEAL, WHITE, TEAL),
        f'  <polygon points="365,280 545,200 545,355" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.8" stroke-dasharray="5,4"/>',
        f'  <ellipse cx="450" cy="278" rx="34" ry="20" transform="rotate(-18 450 278)" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2.5"/>',
        f'  <line x1="530" y1="196" x2="530" y2="360" stroke="{NAVY}" stroke-width="3"/>',
        f'  <ellipse cx="530" cy="278" rx="10" ry="34" fill="{GOLD_BG}" stroke="{GOLD}" stroke-width="2.5"/>',
        f'  <rect x="352" y="360" width="214" height="74" rx="8" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="1.5"/>',
        f'  <text x="459" y="390" text-anchor="middle" class="box-title">Σ′ = J W Σ Wᵀ Jᵀ</text>',
        f'  <text x="459" y="416" text-anchor="middle" class="box-sub">+ 0.3 I 저역 통과 안정화</text>',
        badge(360, 518, 198, 34, "야코비안 J 고속 GPU 투영", TEAL),

        f'  <line x1="586" y1="330" x2="616" y2="330" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',

        # Stage 3
        card(622, 86, 250, 496, "③ 16×16 타일 깊이 정렬", ["화면을 16×16 타일로 분할", "가우시안 중심 깊이 z₁ &lt; z₂ &lt; z₃"], NAVY, WHITE, NAVY),
        *[f'  <rect x="{667+c*40}" y="{205+r*40}" width="40" height="40" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>' for r in range(3) for c in range(4)],
        f'  <ellipse cx="730" cy="260" rx="44" ry="24" transform="rotate(15 730 260)" fill="{NAVY}" opacity="0.3"/>',
        f'  <ellipse cx="760" cy="275" rx="38" ry="22" transform="rotate(-20 760 275)" fill="{TEAL}" opacity="0.5"/>',
        f'  <ellipse cx="745" cy="292" rx="30" ry="18" fill="{GOLD}" opacity="0.75"/>',
        f'  <rect x="642" y="360" width="210" height="74" rx="8" fill="{GOLD_BG}" stroke="{GOLD}" stroke-width="1.8"/>',
        f'  <text x="747" y="390" text-anchor="middle" class="gold-text">GPU 기수 정렬 (Radix Sort)</text>',
        f'  <text x="747" y="416" text-anchor="middle" class="box-sub">중심 깊이 역전 시 팝핑 주의</text>',
        badge(648, 518, 198, 34, "광선 행진 없는 100+ fps", NAVY),

        f'  <line x1="874" y1="330" x2="904" y2="330" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',

        # Stage 4
        card(910, 86, 246, 496, "④ 앞에서 뒤로 알파 블렌딩", ["타일 공유 메모리에서 누적", "조기 종료로 후면 스플랫 생략"], TEAL, WHITE, TEAL),
        f'  <rect x="945" y="200" width="176" height="34" rx="6" fill="{GOLD_BG}" stroke="{GOLD}" stroke-width="2"/>',
        f'  <text x="1033" y="222" text-anchor="middle" class="gold-text">앞쪽 스플랫 1 (α₁, c₁)</text>',
        f'  <rect x="945" y="246" width="176" height="34" rx="6" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2"/>',
        f'  <text x="1033" y="268" text-anchor="middle" class="box-title">중간 스플랫 2 (α₂, c₂)</text>',
        f'  <rect x="945" y="292" width="176" height="34" rx="6" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="2" stroke-dasharray="5,3"/>',
        f'  <text x="1033" y="314" text-anchor="middle" class="box-sub">뒤쪽 스플랫 (Tᵢ &lt; 10⁻⁴ 생략)</text>',
        f'  <rect x="928" y="360" width="210" height="74" rx="8" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.5"/>',
        f'  <text x="1033" y="390" text-anchor="middle" class="box-title">C(p) = Σ Tᵢ αᵢ(p) cᵢ</text>',
        f'  <text x="1033" y="416" text-anchor="middle" class="box-sub">Clone · Split · Prune 밀도 제어</text>',
        badge(934, 518, 198, 34, "조기 종료 (Tᵢ &lt; ε) 가속", GOLD),
    ]
    return svg_wrap("\n".join(parts))


def gen_ch09() -> str:
    parts = [
        pill_container(24, 18, 370, 600, "입력 1: 다중 해상도 잠재 피라미드", NAVY, NAVY_BG, 310),
        # Stacked mip levels
        f'  <rect x="64" y="95" width="290" height="58" rx="8" fill="{WHITE}" stroke="{NAVY}" stroke-width="2"/>',
        f'  <text x="209" y="129" text-anchor="middle" class="box-title">LOD 0 잠재 특징 그리드 (고해상도)</text>',
        f'  <rect x="94" y="168" width="230" height="50" rx="8" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2"/>',
        f'  <text x="209" y="198" text-anchor="middle" class="box-title">LOD 1 잠재 특징 그리드</text>',
        f'  <rect x="124" y="232" width="170" height="44" rx="8" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2"/>',
        f'  <text x="209" y="259" text-anchor="middle" class="box-sub">LOD 2 (원거리)</text>',
        f'  <text x="209" y="308" text-anchor="middle" class="label">(uv, 연속 lod)로 쌍선형 보간 조회 → z(u, ℓ)</text>',

        # Bottom left: 4D tangent projection
        f'  <rect x="52" y="340" width="314" height="252" rx="10" fill="{WHITE}" stroke="{TEAL}" stroke-width="2"/>',
        f'  <rect x="68" y="324" width="240" height="32" rx="7" fill="{TEAL}"/>',
        f'  <text x="188" y="345" text-anchor="middle" class="badge-text">입력 2: 4D 접선 투영 (wi_xy, wo_xy)</text>',
        # Hemisphere arc
        f'  <path d="M 110,470 A 98,98 0 0 1 306,470" fill="{TEAL_BG}" stroke="{TEAL}" stroke-width="2.5"/>',
        f'  <ellipse cx="208" cy="470" rx="98" ry="20" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="2"/>',
        f'  <line x1="208" y1="470" x2="208" y2="378" stroke="{NAVY}" stroke-width="2.5" marker-end="url(#arr-navy)"/>',
        f'  <line x1="208" y1="470" x2="145" y2="405" stroke="{GOLD}" stroke-width="3" marker-end="url(#arr-gold)"/>',
        f'  <line x1="208" y1="470" x2="275" y2="412" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <text x="218" y="388" class="label">법선 n</text>',
        f'  <text x="128" y="405" class="gold-text">ωᵢ</text>',
        f'  <text x="282" y="412" class="box-title" fill="{TEAL}">ωₒ</text>',
        badge(84, 535, 250, 34, "단위 원판 클램핑 (clamp_unit_disk)", GOLD),

        # Arrows to center
        f'  <line x1="396" y1="220" x2="452" y2="295" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',
        f'  <line x1="396" y1="455" x2="452" y2="365" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',

        # Right container: Drop-in Standard BRDF API
        pill_container(458, 18, 718, 600, "표준 BRDF API 호환 뉴럴 머티리얼 (NeuMIP 아키텍처)", TEAL, TEAL_BG, 490, dashed=True),
        card(482, 265, 190, 145, "특징 결합 벡터", ["[ wi_xy, wo_xy,", "  z(u, ℓ), lod ]", "총 10~16차원 입력"], NAVY, WHITE, NAVY),
        f'  <path d="M 674,315 H 715 V 205 H 742" fill="none" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',
        f'  <path d="M 674,365 H 715 V 470 H 742" fill="none" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',

        # Upper branch: evalBRDF
        card(748, 95, 404, 220, "① evalBRDF(wi, wo, uv, lod)", ["초소형 3층 MLP 디코더 (32→32→3, ~3KB FP16)", "Softplus 비음수 출력 + 대칭화(상반성) · 반구 에너지 점검", "픽셀 풋프린트 조건부 사전 필터링으로 반짝임 억제", "→ 출력: RGB 반사율 f̂_r(ωᵢ, ωₒ; u, ℓ)"], TEAL, WHITE, TEAL),

        # Lower branch: sampleBRDF
        card(748, 355, 404, 225, "② sampleBRDF(wo, uv, lod, u)", ["보조 PDF 헤드: 코사인 확산 + M개 GGX 로브 혼합", "해석적 역변환 샘플링으로 다음 광선 ωᵢ 추출", "광원 샘플링 p_light와 MIS 밸런스 휴리스틱 결합", "→ 출력: 샘플 방향 ωᵢ 및 확률 밀도 p_BRDF"], NAVY, WHITE, NAVY),
    ]
    return svg_wrap("\n".join(parts))


def gen_ch10() -> str:
    # Right plot: exact mathematical curves for 1/sigma and sigma/(sigma^2 + lam^2)
    # x in [0.02, 1.5] -> px in [660, 1130], y in [0, 5.5] -> py in [510, 125]
    def sx(s: float) -> float:
        return 660 + (s / 1.5) * 470

    def sy(v: float) -> float:
        return 510 - (min(v, 5.5) / 5.5) * 385

    pinv_pts = " ".join(f"{sx(s):.1f},{sy(1.0/s):.1f}" for s in [0.185 + i * 0.02 for i in range(66)])
    lam = 0.2
    dls_pts = " ".join(f"{sx(s):.1f},{sy(s/(s*s + lam*lam)):.1f}" for s in [i * 0.02 for i in range(76)])

    # Left panel: 2-link arm geometry
    # origin (140, 440), scale 155 px/m, l1=1.0, l2=0.8, target h=(1.1, 0.9)
    ox, oy, sc = 145, 455, 165
    hx, hy = ox + 1.1 * sc, oy - 0.9 * sc
    # Elbow-down: th1=0.146, th2=+1.331
    e1x, e1y = ox + sc * math.cos(0.146), oy - sc * math.sin(0.146)
    # Elbow-up: th1=1.225, th2=-1.331
    e2x, e2y = ox + sc * math.cos(1.225), oy - sc * math.sin(1.225)
    # Singularity arm at angle 0.2 rad, length 1.8
    sx1, sy1 = ox + sc * math.cos(0.05), oy - sc * math.sin(0.05)
    sx2, sy2 = ox + 1.8 * sc * math.cos(0.05), oy - 1.8 * sc * math.sin(0.05)

    parts = [
        pill_container(24, 18, 540, 600, "2관절 평면 팔 IK: 다중 해 &amp; 특이점", NAVY, NAVY_BG, 330),
        f'  <rect x="48" y="82" width="492" height="512" rx="10" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>',
        # Axes
        f'  <line x1="90" y1="{oy}" x2="510" y2="{oy}" stroke="#94a3b8" stroke-width="1.8" marker-end="url(#arr-navy)"/>',
        f'  <line x1="{ox}" y1="500" x2="{ox}" y2="120" stroke="#94a3b8" stroke-width="1.8" marker-end="url(#arr-navy)"/>',
        # Singularity arm at angle -0.10 rad (pointing slightly down-right), clear of elbow-down
        f'  <line x1="{ox}" y1="{oy}" x2="{ox + 1.8*sc*math.cos(-0.12):.1f}" y2="{oy - 1.8*sc*math.sin(-0.12):.1f}" stroke="{GOLD}" stroke-width="4" stroke-dasharray="8,5"/>',
        f'  <circle cx="{ox + sc*math.cos(-0.12):.1f}" cy="{oy - sc*math.sin(-0.12):.1f}" r="6" fill="{GOLD}"/>',
        f'  <circle cx="{ox + 1.8*sc*math.cos(-0.12):.1f}" cy="{oy - 1.8*sc*math.sin(-0.12):.1f}" r="6" fill="{GOLD}"/>',
        f'  <text x="390" y="514" text-anchor="middle" class="gold-text">특이점 (θ₂ = 0, det J = 0)</text>',
        # Elbow-up (navy dashed)
        f'  <line x1="{ox}" y1="{oy}" x2="{e2x:.1f}" y2="{e2y:.1f}" stroke="{NAVY}" stroke-width="5" stroke-dasharray="7,4"/>',
        f'  <line x1="{e2x:.1f}" y1="{e2y:.1f}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{NAVY}" stroke-width="5" stroke-dasharray="7,4"/>',
        f'  <circle cx="{e2x:.1f}" cy="{e2y:.1f}" r="7" fill="{NAVY}"/>',
        f'  <text x="{e2x-10:.1f}" y="{e2y-16:.1f}" text-anchor="middle" class="box-title">팔꿈치 위 해 (θ₂ &lt; 0)</text>',
        # Elbow-down (teal solid)
        f'  <line x1="{ox}" y1="{oy}" x2="{e1x:.1f}" y2="{e1y:.1f}" stroke="{TEAL}" stroke-width="6"/>',
        f'  <line x1="{e1x:.1f}" y1="{e1y:.1f}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{TEAL}" stroke-width="6"/>',
        f'  <circle cx="{e1x:.1f}" cy="{e1y:.1f}" r="7" fill="{TEAL}"/>',
        f'  <text x="{e1x+16:.1f}" y="{e1y-8:.1f}" class="box-title" fill="{TEAL}">팔꿈치 아래 해 (θ₂ &gt; 0)</text>',
        # Shoulder &amp; Target
        f'  <circle cx="{ox}" cy="{oy}" r="9" fill="{NAVY}"/>',
        f'  <text x="{ox-26}" y="{oy+24}" class="label">어깨(0,0)</text>',
        f'  <circle cx="{hx:.1f}" cy="{hy:.1f}" r="9" fill="{GOLD}" stroke="{NAVY}" stroke-width="2"/>',
        f'  <text x="{hx+14:.1f}" y="{hy-10:.1f}" class="box-title">목표 핸들 h=[1.1, 0.9]</text>',
        badge(74, 540, 440, 34, "동일 목표에 복수 해 존재 · 완전 신전 시 특이점 발생", NAVY),

        # Right panel: SVD filter gain plot
        pill_container(588, 18, 588, 600, "특이값 필터 곡선: 의사역행렬 vs. 감쇠 최소제곱 (DLS)", TEAL, TEAL_BG, 480, dashed=True),
        f'  <rect x="614" y="82" width="536" height="512" rx="10" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>',
        # Grid &amp; axes
        *[f'  <line x1="660" y1="{sy(v):.1f}" x2="1130" y2="{sy(v):.1f}" stroke="#eef2f7" stroke-width="1.5"/><text x="648" y="{sy(v)+5:.1f}" text-anchor="end" class="label">{v}</text>' for v in [1, 2, 3, 4, 5]],
        *[f'  <line x1="{sx(s):.1f}" y1="125" x2="{sx(s):.1f}" y2="510" stroke="#eef2f7" stroke-width="1.5"/><text x="{sx(s):.1f}" y="532" text-anchor="middle" class="label">{s:.1f}</text>' for s in [0.0, 0.2, 0.5, 1.0, 1.5]],
        f'  <line x1="660" y1="510" x2="1136" y2="510" stroke="{NAVY}" stroke-width="2.2"/>',
        f'  <line x1="660" y1="510" x2="660" y2="115" stroke="{NAVY}" stroke-width="2.2"/>',
        f'  <text x="895" y="562" text-anchor="middle" class="box-title">야코비안 특이값 σ</text>',
        f'  <text x="630" y="108" class="label">이득 g(σ)</text>',
        # Curves
        f'  <polyline points="{pinv_pts}" fill="none" stroke="{GOLD}" stroke-width="3.5" stroke-dasharray="8,5"/>',
        f'  <polyline points="{dls_pts}" fill="none" stroke="{TEAL}" stroke-width="4.2"/>',
        # Peak marker at sigma = lambda = 0.2, g = 2.5
        f'  <circle cx="{sx(0.2):.1f}" cy="{sy(2.5):.1f}" r="6" fill="{TEAL}"/>',
        f'  <text x="{sx(0.2)+14:.1f}" y="{sy(2.5)-6:.1f}" class="box-title" fill="{TEAL}">최댓값 1/(2λ) = 2.5 (유계)</text>',
        # Legend box
        f'  <rect x="820" y="128" width="295" height="86" rx="8" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.5"/>',
        f'  <line x1="838" y1="154" x2="880" y2="154" stroke="{GOLD}" stroke-width="3.5" stroke-dasharray="7,4"/>',
        f'  <text x="890" y="159" class="gold-text">의사역행렬: 1/σ (특이점 발산)</text>',
        f'  <line x1="838" y1="188" x2="880" y2="188" stroke="{TEAL}" stroke-width="4"/>',
        f'  <text x="890" y="193" class="box-title" fill="{TEAL}">DLS (λ=0.2): σ/(σ²+λ²)</text>',
    ]
    return svg_wrap("\n".join(parts))


def gen_ch11() -> str:
    parts = [
        # Left: PPO L_CLIP curves
        pill_container(24, 18, 540, 600, "PPO 클리핑 목적함수 L_CLIP(θ)", NAVY, NAVY_BG, 310),
        # Top mini-plot: A_t > 0
        f'  <rect x="48" y="82" width="492" height="240" rx="10" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>',
        f'  <text x="294" y="108" text-anchor="middle" class="box-title" fill="{TEAL}">이점 Âₜ &gt; 0 (좋은 행동: 확률 과도 증가 차단)</text>',
        f'  <line x1="90" y1="286" x2="505" y2="286" stroke="{NAVY}" stroke-width="2"/>',
        f'  <line x1="90" y1="286" x2="90" y2="124" stroke="{NAVY}" stroke-width="2"/>',
        # Vertical markers 1-eps, 1, 1+eps
        f'  <line x1="215" y1="128" x2="215" y2="286" stroke="#94a3b8" stroke-dasharray="5,4"/>',
        f'  <line x1="295" y1="128" x2="295" y2="286" stroke="#94a3b8" stroke-dasharray="5,4"/>',
        f'  <line x1="375" y1="128" x2="375" y2="286" stroke="{GOLD}" stroke-width="2" stroke-dasharray="5,4"/>',
        f'  <polyline points="110,272 375,162 490,162" fill="none" stroke="{TEAL}" stroke-width="4.5"/>',
        f'  <circle cx="375" cy="162" r="6" fill="{GOLD}"/>',
        f'  <text x="435" y="150" text-anchor="middle" class="gold-text">클리핑 (기울기 = 0)</text>',
        f'  <text x="215" y="306" text-anchor="middle" class="label">1−ε</text>',
        f'  <text x="295" y="306" text-anchor="middle" class="label">1.0</text>',
        f'  <text x="375" y="306" text-anchor="middle" class="gold-text">1+ε</text>',

        # Bottom mini-plot: A_t < 0
        f'  <rect x="48" y="344" width="492" height="250" rx="10" fill="{WHITE}" stroke="#cbd5e1" stroke-width="1.5"/>',
        f'  <text x="294" y="370" text-anchor="middle" class="box-title" fill="{GOLD}">이점 Âₜ &lt; 0 (나쁜 행동: 확률 과도 감소 차단)</text>',
        f'  <line x1="90" y1="548" x2="505" y2="548" stroke="{NAVY}" stroke-width="2"/>',
        f'  <line x1="90" y1="548" x2="90" y2="386" stroke="{NAVY}" stroke-width="2"/>',
        f'  <line x1="215" y1="390" x2="215" y2="548" stroke="{GOLD}" stroke-width="2" stroke-dasharray="5,4"/>',
        f'  <line x1="295" y1="390" x2="295" y2="548" stroke="#94a3b8" stroke-dasharray="5,4"/>',
        f'  <line x1="375" y1="390" x2="375" y2="548" stroke="#94a3b8" stroke-dasharray="5,4"/>',
        f'  <polyline points="110,432 215,432 480,536" fill="none" stroke="{GOLD}" stroke-width="4.5"/>',
        f'  <circle cx="215" cy="432" r="6" fill="{NAVY}"/>',
        f'  <text x="162" y="418" text-anchor="middle" class="box-title">클리핑 (기울기 = 0)</text>',
        f'  <text x="215" y="568" text-anchor="middle" class="gold-text">1−ε</text>',
        f'  <text x="295" y="568" text-anchor="middle" class="label">1.0</text>',
        f'  <text x="375" y="568" text-anchor="middle" class="label">1+ε</text>',
        f'  <text x="485" y="582" text-anchor="end" class="label">확률 비율 rₜ(θ)</text>',

        # Right: Two-Tier Async Game AI Architecture
        pill_container(588, 18, 588, 600, "16.67ms 게임 루프 &amp; VLM 2계층 비동기 분리 아키텍처", TEAL, TEAL_BG, 480, dashed=True),
        card(618, 86, 528, 178, "고속 반응 계층 (Fast Reactive Loop · 60Hz / &lt; 1ms)", ["메인 게임 스레드에서 매 프레임 실행 (16.67ms 예산 보장)", "반응형 행동 트리(BT): 체력 급감 시 Status.RUNNING 즉각 선점", "버퍼 고갈 시 안전 기본 행동 폴백 → 10장 IK/포징 레이어 출력"], TEAL, WHITE, TEAL),

        # Lock-free double buffer
        f'  <line x1="882" y1="316" x2="882" y2="270" stroke="{GOLD}" stroke-width="3.5" marker-end="url(#arr-gold)"/>',
        f'  <rect x="658" y="318" width="448" height="72" rx="10" fill="{GOLD_BG}" stroke="{GOLD}" stroke-width="2.5"/>',
        f'  <text x="882" y="348" text-anchor="middle" class="gold-text">락-프리 더블 버퍼 (Lock-Free Double Buffer)</text>',
        f'  <text x="882" y="372" text-anchor="middle" class="box-sub">액션 청크 aₜ:ₜ₊ₖ₋₁ 원자적 교체 (K ≥ ⌈T_p99 / 16.67ms⌉)</text>',
        f'  <line x1="882" y1="432" x2="882" y2="394" stroke="{NAVY}" stroke-width="3.5" marker-end="url(#arr-navy)"/>',

        card(618, 436, 528, 158, "저속 숙고 계층 (Slow Deliberative Loop · 5~15Hz)", ["비동기 스레드 · 별도 GPU 워커 (60Hz 루프 차단 없음)", "입력: 다운샘플링 RGB 프레임 + 자연어 지시", "SIMA / VLM 정책 추론 → 미래 K스텝 액션 청크 생성"], NAVY, WHITE, NAVY),
    ]
    return svg_wrap("\n".join(parts))


def gen_ch12() -> str:
    parts = [
        pill_container(24, 18, 1152, 600, "프로덕션 크로스-프레임 KPCN 디노이징 파이프라인 (64~128 spp → 극장 품질)", NAVY, NAVY_BG, 650),
        # Stage 1: AOV Inputs
        card(46, 92, 195, 480, "① AOV 입력", ["64~128 spp 렌더", "다중 채널 보조 버퍼"], NAVY, WHITE, NAVY),
        *[f'  <rect x="64" y="{198+i*66}" width="159" height="48" rx="6" fill="{bg}" stroke="{bd}" stroke-width="1.8"/><text x="143" y="{227+i*66}" text-anchor="middle" class="box-sub">{lbl}</text>'
          for i, (lbl, bg, bd) in enumerate([
              ("확산 · 반사 (C_d, C_s)", NAVY_BG, NAVY),
              ("알베도 (A_d, A_s)", NAVY_BG, NAVY),
              ("법선 · 깊이 (n, z)", TEAL_BG, TEAL),
              ("모션 벡터 (v_t→τ)", TEAL_BG, TEAL),
              ("분산 패스 (Var)", GOLD_BG, GOLD),
          ])],
        f'  <line x1="243" y1="330" x2="270" y2="330" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',

        # Stage 2: Demodulation
        card(276, 92, 210, 480, "② 알베도 역변조", ["텍스처 무늬 보호", "HDR 파이어플라이 압축"], TEAL, WHITE, TEAL),
        card(292, 200, 178, 130, "확산(Diffuse) 분리", ["I_d = C_d / (A_d + ε_d)", "안정화 상수 ε_d 필수"], NAVY, NAVY_BG),
        card(292, 360, 178, 135, "반사(Specular) 분리", ["I_s = C_s / (A_s + ε_s)", "Ĩ_s = log(1 + max(I_s,0))", "로그 공간 압축"], TEAL, TEAL_BG),
        f'  <line x1="488" y1="330" x2="515" y2="330" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',

        # Stage 3: Cross-Frame Alignment
        card(521, 92, 195, 480, "③ 크로스-프레임", ["5프레임 슬라이딩 창", "모션 벡터 워핑 정렬"], NAVY, WHITE, NAVY),
        *[f'  <rect x="543" y="{206+i*56}" width="151" height="42" rx="6" fill="{TEAL_BG if i==2 else NAVY_BG}" stroke="{TEAL if i==2 else NAVY}" stroke-width="{2.5 if i==2 else 1.5}"/><text x="618" y="{232+i*56}" text-anchor="middle" class="{"box-title" if i==2 else "box-sub"}">{lbl}</text>'
          for i, lbl in enumerate(["프레임 t − 2", "프레임 t − 1", "현재 프레임 t", "프레임 t + 1", "프레임 t + 2"])],
        badge(541, 512, 155, 32, "시간적 플리커 억제", GOLD),
        f'  <line x1="718" y1="330" x2="745" y2="330" stroke="{NAVY}" stroke-width="3" marker-end="url(#arr-navy)"/>',

        # Stage 4: KPCN Kernel + Residual
        card(751, 92, 205, 480, "④ KPCN 커널 예측", ["소프트맥스 정규화 커널", "국소 상수장·범위 보존"], TEAL, TEAL_BG, TEAL),
        card(767, 205, 173, 140, "3D 시공간 커널합", ["w ≥ 0, Σ w = 1", "replicate 경계 패딩", "분산 패스 연동"], TEAL, WHITE),
        card(767, 375, 173, 115, "유계 잔차 보정", ["+ ΔI (α tanh 제한)", "미세 에너지 편향 교정"], GOLD, GOLD_BG),
        f'  <line x1="958" y1="330" x2="985" y2="330" stroke="{TEAL}" stroke-width="3" marker-end="url(#arr-teal)"/>',

        # Stage 5: Remodulation &amp; EXR
        card(991, 92, 165, 480, "⑤ 재변조 · 출력", ["동일 (A+ε) 복원", "선형 EXR 출력"], NAVY, WHITE, NAVY),
        f'  <rect x="1005" y="210" width="137" height="104" rx="8" fill="{NAVY_BG}" stroke="{NAVY}" stroke-width="1.5"/>',
        f'  <text x="1073" y="244" text-anchor="middle" class="box-sub">(A_d + ε_d) ⊙ Î_d</text>',
        f'  <text x="1073" y="268" text-anchor="middle" class="box-sub">+</text>',
        f'  <text x="1073" y="294" text-anchor="middle" class="box-sub">(A_s + ε_s) ⊙ (e^Ĩ − 1)</text>',
        f'  <rect x="1005" y="355" width="137" height="110" rx="8" fill="{TEAL}" stroke="{TEAL}" stroke-width="2"/>',
        f'  <text x="1073" y="396" text-anchor="middle" class="box-title-w">최종 선형</text>',
        f'  <text x="1073" y="422" text-anchor="middle" class="box-title-w">EXR 출력</text>',
        f'  <text x="1073" y="448" text-anchor="middle" class="box-sub-w">5~10× 렌더 가속</text>',
        badge(1005, 512, 137, 32, "예시 QC 게이트", GOLD),
    ]
    return svg_wrap("\n".join(parts))


DIAGRAMS = {
    "fig_ch05_aperture_and_warping.svg": gen_ch05,
    "fig_ch06_ser_slang_pipeline.svg": gen_ch06,
    "fig_ch07_reynolds_boundary.svg": gen_ch07,
    "fig_ch08_nerf_volume_rendering.svg": gen_ch08_nerf,
    "fig_ch08_3dgs_projection.svg": gen_ch08_3dgs,
    "fig_ch09_neumip_brdf_api.svg": gen_ch09,
    "fig_ch10_ik_dls_damping.svg": gen_ch10,
    "fig_ch11_ppo_and_async_bt.svg": gen_ch11,
    "fig_ch12_production_kpcn_pipeline.svg": gen_ch12,
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for fname, fn in DIAGRAMS.items():
        path = OUT / fname
        path.write_text(fn(), encoding="utf-8")
        print(f"Generated {path.name} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
