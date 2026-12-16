# 뉴럴 그래픽스 독학 동반서 (CMU 15-474/674 커리큘럼 비공식 학습 가이드)

카네기 멜런 대학교(CMU)의 **15-474 / 15-674: Neural Graphics** 공개 커리큘럼 주제 구성을 바탕으로, 전통 컴퓨터 그래픽스 파이프라인의 병목(메모리 대역폭, 몬테카를로 노이즈, 프레임 예산, 복잡한 재질, 캐릭터 제어, 오프라인 렌더링 비용)을 현대 머신러닝과 미분 가능한 표현으로 해결하는 원리를 **이론·수식과 PyTorch 실습**으로 완주할 수 있도록 구성한 한국어 비공식 독학 동반서입니다.

> **비제휴 및 저작권 고지:** 본 프로젝트는 CMU 15-474/674 *Neural Graphics* 공개 강의 주제 구성과 관련 학술 논문·공식 기술 문서를 참고해 독자적으로 작성된 비공식 학습 동반서입니다. 카네기 멜런 대학교의 공식 출판물이나 제휴 교재가 아니며, 원본 강의 슬라이드나 저작물을 전재·복제하지 않습니다.

---

## 책 구성 (4부 12장 + 3개 실습 장 + 2개 부록)

- **앞부분:** [00-preface.adoc](00-preface.adoc) (머리말·울트라 러닝 가이드), [00b-setup-and-graphics-warmup.adoc](00b-setup-and-graphics-warmup.adoc) (실습 환경·그래픽스/PyTorch 워밍업)
- **1부: 뉴럴 그래픽스의 기초와 생태계 지형** — 1장(뉴럴 그래픽스 개요), 2장(딥러닝 알고리즘과 GPU 아키텍처)
- **2부: 실시간 렌더링 파이프라인의 신경망 가속** — 3장(뉴럴 텍스처 압축), 4장(뉴럴 디노이징과 DLSS), 5장(뉴럴 프레임 보간), 6장(뉴럴 셰이딩과 Slang), **[실습 1] NTC & KPCN 구현**
- **3부: 3D 장면 표현, 역렌더링, 그리고 재질** — 7장(역렌더링과 NRC), 8장(NeRF와 3DGS), 9장(뉴럴 머티리얼과 BRDF), **[실습 2] 미분 가능 역렌더링·3DGS·뉴럴 BRDF 구현**
- **4부: 움직이는 세계와 실전 프로덕션** — 10장(캐릭터 애니메이션·IK·뉴럴 포징), 11장(게임 AI와 강화학습), 12장(오프라인 스튜디오 렌더링과 NIS/MIS), **[실습 3] DLS IK·PPO·NIS 구현**
- **부록:** 부록 A(원전 강의 대응표·`courtyard_lab`·참고문헌), 부록 B(울트라 러닝 실천 플레이북)

---

## 빌드 및 검증 명령

```bash
# 1) HTML 빌드 (경고 0건 강제)
asciidoctor --failure-level=WARN -a docinfo=shared index.adoc -o index.html

# 2) HTML 마크업·수식 린트 및 Python 코드 구문 검증
python3 examples/test_book_listings.py --lint-html index.html

# 3) 실습 드릴 및 통합 스모크 테스트 실행 (Python 3.10/3.11 + PyTorch)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python examples/verify_all_drills.py
python examples/courtyard_lab/run_courtyard_smoke.py
```

PDF는 상위 [open-publishing-workspace](https://github.com/y30n9ju1v/open-publishing-workspace)의 통합 `asciidoc-typst` 파이프라인에서 생성합니다.

---

## 라이선스

- **본문 및 자체 제작 그림:** CC BY-NC-SA 4.0 ([LICENSE](LICENSE))
- **예제 코드 및 검증 스크립트:** MIT License
