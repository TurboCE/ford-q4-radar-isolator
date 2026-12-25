# Ford Q4 radar isolator · B2

2025 Explorer ST-Line TRON용 벤치 평가 설계. 차량 장착 및 제작 승인 전이다. 이전 초안의 P13 IGN 지시, 입력 리턴 표기, BOM과 주문 지침은 폐기한다. docs/schematic.png 등 과거 그림은 B2 제작 근거로 사용하지 않는다.

[설계 설명](hardware/B2/README_KO.md) · [회로도](hardware/B2/Q4B.pdf) · [핀맵](docs/pinout.md) · [검증 결과](hardware/B2/Validation.txt) · [B1 보존본](hardware/B1)

## B2 조립 예상도

| 내부 배치 | 수축튜브 적용 |
|---|---|
| ![부품 실장](hardware/B2/render/B2_open.jpg) | ![수축튜브](hardware/B2/render/B2_sleeve.jpg) |

PCB 패드 및 트레이 형상은 설계 파일을 기준으로 했다. 커넥터 외형, 전선 색상과 경로, 수축튜브는 공간 검토용 예시다. 배선 작업에는 핀맵을 사용한다.

![일자형 어댑터 배치](hardware/B2/B2_inline.png)
![절연 신호 경로](hardware/B2/Ford_Q4_B2.png)

## 전원 정책

- Comma 4 전원은 Box 4핀 단일 상시전원에서 유지한다. IGN만 레이더 전압에 따라 바뀐다. MCU, 별도 펌웨어, 릴레이 및 타이머가 없다. 포토커플러와 P채널 MOSFET이 있는 전자회로다.
- J3는 후방 우측 리턴 감지선이다. VIN, 섀시와 전방 CCM 리턴 모두 연결 금지. 정품 18핀 밖의 별도 분기가 필요하다.
- 레이더 OFF 시 R3, R4의 정적 분압 경로가 끊어진다. B1과 같은 회로이며 B1 대비 암전류 감소를 실측하지 않았다. 전체 차량 방전 방지 기능이나 배터리 차단기는 없다.
- [주차 시 전류 검사](docs/parking.md) 및 CASE/전원 시험을 마칠 때까지 실차 사용을 보류한다.

KiCad 10에서 hardware/B2/Q4B.kicad_pro를 열고 python hardware/B2/verify.py 로 회귀 검사를 실행한다. B1, B2는 각 디렉터리의 라이브러리를 함께 사용한다.
