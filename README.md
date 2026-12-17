<!-- GitHub Profile README | wlgptjd333/wlgptjd333 · 이미지는 scripts/make_assets.py로 만든다 -->

<div align="center">

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/header-dark.svg"/><img src="assets/6487d936/header-light.svg" width="100%" alt="지혜성 Hyesung Ji — 사람의 동작을 인식하는 비전 AI를 만듭니다. Pose Estimation · Action Recognition · Model Serving"/></picture>

<a href="#-projects"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-nav-projects-dark.svg"/><img src="assets/6487d936/btn-nav-projects-light.svg" height="36" alt="Projects"/></picture></a> <a href="#-tech-stack"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-nav-stack-dark.svg"/><img src="assets/6487d936/btn-nav-stack-light.svg" height="36" alt="Tech Stack"/></picture></a> <a href="https://byhyesung.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-home-dark.svg"/><img src="assets/6487d936/btn-home-light.svg" height="36" alt="byhyesung.com"/></picture></a>

</div>

<br/>

## 🚀 Projects

<a href="https://github.com/wlgptjd333/body-hero"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/project-body-hero-dark.svg"/><img src="assets/6487d936/project-body-hero-light.svg" width="100%" alt="01 Body Hero (팀장 · 졸업작품): 웹캠 하나로 펀치 · 어퍼컷 · 가드 · 스쿼트를 인식해 몬스터와 싸우는 2D 복싱 게임입니다. 동작 7가지 분류 정확도 99.03%, GPU 없이 30 FPS"/></picture></a>

<a href="https://github.com/wlgptjd333/body-hero"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-github-dark.svg"/><img src="assets/6487d936/btn-github-light.svg" height="36" alt="GitHub"/></picture></a> <a href="https://github.com/wlgptjd333/body-hero/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-download-dark.svg"/><img src="assets/6487d936/btn-download-light.svg" height="36" alt="Download"/></picture></a>

<details>
<summary><b>자세히 보기</b></summary>
<br/>
<table>
<tr><td width="80" nowrap><b>역할</b></td><td><b>팀장</b> · 팀장, 개발 총괄 (동작 인식 모델, 게임, 배포)</td></tr>
<tr><td nowrap><b>문제</b></td><td>전용 컨트롤러나 VR 장비 없이, 일반 웹캠 하나로 펀치 · 어퍼컷 · 가드 · 스쿼트 인식</td></tr>
<tr><td nowrap><b>한 일</b></td><td>MediaPipe Pose 33개 관절 → 어깨 중심 정규화 → <b>4프레임 Conv1D</b> 경량 모델로 7가지 동작 분류 → 4단계 후처리(EMA · 히스테리시스 · 어퍼컷 게이팅 · 쿨다운) → UDP로 Godot 게임에 전달</td></tr>
<tr><td nowrap><b>결과</b></td><td>분류 정확도 <b>99.03%</b>(녹화 단위 홀드아웃) · 파라미터 19,783개 · 프레임당 약 11 ms로 <b>GPU 없이 30 FPS</b> · v1.1에서 어퍼컷 인식 <b>37.3% → 91.0%</b>, 다른 공격이 먼저 나간 비율 24.8% → 4.0%</td></tr>
<tr><td nowrap><b>한계</b></td><td>어퍼컷 수치는 실험자 1명의 플레이 기록 재생 결과 · 처음 보는 녹화 묶음(5겹 교차검증)에서는 정확도 87~91%</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/wlgptjd333/store-anomaly-service"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/project-store-dark.svg"/><img src="assets/6487d936/project-store-light.svg" width="100%" alt="02 무인 상점 이상행동 인식 (개인 프로젝트): CCTV를 가정해 2D 자세 시퀀스로 이상행동 17가지를 구분하고, Django · FastAPI 웹 서비스로 제공합니다. 처음 보는 사람(Test) 정확도 90.2%, 8초 영상 분석 4.3초(RTX 3060)"/></picture></a>

<a href="https://github.com/wlgptjd333/store-anomaly-service"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-github-dark.svg"/><img src="assets/6487d936/btn-github-light.svg" height="36" alt="GitHub"/></picture></a>

<details>
<summary><b>자세히 보기</b></summary>
<br/>
<table>
<tr><td width="80" nowrap><b>역할</b></td><td><b>개인 작업</b> · 모델 학습부터 웹 서비스까지 혼자 개발 · 학습 영상은 5명의 동작을 직접 촬영</td></tr>
<tr><td nowrap><b>문제</b></td><td>무인 상점 영상 속 기물 파손 · 폭력 · 장시간 머묾 · 도난 의심 · 쓰러짐 등 이상행동을 사람별로 구분하고 기록 · 통계로 관리</td></tr>
<tr><td nowrap><b>한 일</b></td><td>촬영 영상 255개 → <code>YOLO11m Pose</code> 관절 17개 → 몸 크기 정규화 → 30단계 시퀀스 + 현장식 증강 → <b>ExtraTrees + 1D-CNN</b> · 서비스: <b>Django + DRF</b> → <b>Celery · Redis</b> 대기열 → <b>FastAPI(GPU)</b> 추론 → PostgreSQL · 대시보드 · Docker Compose 서비스 5개 · IP Webcam 실시간 보기</td></tr>
<tr><td nowrap><b>결과</b></td><td>다른 날 찍은 처음 보는 사람(Test S05) 정확도 <b>90.2%</b> · 현장처럼 바꾼 영상 73.7% → <b>88.2%</b> · 8초 영상 분석 약 <b>4.3초</b>(RTX 3060), 실시간 보기 약 25 fps · 단위 테스트 44개 push마다 CI 실행</td></tr>
<tr><td nowrap><b>한계</b></td><td>학습 데이터가 5명 · 한 장소뿐이라 다른 사람 · 장소 · 카메라 높이에서 성능 저하 가능 · 17개 중 하나를 반드시 고르는 구조라 "정상 행동"은 판정 불가(신뢰도 30% 미만은 판단 불확실로 표시)</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/wlgptjd333/bean-leaf-disease-api"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/project-beans-dark.svg"/><img src="assets/6487d936/project-beans-light.svg" width="100%" alt="03 콩잎 질병 분류 API: 콩잎 사진을 정상 · 각진잎반점병 · 녹병으로 나누는 ResNet-18 모델을 FastAPI로 서빙합니다. Test 정확도 97.7%(기준선 71.9%), 동기 API 응답 22 ms"/></picture></a>

<a href="https://github.com/wlgptjd333/bean-leaf-disease-api"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-github-dark.svg"/><img src="assets/6487d936/btn-github-light.svg" height="36" alt="GitHub"/></picture></a>

<details>
<summary><b>자세히 보기</b></summary>
<br/>
<table>
<tr><td width="80" nowrap><b>문제</b></td><td>출력층만 학습한 기준선의 Test 정확도 71.9%</td></tr>
<tr><td nowrap><b>한 일</b></td><td><code>ResNet-18</code> Fine-tuning 실험 3종 비교(학습 범위 · Epoch · 학습률) · <b>Validation으로만</b> 모델 선택, Test는 1회만 평가 · API 응답 시간 · 캐시 · 동기/비동기 측정</td></tr>
<tr><td nowrap><b>결과</b></td><td>Test 정확도 <b>71.9% → 97.7%</b>(128장 중 125장) · 녹병 재현율(Validation) 64.4% → 95.6% · 동기 응답 <b>22 ms</b>(캐시 1.4 ms) · 기능 테스트 18 / 18 통과</td></tr>
<tr><td nowrap><b>한계</b></td><td>실험마다 학습 1회라 시드별 분산 미측정 · Worker 수를 늘린 부하 시험 미실시</td></tr>
</table>
</details>

<br/>

## 🧩 More

<a href="https://github.com/ariuck/group_3"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/other-kimchi-dark.svg"/><img src="assets/6487d936/other-kimchi-light.svg" width="49%" alt="조각김치 이물 검출 (팀원 · 라벨링 · 데이터 검수 · 완료): 직접 만든 라벨링 도구로 사진 900장을 교차검수하고 YOLO11 검출 성능을 높였습니다. Validation mAP50–95 0.470 → 0.749 · 최종 Test 0.639"/></picture></a> <a href="https://github.com/wlgptjd333/coin-float"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/other-coinfloat-dark.svg"/><img src="assets/6487d936/other-coinfloat-light.svg" width="49%" alt="CoinFloat (Android · Web · 운영 중): 다른 앱 위에 떠 있는 작은 실시간 시세 창. 직접 쓰면서 계속 고쳐 배포하고 있습니다. WebSocket 실시간 체결 수신 · 자동 재연결"/></picture></a>

<br/>

## 🛠 Tech Stack

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/stack-dark.svg"/><img src="assets/6487d936/stack-light.svg" width="100%" alt="AI · Vision: Python, PyTorch, TensorFlow, MediaPipe, YOLO Pose, OpenCV / Serving: FastAPI, Celery, Redis, PostgreSQL, Docker / App · Game: Godot 4, Kotlin, JavaScript, WebSocket"/></picture>

<br/>

## 📫 Contact

<a href="https://byhyesung.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-home-dark.svg"/><img src="assets/6487d936/btn-home-light.svg" height="36" alt="byhyesung.com"/></picture></a> <a href="mailto:hello@byhyesung.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/6487d936/btn-email-dark.svg"/><img src="assets/6487d936/btn-email-light.svg" height="36" alt="hello@byhyesung.com"/></picture></a>
