<!-- 이미지는 scripts/make_assets.py로 만든다. 머리 그림은 Body Hero 실제 플레이 기록 재생 (scripts/hero.py) -->

<picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/14486740/header-still.svg"/><img src="assets/14486740/header.svg" width="100%" alt="지혜성 Hyesung Ji. 카메라 속 움직임을 읽는 AI를 만듭니다. Body Hero 실제 플레이 기록에서 관절 좌표와 모델이 낸 동작 확률을 재생하는 그림"/></picture>

<p align="center"><sub>손으로 그린 동작이 아니라, 실제 플레이에서 저장한 관절 좌표와 게임 모델의 출력입니다. (동작 6개 발췌)</sub></p>

## Selected Work

<a href="https://github.com/wlgptjd333/body-hero"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/project-body-hero-dark.svg"/><img src="assets/14486740/project-body-hero-light.svg" width="100%" alt="Body Hero: 웹캠 하나로 하는 2D 복싱 게임"/></picture></a>

<a href="https://github.com/wlgptjd333/body-hero"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-code-dark.svg"/><img src="assets/14486740/btn-code-light.svg" height="34" alt="Code"/></picture></a> <a href="https://github.com/wlgptjd333/body-hero/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-download-dark.svg"/><img src="assets/14486740/btn-download-light.svg" height="34" alt="Download"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>역할</b></td><td>팀장. 동작 인식 모델과 게임 대부분을 개발</td></tr>
<tr><td width="72" nowrap><b>설계</b></td><td>MediaPipe Pose 관절 33개 → 어깨 중심 정규화 → 4프레임 1D-CNN → 4단계 후처리 → UDP → Godot. 모델은 파라미터 <b>19,783개, 269 KB</b></td></tr>
<tr><td width="72" nowrap><b>결과</b></td><td>녹화 단위 홀드아웃 <b>99.03%</b>, 프레임당 약 11 ms. v1.1에서 어퍼컷 인식을 <b>37.3% → 91.0%</b>로 개선</td></tr>
<tr><td width="72" nowrap><b>한계</b></td><td>처음 보는 녹화 묶음에서는 87–91%. 어퍼컷 수치는 실험자 1명의 플레이 기록 기준</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/wlgptjd333/store-anomaly-service"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/project-store-dark.svg"/><img src="assets/14486740/project-store-light.svg" width="100%" alt="무인 상점 이상행동 인식: 사람별 행동 17가지를 구분하는 웹 서비스"/></picture></a>

<a href="https://github.com/wlgptjd333/store-anomaly-service"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-code-dark.svg"/><img src="assets/14486740/btn-code-light.svg" height="34" alt="Code"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>역할</b></td><td>모델 학습, 추론 서버, 웹 서비스까지 단독 개발. 5명의 동작을 촬영한 영상 255개로 학습</td></tr>
<tr><td width="72" nowrap><b>설계</b></td><td>YOLO11m Pose + ByteTrack → 30단계 관절 시퀀스 → ExtraTrees + 1D-CNN 앙상블. 추론은 Celery 대기열로 분리해 웹 요청을 막지 않음</td></tr>
<tr><td width="72" nowrap><b>결과</b></td><td>다른 날 찍은 처음 보는 사람에서 <b>90.2%</b>. 현장처럼 바꾼 영상은 <b>73.7% → 88.2%</b>. 8초 영상을 약 4.3초에 분석(RTX 3060)</td></tr>
<tr><td width="72" nowrap><b>한계</b></td><td>데이터가 5명, 한 장소. 17가지 중 하나를 고르는 구조라 "정상"은 따로 판정하지 않음</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/wlgptjd333/coin-float"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/project-coinfloat-dark.svg"/><img src="assets/14486740/project-coinfloat-light.svg" width="100%" alt="CoinFloat: 다른 앱 위에 떠 있는 실시간 시세와 고급 차트"/></picture></a>

<a href="https://github.com/wlgptjd333/coin-float"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-code-dark.svg"/><img src="assets/14486740/btn-code-light.svg" height="34" alt="Code"/></picture></a> <a href="https://coinfloat.byhyesung.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-live-dark.svg"/><img src="assets/14486740/btn-live-light.svg" height="34" alt="Open web app"/></picture></a> <a href="https://github.com/wlgptjd333/coin-float/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-download-dark.svg"/><img src="assets/14486740/btn-download-light.svg" height="34" alt="Download"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>역할</b></td><td>기획, 개발, 배포, 운영 전부</td></tr>
<tr><td width="72" nowrap><b>설계</b></td><td>차트는 웹 표준 JS로 한 번만 만들고 Android와 웹이 같이 사용. 시세는 거래소 WebSocket에서 기기로 직접 수신</td></tr>
<tr><td width="72" nowrap><b>운영</b></td><td><code>main</code>에 합치면 CI가 테스트하고 서명된 APK와 웹을 함께 배포</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/wlgptjd333/key-flow"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/project-keyflow-dark.svg"/><img src="assets/14486740/project-keyflow-light.svg" width="100%" alt="KeyFlow: 키보드와 마우스 입력을 녹화하고 글자로 고쳐 반복하는 자동화 도구"/></picture></a>

<a href="https://github.com/wlgptjd333/key-flow"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-code-dark.svg"/><img src="assets/14486740/btn-code-light.svg" height="34" alt="Code"/></picture></a> <a href="https://github.com/wlgptjd333/key-flow/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-download-dark.svg"/><img src="assets/14486740/btn-download-light.svg" height="34" alt="Download"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>역할</b></td><td>기획, 개발, 배포 전부</td></tr>
<tr><td width="72" nowrap><b>설계</b></td><td>녹화한 입력을 읽을 수 있는 스크립트로 변환. <code>press</code>, <code>wait</code>, <code>loop</code>, <code>if</code>와 화면 이미지 조건을 지원하는 언어와 편집기를 직접 구현</td></tr>
<tr><td width="72" nowrap><b>선택</b></td><td>Windows에 기본으로 있는 .NET Framework만 사용. 최신 런타임 대신 설치 없는 100 KB 파일을 택함</td></tr>
<tr><td width="72" nowrap><b>한계</b></td><td>백그라운드 입력은 일반 프로그램에서만 동작. 코드 서명이 없어 첫 실행 때 Windows 경고가 뜸</td></tr>
</table>
</details>

<br/>

## More

<a href="https://github.com/wlgptjd333/bean-leaf-disease-api"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/other-beans-dark.svg"/><img src="assets/14486740/other-beans-light.svg" width="49.5%" alt="콩잎 질병 분류: Test 정확도 71.9%에서 97.7%로"/></picture></a> <a href="https://github.com/ariuck/group_3"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/other-kimchi-dark.svg"/><img src="assets/14486740/other-kimchi-light.svg" width="49.5%" alt="조각김치 이물 검출: Validation mAP50–95 0.470에서 0.749로, 최종 Test 0.639"/></picture></a>

[vision-ai-lab](https://github.com/wlgptjd333/vision-ai-lab): 추론 모니터링, 모션캡처 웹, 합성 데이터 등 비전 AI 실험 모음

## How I Work

- **처음 보는 데이터로 평가합니다.** 녹화나 사람 단위로 나눠, 같은 녹화가 학습과 평가에 섞이지 않게 합니다.
- **Test는 최종 확인에만 씁니다.** 모델과 기준값은 Validation으로 고릅니다.
- **한계도 숫자로 적습니다.** 잘된 수치 옆에 안 되는 조건을 함께 둡니다.

## Stack

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/stack-dark.svg"/><img src="assets/14486740/stack-light.svg" width="100%" alt="Vision: Python, PyTorch, TensorFlow, MediaPipe, YOLO, OpenCV / Backend: FastAPI, Django, Celery, Redis, PostgreSQL, Docker / Client: Kotlin, JavaScript, Godot 4, C#, WebSocket"/></picture>

## Contact

<a href="https://byhyesung.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-home-dark.svg"/><img src="assets/14486740/btn-home-light.svg" height="36" alt="byhyesung.com"/></picture></a> <a href="mailto:hello@byhyesung.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/14486740/btn-email-dark.svg"/><img src="assets/14486740/btn-email-light.svg" height="36" alt="hello@byhyesung.com"/></picture></a>
