# 로고스의 난수 — 1부 인터랙티브 MUD

《로고스의 난수》 1부 **'신의 대리인'** (EP.01 ~ EP.06)을 직접 선택으로 걷는 인터랙티브 텍스트 게임입니다.
6장 · 장면 80여 개 · 엔딩 7종(정사 1 · 히든 3 · 배드 3).

- 플레이: https://logos-rng.github.io/
- 1장부터: https://logos-rng.github.io/?ep=1
- 6장(루카스 시점)부터: https://logos-rng.github.io/?ep=6

## 2부 인터랙티브 MUD (7~12화)

《로고스의 난수》 2부 **'사지로 내몰린 밤'** (EP.07 ~ EP.12). 6장 · 엔딩 7종(정사 1 · 히든 3 · 배드 3).

- 플레이: https://logos-rng.github.io/part2/
- 7장부터: https://logos-rng.github.io/part2/?ep=7
- 12장부터: https://logos-rng.github.io/part2/?ep=12

## 3부 인터랙티브 MUD (13~18화)

《로고스의 난수》 3부 **'어둠 속의 붉은 점'** (EP.13 ~ EP.18). 6장 · 엔딩 7종(정사 1 · 히든 3 · 배드 3).

- 플레이: https://logos-rng.github.io/part3/
- 13장부터: https://logos-rng.github.io/part3/?ep=13
- 18장부터: https://logos-rng.github.io/part3/?ep=18

## 무엇이 있나

- **시점 전환**: 1~5장은 이안, 6장은 루카스.
- **상태창**: 신뢰 · 위험 · 단서. 선택에 따라 수치가 바뀌고 단서 노트에 기록됩니다.
- **7개의 결말**: 정사 1, 히든 3, 배드 3. 마지막 장의 분기와 그때까지 모은 단서·신뢰도가 결말을 가릅니다.
- **이어하기 / 엔딩 수집**: 진행 상황과 찾은 엔딩은 브라우저 localStorage에만 저장됩니다. 서버도, 추적도 없습니다.

## 링크

- 유튜브 채널 — 심야 SF 도서관: https://www.youtube.com/@midnight_sf_lib
- 1부 통합본: https://youtu.be/12F-ou1x5Bs
- 2부 통합본: https://youtu.be/ITlOYVTMgqk
- 3부 통합본: https://youtu.be/aQgeadjppd4
- 1화 영상판: https://youtube.com/shorts/9CO1BSg3cvs
- 2화 영상판: https://youtube.com/shorts/CmJxyIL9PXc
- 2부 인터랙티브: https://logos-rng.github.io/part2/
- 3부 인터랙티브: https://logos-rng.github.io/part3/
- 소설 원문: https://midnight-sf-lib.tistory.com
- 3부 통합본(티스토리): https://midnight-sf-lib.tistory.com/25

## 파일

| 파일 | 설명 |
| --- | --- |
| `index.html` | 화면 골격 |
| `style.css` | 스타일 (모바일·PC 반응형) |
| `game.js` | 시나리오 노드 · 분기 엔진 |
| `part2/index.html` · `part2/style.css` · `part2/game.js` | 2부(7~12화) 게임. 같은 엔진, 별도의 저장 키 |
| `part3/index.html` · `part3/style.css` · `part3/game.js` | 3부(13~18화) 게임. 같은 엔진, 별도의 저장 키 |

정적 파일 세 개로 동작합니다. 빌드 과정 없음.
