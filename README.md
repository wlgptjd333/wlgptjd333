<!-- 카드는 scripts/make_assets.py, 머리 그림은 scripts/render_hero.py로 만든다 -->

<picture><source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="hero/e718e314/header-still-dark.webp"/><source media="(prefers-reduced-motion: reduce)" srcset="hero/e718e314/header-still-light.webp"/><source media="(prefers-color-scheme: dark)" srcset="hero/e718e314/header-dark.webp"/><img src="hero/e718e314/header-light.webp" width="100%" alt="지혜성 Hyesung Ji. 소프트웨어 개발자. 복싱 게임부터 김치 검사까지. 실제 플레이 기록으로 움직이는 로봇과 동작 확률 그래프"/></picture>

<p align="center"><sub>Body Hero 실제 플레이 기록 · 인식이 잘된 동작 6개 발췌, 자세와 흔들림 보정</sub></p>

## Selected Work

<a href="https://github.com/wlgptjd333/body-hero"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/project-body-hero-dark.svg"/><img src="assets/30f738b2/project-body-hero-light.svg" width="100%" alt="Body Hero: 웹캠 하나로 하는 2D 복싱 게임"/></picture></a>

<a href="https://github.com/wlgptjd333/body-hero"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/btn-code-dark.svg"/><img src="assets/30f738b2/btn-code-light.svg" height="34" alt="Code"/></picture></a> <a href="https://github.com/wlgptjd333/body-hero/releases/latest"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/btn-download-dark.svg"/><img src="assets/30f738b2/btn-download-light.svg" height="34" alt="Download"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>설계</b></td><td>MediaPipe Pose 관절 33개 → 어깨 중심 정규화 → 4프레임 1D-CNN → 4단계 후처리 → UDP → Godot. 모델은 파라미터 <b>19,783개, 269 KB</b></td></tr>
<tr><td width="72" nowrap><b>결과</b></td><td>녹화 단위 홀드아웃 <b>99.03%</b>, 프레임당 약 11 ms. v1.1에서 어퍼컷 인식을 <b>37.3% → 91.0%</b>로 개선. 설정을 정한 뒤 새로 기록한 플레이에서는 73.5% → 88.2%</td></tr>
<tr><td width="72" nowrap><b>한계</b></td><td>처음 보는 녹화 묶음에서는 평균 89.5%(5겹, 81.8–93.8%). 학습 데이터를 녹화한 3명 외의 사람으로는 아직 재지 못했고, 어퍼컷 수치는 실험자 1명의 플레이 기록 기준</td></tr>
<tr><td width="72" nowrap><b>맡은 일</b></td><td>팀장, 개발 총괄 (동작 인식 모델, 게임, 배포)</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/ariuck/Conveyor_Belt_Foreign_Object_Detection_Program"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/project-kimchi-dark.svg"/><img src="assets/30f738b2/project-kimchi-light.svg" width="100%" alt="조각김치 이물 검출: 김치 사진 속 이물 찾기"/></picture></a>

<a href="https://github.com/ariuck/Conveyor_Belt_Foreign_Object_Detection_Program"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/btn-code-dark.svg"/><img src="assets/30f738b2/btn-code-light.svg" height="34" alt="Code"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>설계</b></td><td>검사 요청 → Django → Redis·Celery → FastAPI(YOLO11) → PostgreSQL. 라벨과 데이터 분할을 버전으로 관리하고, 채택 기준은 결과를 보기 전에 고정</td></tr>
<tr><td width="72" nowrap><b>결과</b></td><td>학습에 쓰지 않은 Test 81장에서 이물 5종 mAP50–95 <b>82.4% → 87.3%</b>. 이물 431개 중 408개를 찾고 틀린 표시는 10곳</td></tr>
<tr><td width="72" nowrap><b>한계</b></td><td>갈변은 9.5%로 아직 판정에 쓸 수 없음. 가장 정확한 모델은 1장에 1.9초라 실시간 검사에는 0.23초짜리(86.4%)를 사용. 정상 김치에서의 오검출과 실제 생산 라인은 검증 전</td></tr>
<tr><td width="72" nowrap><b>맡은 일</b></td><td>모델 개선, DB와 REST API, Docker 구성, 모니터링, CI, Jetson GPU 추론</td></tr>
</table>
</details>

<br/>

<a href="https://github.com/wlgptjd333/store-anomaly-service"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/project-store-dark.svg"/><img src="assets/30f738b2/project-store-light.svg" width="100%" alt="무인 상점 이상행동 인식: 카메라 영상 속 이상행동 17종 구분"/></picture></a>

<a href="https://github.com/wlgptjd333/store-anomaly-service"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/btn-code-dark.svg"/><img src="assets/30f738b2/btn-code-light.svg" height="34" alt="Code"/></picture></a>

<details>
<summary><b>설계와 결과</b></summary>
<br/>
<table>
<tr><td width="72" nowrap><b>설계</b></td><td>5명을 촬영한 영상 255개로 학습. YOLO11m Pose + ByteTrack → 30단계 관절 시퀀스 → ExtraTrees + 1D-CNN 앙상블. 추론은 Celery 대기열로 분리해 웹 요청을 막지 않음</td></tr>
<tr><td width="72" nowrap><b>결과</b></td><td>다른 날 찍은 처음 보는 사람 1명(영상 51개)에서 <b>90.2%</b>. 현장처럼 바꾼 영상은 <b>73.7% → 88.2%</b>. 8초 영상을 약 4.3초에 분석(RTX 3060)</td></tr>
<tr><td width="72" nowrap><b>한계</b></td><td>데이터가 5명, 한 장소. 17가지 중 하나를 고르는 구조라 "정상"은 따로 판정하지 않음</td></tr>
</table>
</details>

<br/>

## More

<a href="https://github.com/wlgptjd333/bean-leaf-disease-api"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/other-beans-dark.svg"/><img src="assets/30f738b2/other-beans-light.svg" width="100%" alt="콩잎 질병 분류: Test 정확도 71.9%에서 97.7%로"/></picture></a>

- [vision-ai-lab](https://github.com/wlgptjd333/vision-ai-lab): 추론 모니터링, 모션캡처, 합성 데이터 실험
- [CoinFloat](https://github.com/wlgptjd333/coin-float): 다른 앱 위에 떠 있는 실시간 코인 시세. Android 앱, [웹](https://coinfloat.byhyesung.com/)
- [KeyFlow](https://github.com/wlgptjd333/key-flow): 키보드·마우스 녹화와 반복, Windows

## Writing

- [정확도 99% 모델이 실제로는 20번 중 4번만 맞혔다](https://byhyesung.com/posts/2026/12/24/retraining-125-times/): 125번 학습하고 모델을 바꾸지 않은 이유

## How I Work

- 평가는 처음 보는 사람과 녹화로
- 모델 선택은 Validation으로
- 안 되는 것도 숫자로

## Stack

<picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/stack-dark.svg"/><img src="assets/30f738b2/stack-light.svg" width="100%" alt="Vision: Python, PyTorch, TensorFlow, MediaPipe, YOLO, OpenCV / Backend: FastAPI, Django, Celery, Redis, PostgreSQL, Docker / Client: Kotlin, JavaScript, Godot 4, C#, WebSocket"/></picture>

## Contact

<a href="https://byhyesung.com/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/btn-home-dark.svg"/><img src="assets/30f738b2/btn-home-light.svg" height="36" alt="byhyesung.com"/></picture></a> <a href="mailto:hello@byhyesung.com"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/30f738b2/btn-email-dark.svg"/><img src="assets/30f738b2/btn-email-light.svg" height="36" alt="hello@byhyesung.com"/></picture></a>
