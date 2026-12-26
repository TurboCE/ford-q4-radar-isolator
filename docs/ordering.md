# B2 실물 확인 전 주문 보류

[전기 BOM](../hardware/B2/BOM.csv)과 [기구 지침](assembly.md)을 함께 검토한다. 기존 가격·재고·대체품 목록과 3~5 A 퓨즈 제안은 B2 확정 사양이 아니다. 제조용 Gerber와 구매 승인은 포함되지 않는다.

## 부품 승인과 시제품 평가 순서
1. [H1 부품표](../hardware/harness/BOM.csv)의 양 끝 단자와 R6의 정격, 접합부 보호를 먼저 확인한다. 원본 하네스와 실물 커넥터 번호를 무전원에서 전수 대조한다. J1 브리지 두 개의 저항과 접촉 안정성, 보드 단독 J1 전원·리턴 ↔ Box VIN/GND/IGN 간 직류 경로 없음, J3 ↔ 전방 리턴 분리, 13/15 독립 통과와 정품 연결 후 루프를 확인한다. 실물 대비 3D 모델과 부품 외곽 공차·절연 등급·케이스·인장 완화·진동·온도·DFM 검증은 남아 있다.
2. 차량과 분리된 벤치에서 서로 절연된 전류 제한 전원을 쓴다. 공통 접지 계측기로 두 영역을 묶지 않는다. 전압은 두 영역 각각 0, 9, 12, 14.4, 16 V 조합으로 모의 부하부터 시험한다. 실제 Box에는 제조사 정격 안에서만 인가한다. 단독 전원·역순 기동·한쪽 단선·브라운아웃에서 역급전과 의도하지 않은 IGN이 없는지 확인한다. J3 개방 또는 Box 무전원이면 IGN 활성화가 없어야 한다. 실제 Box의 SBU2와 Panda 판정, 주차 대기전류 및 깨어남을 기록한다.
3. 차량별 레이더 전원과 실제 IGN의 시계열 일치, 잠금 후 깨움, 위험한 단선 시 영향, 오류코드와 진단 허용치가 확인될 때까지 설치하지 않는다. CAN FD는 실제 피그테일과 커넥터를 포함해 종단, 파형, 지연, 반사, 오류 카운터를 원본과 비교한다. 120 Ω 제어 임피던스 보장 설계가 아니다. 용량과 배선 보호 정격, 과도전압, 열·진동 시험 전 퓨즈 및 양산 사양은 미확정이다. Gerber, 부품 발주 및 실차 작업은 제외했다.

## 출처
- https://github.com/commaai/hardware/blob/master/harness/v3/Ford_Q4_Harness.pdf p.1, 2025-03-07
- https://github.com/commaai/hardware/blob/master/harness/v3/Harness_Box.pdf p.1, 2024-08-20
- 2025 Explorer Ford WSM PDF pp.18828–18829, 18316, 18873, 12238–12240, 12353–12355. 한국 사양 실물 미확인.
- https://www.vishay.com/docs/84949/voma618a.pdf pp.1,3,8
- https://assets.nexperia.com/documents/data-sheet/BSS84AK.pdf pp.1–3
- Molex 5018760000-SD sheets 1–3 https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/501/501876/5018762840_sd.pdf

## B2H 두 개를 직접 조립할 때의 예산

2026년 12월 26일 기준 한국 배송을 가정한 예산이다. 같은 기판 5장을 주문하고 2장에만 부품을 실장하는 방식이다. 주문 전 재고와 단가, 최소 구매 수량, 별도 배송 여부를 확인한다.

| 항목 | 구매 기준 | 두 개 합계 |
|---|---|---:|
| [PCB 제작](https://jlcpcb.com/) | 2층 FR-4, 1.6 mm, 20 × 43 mm, 5장 중 3장 예비 | 3,000~6,000원 |
| [광커플러](https://www.digikey.kr/en/products/detail/vishay-semiconductor-opto-division/VOMA618A-4X001T/10821468)와 [MOSFET](https://www.digikey.kr/en/products/detail/nexperia-usa-inc/BSS84AK-215/2779831) | 각각 2개 | 약 6,000원 |
| 다이오드와 1206 저항 | D1·D2 각 2개, 3.3 kΩ 4개, 47 kΩ 2개, 10 kΩ 4개 | 2,000~4,000원 |
| [J1 헤더](https://www.digikey.kr/en/products/detail/molex/5018761840/2818888) | 2개 | 약 4,400원 |
| [J2 하우징](https://www.digikey.kr/en/products/detail/molex/5016461800/1787763)과 [후보 단자](https://www.digikey.kr/ko/products/detail/molex/5016481000/3045250) | 하우징 2개, 단자 30개 | 5,000~7,000원 |
| [부품 배송](https://www.digikey.kr/ko/help-support/delivery-information/delivery-time-and-cost) | DigiKey 원화 일반 주문 6만원 미만, 한 번에 배송 가정 | 20,000원 |
| PCB 배송 | 별도 배송 예산 | 5,000~15,000원 |

배송 포함 약 **4.5만~6.3만원**이다. 수작업이므로 SMT 외주비는 없다. 별도 세금, 전선, H1과 R6, 예비 부품, 절연재, 기구물, 공구 및 인건비는 제외했다. 부품 배송을 유료로 두 번 받거나 별도 판매자에게 구매하면 비용이 달라진다.
