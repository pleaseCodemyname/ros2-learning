# color_seeker

**말로 시키면 물체를 찾아가는 로봇** (ROS 2 Jazzy + Gazebo Harmonic + Nav2 + 검출 모델 + 로컬 STT + 로컬 LLM)

> "소화기로 가" → 지도가 없어도 스스로 방을 탐색해 지도를 그리고, 소화기가 보이면 다가가 도착한다 / "소화기 어디 있어?" → 기억한 지도 위치를 답한다

![demo](docs/demo_frontier.gif)

*저장한 지도 없이 시작. 왼쪽: Gazebo, 오른쪽 위: commander, 오른쪽 아래: RViz(slam_toolbox가 그리는 지도). "소화기로 가" → 제자리에서 한 바퀴 → 안 가 본 경계로 탐색 → 옆방에서 소화기 발견, 탐색 멈춤 → 빨간 상자에 막힘 → 다른 쪽으로 돌아가 도착(`4, True`). 가운데 구간은 4배속*

저장한 지도가 있을 때(AMCL)의 질문과 주행:

![demo_objects](docs/demo_objects.gif)

*왼쪽: Gazebo, 오른쪽 위: RViz(지도 + 기억한 물체의 노란 공과 이름표), 오른쪽 아래: commander. "소화기 어디 있어?"에 (4.84, −1.56)이라고 답하고, "소화기로 가" → 문을 지나 옆방 → 빨간 상자에 막힘 → 다른 쪽으로 돌아가 도착(`4, True`). 주행 구간은 3~4배속*

## 무엇을 하나

- 마이크로 말하거나 키보드로 한국어 명령을 입력하면, 로컬 STT(faster-whisper)가 글자로 바꾸고 로컬 LLM(Ollama, llama3.1:8b)이 **가라는 말인지 어디 있는지 묻는 말인지**와 **물체 목록**으로 바꾼다. STT, LLM, 검출 모델 모두 PC 한 대에서 돈다(처음 한 번 모델과 Gazebo Fuel 물체를 내려받을 때만 인터넷 필요)
- 찾는 물체: 빨강·파랑·초록 상자, 소화기, 공사 콘, 사무용 의자. 찾는 방법은 실행할 때 고른다: **글로 찾는 검출 모델**(OWLv2, `"fire extinguisher"`라는 글로 찾음, 여섯 개 전부) 또는 **색 마스크**(OpenCV, 기본값, 상자 세 개만)
- 물체 하나하나를 ROS 2 **액션** goal로 보낸다. "빨간색으로 갔다가 파란색으로 가"처럼 여러 곳이면 차례로 간다
- **본 물체의 지도 위치를 기억한다**: 카메라(어느 방향) + 라이다(몇 m) + tf(로봇이 지도 어디)로 계산하고, 파일에 저장해서 다시 켜도 남는다. RViz에 이름표로 보인다
- **방 두 개를 Nav2로 오간다**: 기억이 있으면 Nav2로 물체 앞까지, 마지막은 카메라와 라이다로. 처음 찾는 물체는 탐색하거나(아래) 둘러보기 지점을 돌며 찾고, 가는 도중 보이면 목적지를 그 물체 앞으로 바꾼다
- **처음 보는 곳에서는 스스로 탐색한다**: slam_toolbox가 그리는 지도에서 안 가 본 경계(frontier)를 찾아 Nav2로 가고, 찾던 물체가 보이면 탐색을 멈추고 그 물체로 간다
- **틀린 기억과 막힌 길을 처리한다**: 기억한 자리에 없으면 기억을 지우고 다시 찾고, 앞이 막히면 닿기 전에 멈춰 물체의 다른 쪽에서 다시 다가간다
- "멈춰", "그만"은 LLM을 거치지 않고 바로 취소한다. 모르는 말이면 하던 일을 계속하고, 가는 도중 "의자 어디 있어?"라고 물어도 하던 goal은 그대로 간다

## 구조

```mermaid
flowchart LR
    M[마이크] -->|parecord 16kHz wav| W[faster-whisper<br/>large-v3-turbo GPU]
    W -->|글자| C
    U[키보드 입력] --> C[commander<br/>액션 client]
    C <-->|HTTP JSON| L[Ollama<br/>llama3.1:8b]
    C -->|go_to_color goal<br/>feedback / result| S[color_seeker<br/>액션 server]
    G[Gazebo<br/>카메라·라이다·diff-drive] -->|/camera/image /scan<br/>/odom /tf /clock /joint_states| B[ros_gz_bridge]
    B --> S
    B --> N[Nav2<br/>planner·controller]
    B --> R[robot_state_publisher]
    C <-->|where_is 서비스| S
    S -->|navigate_to_pose goal / 취소| N
    S -->|/explore 시작·멈춤| X[frontier<br/>경계 찾기]
    X -->|/explore_done| S
    X -->|navigate_to_pose goal / 취소| N
    T[slam_toolbox] -->|/map| X
    T -->|/map, tf map→odom| N
    B --> T
    S -->|/seen_objects 마커| V[RViz]
    S <-->|2초마다 저장, 켤 때 불러오기| F[(기억 파일 JSON)]
    S -->|/cmd_vel 카메라 주행| B
    N -->|/cmd_vel 지도 주행| B
    B --> G
```

| 노드 | 역할 | 입력 | 출력 |
|---|---|---|---|
| `commander` | (음성 → 글자) → 문장 → 물체 목록 → goal을 순서대로, 질문이면 위치 묻기 | 마이크 또는 키보드, Ollama 응답 | `go_to_color` goal / 취소, `where_is` 요청 |
| `color_seeker` | 찾기(색 마스크 또는 OWLv2) + 위치 기억 + Nav2 지시 + 마지막 카메라 주행 | `/camera/image`, `/odom`, `/scan`, `/front_distance`, tf `map → base_link`, goal | `/cmd_vel`, `navigate_to_pose` goal, feedback, result, `where_is` 응답, `/seen_objects` |
| `front_distance` (C++, `color_seeker_cpp`) | 라이다 정면 ±0.0654 rad(8칸) 중 가장 가까운 거리. color_seeker가 멈출지 정할 때 쓴다 | `/scan` | `/front_distance` |
| `robot_state_publisher` | URDF + 바퀴 각도 → 부품 tf | `/joint_states` | `/tf`, `/tf_static` |
| `frontier` | 지도에서 안 가 본 경계를 골라 차례로 Nav2 goal (시킬 때만) | `/map`, `/explore` 서비스 | `navigate_to_pose` goal / 취소, `/explore_done`, `/frontiers` 마커 |
| Nav2 (`nav2_bringup`) | 경로 계획, 장애물 피해 주행 | `/scan`, `/odom`, `/tf`, 지도 | `/cmd_vel` |
| slam_toolbox 또는 AMCL | 탐색할 때는 slam_toolbox(지도를 그리며 위치 추정), 저장한 지도를 쓸 때는 AMCL(위치만 추정). 둘 중 하나만 켠다 | `/scan`, `/tf` | `/map`(slam), tf `map → odom` |

Nav2가 운전하는 동안 `color_seeker`는 카메라 주행을 끄고(`target_color = None`) 손을 떼서, 두 쪽이 `/cmd_vel`을 동시에 보내지 않는다. Nav2 goal도 **한 번에 한 노드만** 보낸다: `color_seeker`가 `/explore`로 탐색을 시키는 동안은 `frontier`가 보내고, 탐색을 멈춘 뒤에 `color_seeker`가 보낸다.

액션 인터페이스 (`color_seeker_interfaces/action/GoToColor`)
```
string color               # goal: red / blue / green / fire_extinguisher / traffic_cone / office_chair
---
bool success               # result
---
int32 pixel_count          # feedback: 화면 안 목표의 칸 수(owlv2는 사각형 넓이)
string state               # feedback: searching / exploring / navigating / approaching
float32 distance_remaining # feedback: navigating일 때 Nav2가 알려 준 남은 경로 길이(m)
```

서비스 인터페이스 (`color_seeker_interfaces/srv/WhereIs`)
```
string name                # 요청: 물체 이름
---
bool found                 # 응답: 본 적 있나
float32 x                  # 지도 위치 (m)
float32 y
float32 seconds_ago        # 마지막으로 본 뒤 지난 시간(초)
```

로봇(`urdf/robot.urdf`): 상자 몸통 + 바퀴 2개(diff-drive 플러그인) + 캐스터 + 앞쪽 카메라(320×240, 시야각 60°, 0.1 rad 아래로 숙임) + 위쪽 라이다(360칸, 0.12~10m, 바퀴·카메라에 가리지 않게 받침 위 0.13m). URDF, world, 상자 SDF는 직접 작성, 소화기·콘·의자는 Gazebo Fuel 모델을 include.

world(`worlds/world.sdf`): 4m × 4m 방 두 개(방 A x −2 ~ 2, 방 B x 2 ~ 6)를 칸막이로 나누고 1m 문 하나.

| | 방 A (출발점 (0, 0)) | 방 B |
|---|---|---|
| 상자 | 파랑 (1.0, −0.4), 초록 (−1.0, 0.0) | 빨강 (4.5, −1.0) |
| Fuel 물체 | 공사 콘 (0.9, −1.3), 의자 (−1.2, 1.2) | 소화기 (5.0, −1.5) |

방 B의 물체는 출발점에서 칸막이에 가려 안 보인다. 지도(`maps/room.*`)는 slam_toolbox로 만들었고, 상자와 물체는 지도를 만든 뒤에도 옮길 수 있다.

## 동작 원리

**사진 → 숫자 (detector에 따라 둘 중 하나)**

사진 한 장에서 `area`(얼마나 크게 보이나), `cx`(가로 어디에 있나, 0~319), 그리고 물체의 왼쪽 끝·오른쪽 끝·아랫변을 뽑는다. 아래 판단은 두 방법이 같은 코드를 쓴다.

- `detector:=color` (기본): `cv2.inRange`로 목표 색 범위 안의 칸만 255인 마스크를 만들고, `cv2.connectedComponentsWithStats`로 붙어 있는 칸끼리 덩어리로 나눠 **가장 큰 덩어리 하나**의 칸 수(`area`)와 가운데(`cx`)를 쓴다. 범위는 Gazebo 조명에서 실제 칸 값을 재서 정했다(SDF에 `1 0 0 1`로 적은 빨강도 렌더링 결과는 R 100~116)
- `detector:=owlv2`: OWLv2(`google/owlv2-base-patch16-ensemble`)에 사진과 글 여섯 개(`"red box"`, …, `"fire extinguisher"`, `"traffic cone"`, `"office chair"`)를 **한 번에** 넣고, 글마다 점수가 가장 높은 사각형 하나를 고른다. 서로 다른 글의 사각형이 많이 겹치면(IoU 0.5 초과) 점수가 높은 쪽만 남긴다. `area` = 사각형 가로 × 세로, `cx` = 사각형 가운데. 찾을 이름과 모델에 넣을 글은 딕셔너리(`target_texts`) 하나로 정해서, 물체를 늘릴 때 노드에서는 한 줄만 더하면 된다(commander의 LLM 목록에도 이름을 더한다)

**판단**
1. 멀리 본 것(카메라로 잰 바닥 거리 2.5m 초과)은 못 본 것으로 친다. 카메라 주행은 지도를 안 보니 멀리는 Nav2에 맡긴다
2. 안 보이면 (`area` 0)
   - 조금 전까지 가까이(멈출 거리 + 0.5m 안) 보고 있었으면 → 사진 가운데 ±20칸 방향의 라이다 거리로 계속 다가가고, 멈출 거리 안이면 도착
   - 놓친 지 사진 3장 이내면 → 마지막 목표 방향을 유지
   - 그 외 → 회전하며 찾기 (기억한 방향이 있으면 그쪽으로)
3. 라이다 거리가 `stop_distance`(0.45m) + 물체별 추가 거리(의자 0.43m)보다 가까우면 → 정지, 도착. 칸 수 `stop_count`(70000)는 라이다가 못 볼 때의 안전장치
4. 그 외에는 `cx`를 world 기준 목표 방향으로 바꿔 저장만 한다: `목표 yaw = 찍었을 때 yaw + (160 − cx) / 320 × 시야각`

**회전·직진은 odometry 콜백에서 (약 41Hz)**: 저장된 목표 yaw와 지금 yaw의 차이가 ±0.065 rad(화면 ±20칸) 밖이면 그쪽으로 회전, 안이면 직진. 직진하기 전에 도착을 먼저 검사하고(마지막 거리 < 멈출 거리 + 0.2m, 정면 라이다 < 멈출 거리), 아니면 라이다 점 중 로봇 앞 통로(앞 0.32m, 좌우 0.22m)에 들어온 것이 있으면 멈추고 "막힘"으로 표시한다. 사진 판단이 느려도 몸은 빠른 루프로 조종한다(아래 "검출은 느리고 몸은 빠르게")

**방향 기억**: 사진마다 찾을 수 있는 물체를 모두 찾아서(color는 색마다 마스크, owlv2는 위의 모델 한 번), 보이는 물체는 `찍었을 때 yaw + (160 − cx) / 320 × 시야각`을 world 기준 방향으로 저장한다. goal이 없을 때도 기억한다. 목표가 화면 밖이면 `atan2(sin d, cos d)`로 정리한 각도 차의 부호를 보고 짧은 쪽으로 돈다(뒤쪽 빨강: 항상 왼쪽이면 3.51 rad, 지금은 2.78 rad). 기억한 방향에 도착했는데(각도 차 0.1 rad 미만) 여전히 안 보이면 그 기억을 지우고 한 방향으로 돌며 다시 찾는다.

**지도 위치 기억 (Nav2)**: 방향 기억은 "그 자리에서 본 방향"이라 로봇이 움직이면 틀려진다. 그래서 보이는 물체는 지도 위치도 같이 적는다.
1. 카메라: 물체의 왼쪽 끝과 오른쪽 끝을 각도로 `angle = (160 − x) / 320 × 시야각` (정면 0, 왼쪽 +)
2. 라이다: 그 두 각도 사이의 칸 `round((angle − angle_min) / angle_increment)` 중 **가장 가까운 칸**의 거리 `d`와 각도 (라이다도 정면 0, 반시계 +라서 각도를 그대로 쓴다)
3. tf `map → base_link`: 로봇의 지도 위치 `(rx, ry, ryaw)`
4. 물체 위치 = `(rx + d·cos(ryaw + angle), ry + d·sin(ryaw + angle))` → `seen_pos[이름]`, 본 시각 → `seen_time[이름]`

적기 전에 두 가지를 검사한다: 라이다 거리가 0.6~3.0m이고, **카메라만으로 잰 바닥 거리**와의 비율(라이다 ÷ 카메라)이 0.8~1.5인가. 카메라 거리는 물체 아랫변이 바닥에 닿는 점으로 잰다: `0.175 / tan(0.1 + atan((ymax − 120) / 277)) + 0.175` (카메라 높이 0.175m, 숙인 각도 0.1 rad, 277 = 칸 단위 초점 거리).

원점에서 본 파랑은 (0.85, −0.34)로, 상자 앞면(x 0.85)과 맞는다. 다가가는 동안에도, 반대쪽에서 봐도 5cm 안에서 같은 값이 나왔다. 사진마다 보이는 물체를 모두 적으므로 goal이 없을 때나 Nav2가 운전하는 중에도 기억이 쌓인다.

**기억 저장과 질문**: 2초마다 `~/.ros/color_seeker_memory.json`에 위치와 본 시각을 쓰고, 켤 때 읽는다(지도 기준 좌표라 같은 지도에서 그대로 쓸 수 있다). `/seen_objects`(MarkerArray)로 RViz에 그리고, `where_is` 서비스로 답한다.

**goal 하나의 흐름**
1. 기억이 있으면 → 로봇에서 물체로 향하는 방향 `yaw = atan2(by − ry, bx − rx)`로, 물체에서 로봇 쪽으로 `멈출 거리 + 0.6m` 앞에 Nav2 goal(물체를 바라보는 방향까지)
2. Nav2 도착 후, 또는 기억이 없으면 → 카메라로 찾기·다가가기(위의 판단)
3. 다가가다 앞이 막히면 → 물체의 오른쪽·왼쪽·반대쪽(yaw + 1.57, −1.57, 3.14)으로 Nav2로 돌아가 다시 다가가기. 세 번 다 안 되면 abort
4. 기억한 자리에서 한 바퀴(360도, 한도 30초)를 돌아도 안 보이면 → 기억을 지운다
5. 기억 없이 한 바퀴를 돌아도 못 찾으면 → **탐색**(`frontier`가 켜져 있을 때). 물체가 `seen_pos`에 생기면 탐색을 멈추고 1번처럼 물체 앞으로 Nav2
6. 탐색이 끝났는데 못 찾으면 → 제자리에서 한 바퀴, 그다음 **탐색하며 지나온 자리**(서로 1.5m 이상)를 거꾸로 돌며 자리마다 한 바퀴. 그래도 없으면 abort
7. `frontier`가 꺼져 있으면 → 정해 둔 둘러보기 지점 (4.0, 0.0), (5.0, 0.5), (0.0, 0.0)을 같은 방법으로 돈다

Nav2가 가는 동안에도 0.1초마다 go_to_color의 취소 요청과 새 goal을 확인해서, 있으면 Nav2 goal까지 취소한다. feedback은 0.5초마다 `navigating`과 남은 거리를 보낸다.

**탐색 (frontier)**: 지도(OccupancyGrid)의 칸은 빈 칸 0, 벽 100, 모름 −1이다.
1. **경계 칸** = 빈 칸이면서 위·아래·왼쪽·오른쪽 중 하나가 모름인 칸
2. 붙어 있는 경계 칸(대각선 포함 8방향)을 덩어리로 묶고, 10칸 이상인 덩어리만 남긴다
3. 가장 큰 덩어리부터, 덩어리 평균에 **가장 가까운 경계 칸**을 목표로 Nav2 goal을 보낸다(평균 자리 자체는 벽이나 모름일 수 있다)
4. 포기 규칙: 목표 0.5m 안의 경계가 사라지면 취소(가는 도중 이미 보였음), 90초가 지나면 취소, 시간 초과나 ABORTED된 자리는 0.5m 안을 다시 고르지 않는다
5. 갈 곳이 없으면 `/explore_done`에 True를 한 번 보낸다

**음성 입력**: `명령:`에서 Enter만 치면 `parecord`로 녹음을 시작하고, 다시 Enter를 치면 녹음을 끝내 faster-whisper(`large-v3-turbo`, GPU, `int8_float16`)로 글자로 바꾼다. 그 글자는 키보드로 친 문장과 똑같이 아래 해석으로 간다. 짧은 명령 하나에 약 0.2초.

**명령 해석**: Ollama `/api/generate`에 JSON schema(`format`)로 아래 모양만 답하게 강제하고, `temperature 0`으로 같은 문장엔 같은 답이 나오게 했다.
```
"의자 말고 소화기" → {"intent": "go", "places": [
    {"words": "의자", "target": "office_chair", "visit": false},
    {"words": "소화기", "target": "fire_extinguisher", "visit": true}]}
```
`visit`이 false인 곳은 코드에서 빼고, 남은 것이 없으면 `unknown`. `intent`가 `where`면 goal 대신 `where_is` 서비스를 부른다.

## 설계하면서 정한 것들

**명령과 goal**

- **정지는 LLM보다 먼저**: "잠깐 멈춰봐"를 LLM이 `blue`로 읽은 적이 있다. 멈추라는 말에 다른 곳으로 출발하는 건 위험하므로, 정지 단어가 들어 있으면 LLM 없이 바로 취소한다(0.0004초, Ollama가 꺼져 있어도 동작). 멈추는 쪽으로 틀리는 게 안전하다
- **모르는 말은 무시**: `unknown`이면 goal을 보내지 않는다. 처음엔 새 goal 전에 이전 goal을 취소하는 구조라, 알아듣지 못한 말 한마디에 하던 일이 멈췄다
- **액션 서버와 스레드**: 단일 스레드 `spin`에서는 execute 콜백의 대기 루프가 카메라 콜백을 막아서 로봇이 전혀 움직이지 않았다 → `MultiThreadedExecutor` + 액션 서버만 `ReentrantCallbackGroup`
- **goal이 겹칠 때**: 초록으로 가는 도중 파랑을 시키면, 이전 goal의 마무리 코드가 새 goal의 상태를 덮어쓰는 버그가 서버와 client 양쪽에 있었다
  - 서버: `current_goal is not goal_handle`이면 공유 상태를 건드리지 않고 스스로 abort
  - client: `future is self.result_future`일 때만 goal 핸들을 지움
- **순차 명령**: 첫 색만 보내고 나머지는 대기열에 둔다. 결과가 **성공**일 때만 다음 색을 꺼내므로, 취소·abort되면 이어서 출발하지 않는다. 정지하면 대기열을 비운다
- **commander를 꺼도 로봇이 멈추게**: 처음엔 Ctrl+C로 commander를 끄면 서버의 goal이 살아서 로봇이 계속 갔다. rclpy 기본 Ctrl+C 처리기는 `finally`에 닿기 전에 rclpy를 먼저 꺼 버려서(`context is invalid`) 취소를 보낼 수 없었다 → `SignalHandlerOptions.NO`로 끄는 시점을 직접 정하고, 취소 → 응답 대기(최대 1초) → executor shutdown → 스레드 join → 노드 정리 순서로 종료. 순서가 틀리면(spin 스레드가 도는 중에 노드 정리) 10번 중 8번 `Aborted`
- **같은 색 물체가 둘일 때**: 처음엔 마스크 전체 칸의 평균 `cx`를 썼다. 빨간 상자 둘을 좌우 대칭으로 두면 cx가 159.5(정확히 가운데)가 되어 로봇이 두 상자 사이 빈 곳으로 직진했고, 둘 다 화면 밖으로 놓친 뒤 우연히 하나를 다시 찾았다 → 덩어리로 나눠 가장 큰 것만 따라가게 바꿈. 8950칸과 8958칸 중 큰 쪽으로 돌기 시작하면 그 상자가 계속 커져서 선택이 바뀌지 않는다
- **첫 명령 지연**: Ollama는 5분 동안 안 쓰면 모델을 내린다. 시작할 때 웜업 요청 + `keep_alive 30m` → 첫 명령 5.7초 → 0.47초
- **STT는 로컬로**: 클라우드 스트리밍 STT도 생각했지만, 로봇 명령은 2~3초짜리 짧은 말이라 말이 끝난 뒤 0.2초면 체감 차이가 거의 없다. 로컬로 두면 인터넷·API 키·요금이 필요 없고 음성이 밖으로 나가지 않는다. Whisper도 시작할 때 1초 무음으로 웜업한다(첫 변환 0.52초 → 0.18초). faster-whisper의 결과는 꺼낼 때 계산되므로 웜업도 `list(segments)`로 끝까지 꺼낸다
- **무음 환각**: 아무 말 없이 녹음을 끝내자 Whisper가 `다음 영상에서 만나요.`를 지어냈다(영상 자막으로 학습해서 생기는 현상). `vad_filter=True`로 목소리가 있는 구간만 남기자 빈 글자가 되었고, 빈 글자면 goal을 보내지 않는다
- **키보드도 남겨 둠**: Enter만 치면 음성, 글자를 치면 키보드. 마이크가 없거나 테스트할 때, 급하게 멈출 때 쓴다
- **오래된 방향 기억**: 파랑 → 빨강 → 파랑 순서로 시키면, 세 번째 파랑에서 로봇이 제자리에서 좌우로 떨기만 했다. 기억한 파랑 방향은 파랑 근처에서 본 것이라 빨강 앞에서는 그쪽에 파랑이 없었고, 각도 차가 0 근처에서 +/−를 오가며 왼쪽·오른쪽 명령을 번갈아 보냈다. 안 보이니 기억을 고칠 기회도 없었다 → 기억한 방향에 왔는데 안 보이면 기억을 지운다. 같은 순서에서 약 22초 만에 도착

**처음 보는 곳 탐색**

- **한 번에 한 노드만 Nav2에 goal을**: `frontier`는 켜져 있어도 가만히 있고, `/explore`(`std_srvs/SetBool`)로 시킬 때만 움직인다. 멈춤을 시키면 가던 goal을 취소하고, goal 응답을 기다리는 사이에 멈추라고 하면 받아진 뒤 취소한다. `color_seeker`는 멈춘 뒤 0.5초 기다렸다가 자기 goal을 보낸다(frontier goal이 취소되기 전에 새 goal이 들어가면 frontier의 goal이 ABORTED로 끝나 못 가는 자리로 잘못 기억될 수 있다). 실험에서 취소 결과는 0.006~0.03초 뒤에 왔다
- **옛 "탐색 끝"을 쓰지 않게**: 시작을 시키기 **전에** `explore_done`을 False로 지운다. 나중에 지우면 그 사이에 온 새 True까지 지울 수 있다
- **보고도 저장하지 않았다**: 탐색이 끝날 때까지 빨간 상자를 못 찾아 사진마다 로그를 보니, 0.74~0.80m 앞에서 점수 0.67~0.95로 **6번** 보고도 한 번도 저장하지 않았다. 거리와 비율 조건은 맞아서 남은 조건은 회전 속도 0.7 미만뿐이었다(저장 안 할 때의 회전은 로그에 없어 하나씩 지워서 좁힘). Nav2의 제자리 회전(RotationShim)이 1.0 rad/s였다 → 저장 기준은 그대로 두고 Nav2 회전을 0.6으로 낮췄다. 다음 판에서 회전 −0.60인 순간 저장되어 62초에 도착
- **시간 대신 돈 각도로 한 바퀴**: 처음 둘러보기를 18초로 정했는데, 시뮬레이션이 실제보다 느리면 18초에 한 바퀴를 못 돈다. odometry yaw의 변화를 더해 360도가 되면 끝내고, 시간은 30초 한도로만 쓴다. 더하는 콜백과 읽는 execute가 다른 스레드라 값을 0으로 되돌리지 않고 **시작할 때 값을 빼서** 쓴다
- **라이다 탐색이 끝나도 카메라는 못 봤다**: 라이다는 360도라 방이 다 그려지면 탐색이 끝나지만 카메라는 앞 60도만 본다. 5판 중 2판이 소화기가 있는 방에 들어가고도 못 찾았다. Nav2 로그로 이동한 자리를 비교하니 두 판이 같은 길이었다 → 지나온 자리를 적어 두고 다시 돌며 한 바퀴씩 본다(아래 "탐색해서 찾기 측정")

**검출 모델**

- **검출은 느리고 몸은 빠르게**: OWLv2 한 번이 약 0.35초라서, 처음 구조(사진 콜백이 cx를 보고 바로 회전 명령)에서는 판단 사이에 마지막 명령을 계속 따라 목표를 지나쳤다. 모델 대신 사진 콜백에 `time.sleep(0.35)`를 넣어 재현해 보니, 원점에서 파랑까지 5초 걸리던 것이
  - 사진 구독 큐 깊이 10: 18.5초(쌓인 예전 사진으로 판단해서 cx가 277 → 54로 반대쪽 끝까지 지그재그)
  - 큐 깊이 1: 10초(가장 최근 사진만 봄. 남은 원인은 판단 한 번에 0.35초씩 회전을 계속하는 것)
  - **검출은 world 기준 목표 방향만 저장, 회전은 odometry 콜백(41Hz)이 맡게 분리**: 5초. cx는 277 → 96 → 203처럼 오가도 목표 yaw는 −0.38 근처(−0.33 ~ −0.44)로 유지된다. 상자는 world에 고정이라 "찍었을 때 yaw"를 기준으로 바꾸면 로봇이 돌아도 같은 숫자가 나온다
  - 실제 OWLv2로 잰 판단 간격(0.32~0.38초)이 sleep 값과 같아서 이 결론이 그대로 맞았다
- **콜백 그룹**: 같은 기본 콜백 그룹이면 사진 콜백이 0.35초를 잡고 있는 동안 odometry 콜백이 한 번도 안 불렸다(41Hz인데 0번). 두 구독에 각각 `MutuallyExclusiveCallbackGroup()`을 주자 그 사이 14~15번 불렸다. 사진 구독을 Reentrant로 하면 검출이 동시에 여러 개 돌기 때문에 쓰지 않았다
- **모델은 사진당 한 번**: 처음엔 방향 기억(그때는 세 색)과 목표 찾기(한 색)에 모델을 따로 돌렸다. 글 세 개를 한 번에 넣고 결과를 `found = {이름: (점수, 사각형)}`에 모아 두 곳이 같이 쓰게 했다. 글이 1개에서 3개로 늘어도 시간은 거의 같다(계산 대부분이 사진 쪽)
- **pipeline 대신 직접 호출**: `transformers.pipeline`은 글마다 따로 돌아서 0.52초 → `Owlv2Processor` + `Owlv2ForObjectDetection`으로 글을 한 번에 넣어 0.27초(Gazebo를 켜면 0.35초. CPU에서 사진을 960×960으로 준비하는 데 0.12초, GPU 계산 0.15초)
- **점수는 글마다 크기가 다르다**: 원점에서 같은 사진에 red box 0.325, blue box 0.091(기본 threshold 0.1이면 파랑이 빠짐). 하나의 기준으로 자르지 않고 threshold 0.05로 넓게 받은 다음 글마다 가장 높은 점수 하나만 쓴다. 가운데에 크게 보일수록 점수가 올라간다(파랑 0.09 → 0.80, 빨강 정면 0.94)
- **아주 가까우면 못 찾는다**: 상자가 화면을 거의 채우면 OWLv2가 `found: {}`를 낸다. 처음엔 도착 직후 area 0 → "찾기" 갈래가 회전 명령을 보내서, SUCCEEDED 후에도 제자리에서 계속 돌았다 → 도착하면 사진 콜백이 바로 return하고 정지 명령을 보낸다
- **detector는 읽기 전용 파라미터**: 모델은 `__init__`에서 한 번 불러온다. 실행 중 `ros2 param set detector owlv2`가 성공해도 모델은 안 불려 오는 조용한 실패가 있어서 `read_only=True`로 막았다. launch 인자 `detector`(choices color/owlv2, 기본 color)로 켤 때 고른다. torch와 transformers는 owlv2 갈래 안에서만 import해서 color 모드는 설치하지 않아도 켜진다

**진짜 물체로 바꾸면서**

- **카메라를 덜 숙임 (0.3 → 0.1 rad)**: 높이 1.1m 콘의 위쪽이 화면에서 잘려 점수가 0.199였다. 0.1로 들자 줄무늬까지 보여 0.383. 같은 방식으로 확인한 의자 0.542, 소화기 0.878(서로 오검출 없음). 대신 바로 앞 바닥이 안 보이는데, 이건 라이다가 맡는다
- **라이다 한 칸이 아니라 폭 전체에서 가장 가까운 칸**: 라이다 높이(0.13m)에서 의자는 지름 6cm 기둥과 가는 다리뿐이라, 물체 가운데 각도 한 칸만 보면 빈틈으로 빠져 뒤쪽 벽을 쟀다(기억 위치가 0.69m 뒤)
- **라이다도 찍은 순간 값으로**: 검출이 0.35초 걸리는 동안 최신 scan을 쓰면, 0.5 rad/s로 도는 중에는 방향이 0.18 rad 틀렸다 → 사진 콜백 맨 위에서 scan을 잡아 둔다(yaw, 지도 위치와 같은 방식). 의자 기둥 거리 1.665m(실측 1.67)
- **칸 수 대신 라이다로 정지**: 물체마다 크기가 달라 칸 수 하나로는 멈출 거리를 정할 수 없다. 라이다 0.45m로 바꾸자 파랑 앞 0.23m에서 멈춤(목표 0.25). 의자는 라이다가 못 보는 다리가 0.43m까지 뻗어 있어 물체별로 더한다
- **가까우면 검출이 사라진다**: 콘은 0.62m, 의자는 1.1m에서 화면을 넘쳐 OWLv2가 놓친다. 처음엔 "안 보임 → 찾기"로 넘어가 도착 직전에 끝없이 회전했다 → 조금 전까지 가까이 보고 있었으면 정면 라이다로 마무리(콘 0.56 → 0.44m 정지). 멀리서 사진 한두 장을 놓치는 것(의자 점수 0.54)은 3장까지 방향을 유지해서 넘긴다
- **소화기가 빨간 상자로도 보인다**: 같은 사각형에 `red box`도 0.07~0.19 점수를 낸다(소화기는 0.8대) → 사각형끼리 IoU 0.5 넘게 겹치면 점수 높은 이름만 남긴다
- **한 사진에 소화기가 없으면 겹침 비교도 안 된다**: 데모를 찍을 때 빨간 상자 위치가 소화기 자리(4.72, −1.62)로 덮어써졌다. 맞는 red도 점수가 0.09~0.84라 점수 하나로 자를 수 없고, 맞는 red와 소화기는 늘 0.5m 넘게 떨어져 있었다 → 위치마다 **점수를 같이 기억**해서, 다른 이름의 위치 0.3m 안이고 그쪽 점수가 더 높으면 저장하지 않는다. 소화기 점수가 보는 방향에 따라 0.53~0.87로 달라서 같은 자리에서는 최고 점수를 유지한다. 고친 뒤 red(0.44)가 소화기(0.88) 자리에 저장되려던 것을 막았고, 빨간 상자는 (4.58, −1.02)로 답했다

**틀린 기억 다루기**

- **카메라는 맞는데 라이다가 다른 것을 잰다**: 기억 파일에 벽 근처의 의자·콘이 섞였다. 검출 오류라고 생각했지만 사각형을 로그로 보니 맞게 본 것이었다(문 너머 의자 0.69, 칸막이 너머 콘 0.43이라 점수로 못 거름). 라이다는 0.13m 높이 한 줄이라 그 방향의 칸막이나 다리 사이 벽을 쟀다 → 카메라 바닥 거리와 비교: 정상은 비율 1.02~1.31, 칸막이를 잰 경우 0.40. 검사 후 기억 위치는 모두 실제에서 약 10cm 안(이 실험에서)
- **옮긴 물체**: 의자를 방 B로 옮기고 시키자, 예전 자리에서 문 너머 5.6m의 의자를 보고 카메라로 직진하다 칸막이에 끼었다. 바퀴는 돌고 몸은 막혀 odometry yaw가 틀어지고, 목표 방향까지 0.46 → 3.30 → −2.86으로 계속 돌았다 → 2.5m보다 먼 것은 카메라로 가지 않고, 예전 자리에서 18초 못 보면 기억을 지우고 둘러보기. 65.4초에 새 자리 도착
- **찾을 때 너무 빨리 돌면 놓친다**: 1.0 rad/s에 1초 약 3장이면 사진 사이에 20°씩 돌아 작은 소화기를 놓치는 판이 있었다 → 0.5 rad/s + 18초. 소화기는 76초 → 88.8초로 늘었지만 놓치지 않는 쪽을 골랐다(지금은 0.65 rad/s, 시간 대신 360도)
- **빨리 돌면 저장 위치가 흩어진다**: 원점에서 제자리로 돌며 물체 4개의 저장 위치 197번을 쟀다(중앙값에서의 거리).

  | 회전 (rad/s) | 저장 수 | rms | 최대 |
  |---|---|---|---|
  | 0.3 | 53 | 3.1cm | 8.1cm |
  | 0.5 | 67 | 3.7cm | 9.1cm |
  | 1.0 | 77 | 6.1cm | 13.9cm |

  방향 오차를 `회전 속도 × (사진 시각 − 라이다 시각)`과 비교하니 기울기 0.90~0.96으로, 시각 차이가 주된 원인의 하나다(상관 0.43~0.71, 1.0 rad/s에서 보정해도 오차 0.046 → 0.032 rad). 그래서 0.7 rad/s 이상이면 저장하지 않는다. 찾을 때 도는 속도(0.65)와 Nav2 제자리 회전(0.6)은 그보다 느리게 둔다

**막힘 처리**

- **닿기 전에 멈추기**: 소화기로 다가가다 빨간 상자 모서리에 걸려 바퀴만 돌았다(라이다 0.81 그대로). 마지막 카메라 주행은 지도를 안 보기 때문이다 → 직진 명령을 내기 전에 라이다 점을 로봇 기준 x, y로 바꿔 앞 통로를 검사. 모서리 앞, 몸통 앞면에서 12cm에 멈춘다
- **같은 길로 다시 가지 않기**: 막히면 물체의 다른 쪽에서 Nav2로 다시 접근한다. 소화기: 막힘 → (5.22, −0.68)로 Nav2 → 카메라 → 도착(소화기 가운데까지 0.43m)
- **도착한 물체를 장애물로 봄**: 소화기 앞에서 ABORTED. 도착은 사진마다, 막힘은 41Hz odometry 콜백에서 검사해서, 사진이 0.48m로 본 뒤 다음 판단 전에 막힘 검사(앞 0.32m)가 소화기를 먼저 봤다. odometry 콜백에서 막힘보다 먼저 도착을 검사한다(마지막 거리 < 멈출 거리 + 0.2m 이고 정면 라이다 < 멈출 거리). 앞을 막은 다른 상자를 도착으로 보지 않는지를 포함해 가짜 값 테스트 8개로 확인했고, 로봇에서는 파란 상자 goal에서 이 갈래로 도착했다(소화기에서 이 갈래가 걸린 장면은 아직 못 봄)

**질문과 명령 구별**

- **질문을 명령으로 잘못 읽으면 로봇이 출발한다**(반대는 답만 하고 끝). 그래서 `where`는 위치를 묻는 말(어디, 위치, 봤어)일 때만, "찾아"는 가라는 말로 규칙을 정했다. 처음엔 "찾아"와 날씨 질문까지 `where`로 읽어 82%였다
- **목록 대신 칸을 나눠 답하게**: 물체 이름을 enum에 더하자 8b 모델이 이름 전체를 나열하거나 "빨간 고깔"을 빨강과 콘 둘로 나눴다 → 언급한 곳마다 `words`(문장 속 말)를 먼저 쓰게 하고, 가지 말라는 곳은 `visit: false`로 적게 해서 코드가 뺀다. 평가 22/24 → 35/35(물체 문장 11개 추가), 대신 평균 0.18 → 0.48초

**Nav2 연결**

- **Nav2가 느렸던 원인 (67초 → 7초)**: Nav2 기본 설정으로 0.9m 가는 데 67초가 걸렸다. rosbag으로 controller 출력(`/cmd_vel_nav`), smoother 뒤, 최종 `/cmd_vel`, 실제 속도를 1초 단위로 비교하니 명령은 손실 없이 전달되고 controller(MPPI)가 처음부터 한계의 1/10 속도만 냈다. 계산 부하(batch_size 2000 → 1000: 그대로 67초)와 inflation(0.7 → 0.3: 114초) 가설은 실험으로 배제했다. RotationShim을 넣자 회전 속도가 0.16에 고정됐는데, 이 값이 `max_angular_accel 3.2 × 주기 0.05초`, 즉 "매번 지금 속도 0에서 출발"한 값이었다. controller는 현재 속도를 `/odom`에서 읽는데 Gazebo odometry는 `/model/stt_bot/odometry`에 있었다(`/odom`에는 Subscriber만 있고 에러 없음) → bridge에서 `/odom`으로 remap하자 7.3초. tf(`odom → base_link`)와 속도 토픽(`/odom`)은 따로라서 tf만 맞아서는 안 됐다
- **멀리는 Nav2, 마지막은 카메라**: Nav2 목표를 상자 0.6m 앞으로 줘도 `xy_goal_tolerance 0.25` 때문에 0.85m에서 끝날 수 있다. 어차피 마지막 조준과 정지는 카메라가 하므로 Nav2 허용 오차를 줄이지 않았다
- **본 위치를 지도 기준으로**: 상자 위치 계산에는 tf `map → base_link`를 쓰고, 카메라 주행(목표 yaw와 회전)은 odometry yaw를 그대로 쓴다. 같은 기준끼리 빼야 해서 둘을 섞지 않았다. odometry는 벽에 긁히면 바퀴만 돌아서 크게 틀어지는데(실측: 벽에 걸린 채 2.10 rad로 기록, 실제 −0.01), AMCL의 `map → odom`이 이를 고쳐 준다
- **Nav2 이동 중 취소**: 처음엔 Nav2 결과를 기다리는 동안 go_to_color 취소가 무시되어 최대 20초 동안 안 멈췄다 → 기다리는 루프에서 0.1초마다 `is_cancel_requested`와 `current_goal`을 보고 Nav2 goal도 취소. 취소 직후 남은 코드가 카메라 주행을 0.5초 다시 켜는 버그(로그에 칸 수 `0` 한 줄)는 `continue`로 맨 위 취소 처리로 바로 보내 막았다
- **보이면 카메라로 바꾸기는 느렸다**: 둘러보는 도중 목표가 보이면 Nav2를 끄고 카메라로 다가가게 했더니 오히려 41초 → 45초가 됐다. 문 근처에서 멀리(칸 수 209) 본 상자까지 카메라가 0.2 m/s로 약 20초 직진했고(Nav2는 0.4 m/s), 카메라 주행은 지도·장애물을 안 봐서 칸막이 너머로 비스듬히 보였다면 부딪혔을 것이다 → 보이면 **목적지만 상자 앞으로 바꾸고 운전은 Nav2**에 맡김: 32초, 카메라는 칸 수 17866(가까이)부터 3초
- **취소와 새 goal의 경쟁**: 목적지를 바꾼 직후 새 Nav2 goal이 0.2초 만에 ABORTED(status 6)됐다. Nav2 로그 시각을 맞춰 보니 새 goal(0.697)보다 이전 goal의 취소(0.717)가 늦게 도착해 bt_navigator가 지금 돌고 있는 새 goal을 끊었다(`Aborting handle`). `cancel_goal_async()`는 요청만 보내고 기다리지 않는다 → 이전 goal의 결과가 올 때까지(0.1초) 기다린 뒤 새 goal

## 찾는 시간 줄이기

상자만 있던 때(카메라 pitch 0.3, `search_time` 10초 · 찾기 1.0 rad/s) 잰 값이다. 지금 기본값은 물체를 놓치지 않으려고 0.65 rad/s로 한 바퀴를 돌고 Nav2 제자리 회전도 1.0 → 0.6이라 더 걸린다(이 표는 다시 재지 않았다). 같은 조건(launch 새로 켜고 2D Pose Estimate, 원점에서 빨강, `time ros2 action send_goal ...`)에서 하나씩 바꾸고 재었다. 빨강은 방 B에 있어서 원점에서 안 보인다.

| 바꾼 것 | 원점 → 빨강 | 이어서 초록 (방 B → 방 A) |
|---|---|---|
| 기준: 30초 제자리 찾기 → 둘러보기 Nav2 → 카메라 | 64.6초 | ABORTED (방 B에서 초록이 안 보임) |
| 1. 목표 색뿐 아니라 **보이는 색은 다 위치 기억** (goal 없을 때, Nav2 중에도) | 68.5초 (변화 없음, 예상대로) | 32.2초 (기억으로 바로 Nav2) |
| 2. **찾을 때만 빨리 돌기** (1.0 rad/s, 조준은 0.3 그대로) + 기다림 30 → 10초 | 약 41초 | |
| 3. 둘러보다 보이면 카메라로 바꾸기 | 45.2초 ✗ (위 설명) | |
| 3'. 둘러보다 보이면 **Nav2 목적지를 상자 앞으로** | **32.0초** | **28.8초** |

32초의 내용: 원점 찾기 10초 → 둘러보기 Nav2 10.5초 → 보임 → 이전 goal 취소 0.1초 → 상자 앞 Nav2 6.7초 → 카메라 3초. 찾기와 조준 속도를 나눴기 때문에 1.0 rad/s로 돌다가 목표를 봐도 지나치지 않는다(cx 319 → 175 한 방향).

## 탐색해서 찾기 측정

저장한 지도와 기억 없이 `fire_extinguisher` goal 하나. 판마다 Gazebo부터 새로 켜고, 시간은 시뮬레이션 시간(`/clock`), 성공은 액션 결과 SUCCEEDED **그리고** Gazebo의 실제 거리 1.0m 미만. 시뮬레이션 배속은 0.65~0.78이었다. RViz와 commander 없이 goal을 직접 보냈다.

| | 바꾸기 전 | 지나온 자리 다시 보기 |
|---|---|---|
| 성공 | 3/5 | **5/5** |
| 탐색 중에 봄 | 3판 (43.3, 58.6, 80.7초) | 2판 (56.9, 59.0초) |
| 탐색이 끝날 때까지 못 봄 | 2판, 모두 실패 (83.9, 96.3초에 포기) | 3판, **모두 성공** (124.1, 137.1, 138.3초) |
| 도착했을 때 소화기까지 실제 거리 | 0.46~0.55m | 0.46~0.54m |

다시 보러 간 세 판은 모두 지나온 자리 5곳 중 첫 자리에서 찾았다. 5판씩이라 성공률로 말하기엔 적다. 바꾸기 전이면 실패했을 판을 다시 보기가 살렸다는 데까지가 이 측정이 보여 주는 것이다.

## 두 detector 비교

상자 세 개, 카메라 pitch 0.3, 칸 수로 멈추던(`stop_count` 49000) v2 때 잰 값이다. 같은 world, 원점(yaw 0)에서 출발. 숫자는 이 PC(RTX 5060 Ti)와 이 장면에서 잰 값.

| | color (마스크) | owlv2 (검출 모델) |
|---|---|---|
| 찾을 수 있는 것 | 상자 3개 | 상자 3개 + 소화기, 콘, 의자 |
| 찾는 기준 | 색 범위(조명에서 직접 잰 BGR 값) | 글(`"blue box"`) |
| 판단 간격 | 약 0.04초 (카메라 25Hz에 맞춰짐) | 약 0.35초 (모델이 정함, 약 3Hz) |
| 시작 | 바로 | 모델 불러오기 + 웜업 3~6초 |
| 원점에서 파랑 cx | 277.4 | 275.4 |
| 원점에서 파랑 area | 8958 (칸 수) | 10010 (사각형이라 모서리 밖 바닥까지 담음) |
| 기억한 파랑 방향 | −0.384 rad | −0.378 rad (실제 −0.381) |
| 원점 → 파랑 도착 | 약 5초 | 약 5초 |
| 원점 → 초록 멈춘 거리 (몸통 앞면 ~ 상자 면) | 약 27cm | 약 18cm (3번 18.0~18.8) |
| 아주 가까울 때 | 계속 보임 | 못 찾음 (정면 라이다로 마무리) |

owlv2가 더 가까이 멈추는 건 판단이 늦기 때문으로 보인다: 0.2 m/s로 가면서 판단 간격 0.35초 동안 약 7cm, 사진도 0.35초 전 것이라 합치면 최대 약 14cm를 더 간다. 이 차이와 물체 크기 문제 때문에 지금은 두 방법 모두 라이다 거리로 멈춘다.

## 명령 해석 평가

`tools/eval_commands.py`: Gazebo 없이 로봇이 쓰는 것과 같은 `interpret()` 함수로 40문장을 채점한다. 프롬프트를 고칠 때마다 다시 돌려서 다른 문장이 깨지지 않았는지 본다. 테스트 문장은 프롬프트 예시에 넣지 않는다.

| 분류 | 예 | 결과 |
|---|---|---|
| 색 이름 | 빨간색 상자로 가 → `["red"]` | 3/3 |
| 다른 말로 된 색 | 딸기 색 상자 → `["red"]` | 5/5 |
| 부정 | 초록색으로 가지 말고 빨간색 상자로 가 줘 → `["red"]` | 2/3 |
| 정지 | 일단 기다려 → `["stop"]` | 5/5 |
| 없는 색 / 무관한 말 | 보라색 찾아 → `["unknown"]` | 4/4 |
| 순서 | 빨강, 파랑, 초록 순서로 돌아 → `["red", "blue", "green"]` | 4/4 |
| 물체 | 불 끄는 거 있는 데로 → `["fire_extinguisher"]` | 6/6 |
| 물체 + 부정·순서·색 | 빨간 소화기로 가 → `["fire_extinguisher"]` | 3/3 |
| 없는 물체 | 냉장고로 가 → `["unknown"]` | 2/2 |
| 질문 | 고깔은 어디야 → `["where", "traffic_cone"]` | 5/5 |
| **합계** | | **39/40 (98%)**, 평균 약 0.6초 (RTX 5060 Ti) |

변화: 색 한 단어 80% → 없는 색 규칙 95%(20문장) → 순차 명령 목록 92%(24문장) → 물체 + `places` 모양 100%(35문장) → 질문 추가 직후 82% → 규칙 정리 98%(40문장).

남은 실패 1개는 "빨간 거 말고 파란 거" → `["red", "blue"]`다. 질문 규칙을 더해 프롬프트가 길어지면서 깨졌다. 프롬프트에 이미 거의 같은 예시가 있어서 이 문장에 맞춘 규칙은 더 넣지 않았다.

## 실행

환경: Ubuntu 24.04 (WSL2), ROS 2 Jazzy, Gazebo Harmonic, Ollama

```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-cv-bridge pulseaudio-utils python3-pip
sudo apt install ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox
ollama pull llama3.1:8b

# STT (시스템 파이썬에 설치: ros2 run이 /usr/bin/python3를 쓰기 때문)
#  - numpy<2: cv_bridge가 numpy 1.x 기준으로 빌드되어 있음
#  - av==16.1.0: faster-whisper 1.2.1이 넘기는 metadata_errors 인자가 av 19에서 없어짐
#  - cuBLAS, cuDNN: GPU로 돌릴 때 필요한 CUDA 라이브러리
pip install --user --break-system-packages faster-whisper==1.2.1 "numpy<2" nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
pip install --user --break-system-packages "av==16.1.0" --only-binary=:all:

# ~/.bashrc 맨 아래 (ROS source 줄 아래, 기존 값 뒤에 붙임)
export LD_LIBRARY_PATH=$HOME/.local/lib/python3.12/site-packages/nvidia/cublas/lib:$HOME/.local/lib/python3.12/site-packages/nvidia/cudnn/lib:$LD_LIBRARY_PATH

cd ~/ros2_ws
colcon build --packages-select color_seeker_interfaces color_seeker_cpp color_seeker
source install/setup.bash

# (detector:=owlv2를 쓸 때만) 검출 모델
#  - torch는 cu128 빌드: RTX 50 시리즈(compute capability 12.0)는 이 빌드만 동작
#  - brotli>=1.2: 시스템 brotli 1.1.0이면 모델을 받다가 `process() takes no keyword arguments`
pip install --user --break-system-packages torch --index-url https://download.pytorch.org/whl/cu128
pip install --user --break-system-packages transformers==5.23.0 "brotli>=1.2"

# 터미널 1: 한 번에 켜기 (처음엔 Fuel 물체를 내려받음)
#   Gazebo + 로봇 + 상자·물체 + bridge + color_seeker + front_distance(C++)
#   + Nav2(저장한 지도 + 이 로봇에 맞춘 설정) + RViz(지도 + 기억한 물체 이름표)
ros2 launch color_seeker sim_nav_launch.py                    # 색 마스크 (상자만)
ros2 launch color_seeker sim_nav_launch.py detector:=owlv2    # 검출 모델 (물체까지, 처음엔 모델을 내려받음)

# 터미널 2: 명령 입력 (launch로 켜면 stdin이 연결되지 않아 따로 실행)
ros2 run color_seeker commander
```

저장한 지도 대신 처음 보는 곳을 탐색할 때는 Nav2를 slam_toolbox와 함께 따로 켜야 해서 하나씩 켠다(sim_nav_launch는 켜지 않는다).

```bash
# 터미널 1: Gazebo + 로봇 + bridge + color_seeker + front_distance(C++)
ros2 launch color_seeker color_seeker_launch.py    # detector:=owlv2도 같음

# 터미널 2: slam_toolbox, Nav2, frontier를 각각 다른 터미널에서
ros2 launch slam_toolbox online_async_launch.py \
  slam_params_file:=$(ros2 pkg prefix color_seeker)/share/color_seeker/config/slam_params.yaml \
  use_sim_time:=true
ros2 launch nav2_bringup navigation_launch.py \
  params_file:=$(ros2 pkg prefix color_seeker)/share/color_seeker/config/nav2_params.yaml \
  use_sim_time:=true
ros2 run color_seeker frontier

# 터미널 3: RViz
rviz2 -d $(ros2 pkg prefix color_seeker)/share/color_seeker/config/nav2_view.rviz --ros-args -p use_sim_time:=true

# 터미널 4: 명령 입력
ros2 run color_seeker commander
```

시작 위치는 `nav2_params.yaml`의 `initial_pose`가 원점으로 잡는다. Gazebo를 켜 둔 채 Nav2만 다시 켜면 로봇이 원점이 아닐 수 있으니 RViz의 "2D Pose Estimate"로 지금 있는 곳을 찍는다. Nav2 없이 켜면 지도 위치를 못 구해서 새로 기억하지 않고, 카메라로 `search_time` 동안만 찾는다.

탐색할 때는 **켜기 전에** 기억 파일을 지운다. slam 지도의 원점은 그때 로봇이 출발한 자리라, 예전 지도에서 저장한 좌표와 맞는다는 보장이 없다. `frontier`만 안 켜면 정해 둔 지점을 돈다.

기억을 처음부터 다시 쌓으려면 터미널 1을 끄고 `rm ~/.ros/color_seeker_memory.json`(켜 둔 채 지우면 2초 안에 다시 쓴다).

끌 때: `sim_nav_launch`는 Ctrl+C를 한 번 누르고 기다리면 보통 10초 안에 꺼진다. Nav2 컨테이너가 스스로 비정상 종료하거나 launch가 강제 종료(`escalating to 'SIGKILL'`)하는 로그가 나와도 다음 실행에는 문제없다. 가끔(6번 중 1번) Nav2 컨테이너가 남아 계속 안 꺼지면 다른 터미널에서 `pkill -9 -f nav2_container`로 끈다. 하나씩 켰을 때는 (frontier →) Nav2를 먼저, Gazebo(터미널 1)를 나중에 끈다. Gazebo가 먼저 꺼지면 Nav2가 Ctrl+C에도 잘 안 꺼진다.

`명령 (Enter만 치면 음성):`에서
- Enter → 말하기 → Enter: 음성 명령
- 글자 입력 → Enter: 키보드 명령

마이크 확인 (WSL2는 WSLg를 통해 Windows 마이크가 `RDPSource`로 보임):
```bash
pactl list sources short
parecord --channels=1 --rate=16000 ~/mic_test.wav   # 말하고 Ctrl+C
paplay ~/mic_test.wav
```

명령 없이 액션만 보내기:
```bash
ros2 action send_goal /go_to_color color_seeker_interfaces/action/GoToColor "{color: 'fire_extinguisher'}" -f
ros2 service call /where_is color_seeker_interfaces/srv/WhereIs "{name: 'fire_extinguisher'}"
```

해석 평가만 돌리기 (Ollama만 필요):
```bash
python3 src/color_seeker/tools/eval_commands.py
```

파라미터 (`color_seeker`, 실행 중 `ros2 param set`으로 바로 반영. 값은 launch 기준): `stop_distance`(0.45m, 라이다로 멈출 거리), `stop_count`(70000, 안전장치), `turn_speed`(0.3 rad/s, 조준), `search_turn_speed`(0.65 rad/s, 안 보일 때 찾기), `forward_speed`(0.2 m/s), `search_time`(30초, 한 바퀴를 못 돌아도 이만큼 지나면 다음으로). `detector`(color/owlv2)는 읽기 전용이라 launch 인자로만 고른다

판단 간격은 사진 콜백 맨 위에서 직전 호출과의 차이를 debug 로그로 찍어 잰다(throttle 붙은 로그 간격으로 재면 1초로 보여서 틀린다)

## 한계

- **색 범위는 이 조명에서 잰 값**이다(color). 조명이 바뀌면 다시 재야 한다
- color 모드의 방향 기억은 아직 그 색 칸 전체의 평균으로 잰다. 같은 색 물체가 둘이면 기억한 방향이 둘 사이를 가리킨다(주행은 가장 큰 덩어리를 따라가서 영향은 화면 밖에서 찾을 때만). owlv2는 글마다 점수가 가장 높은 사각형 하나라 이 문제가 없다
- **owlv2는 goal이 없어도 사진마다 모델을 돌린다**(방향 기억 때문). GPU를 계속 쓴다
- **찾을 물체는 정해 둔 여섯 개**: OWLv2는 글만 바꾸면 되지만, LLM 목록(enum)과 멈출 거리(의자 0.43m 같은 추가값)는 손으로 넣는다
- **라이다는 0.13m 높이 한 줄**이라 다리 달린 물체(의자)를 잘 못 보고, 그 높이에 없는 장애물은 막힘 검사도 못 본다. 깊이 카메라가 있으면 나아진다
- **점수 비교는 상대를 이미 알 때만 된다**: 소화기를 한 번도 못 봤으면 소화기 자리에 저장되는 빨간 상자를 막지 못한다(다시 빨간 상자를 보면 고쳐진다)
- **천천히 돌 때도 저장한 위치는 조금 흩어진다**: 사진과 라이다의 시각이 −0.03~0.10초 어긋난다. 0.7 rad/s 이상에서는 저장하지 않지만 0.5 rad/s에서도 최대 9cm 흩어졌다(멈춰 있을 때 0cm). 시각을 맞추는 보정은 하지 않았다
- **틀린 거리 검사도 완전하지 않다**: 소화기가 벽 쪽 위치((5.35, −1.92), 실제 (5.0, −1.5))로 저장된 사진이 있었다. 거리 비율은 통과했고, 다시 보면 고쳐졌다. 빨리 돌 때 라이다가 좁은 소화기를 비껴간 것으로 추정하지만 그때의 회전 속도를 재지 못했다
- **방향 기억은 "그때 그 자리에서 본 방향"**이라 로봇이 많이 움직이면 틀려진다. 지도 위치 기억 덕분에 영향은 줄었지만, Nav2 없이 쓸 때는 틀린 기억을 지우고 항상 왼쪽으로 돈다
- **탐색은 라이다 기준**이다. 카메라로 본 곳과 안 본 곳을 나누지 않아서, 못 찾으면 지나온 자리로 되돌아간다(그만큼 오래 걸림). 카메라가 본 칸을 지도에 표시하면 처음부터 안 본 쪽으로 갈 수 있다
- **경계는 가장 큰 덩어리부터** 고른다. 가까운 순서나 경로 길이는 따지지 않는다. `failed` 목록은 frontier를 끌 때까지 남는다
- **탐색 실험은 방 두 개짜리 시뮬레이션 하나**에서, 소화기 5판씩과 빨간 상자·의자 몇 판이 전부다
- **frontier가 탐색 중에 죽으면** `color_seeker`가 끝을 알 수 없어 취소할 때까지 기다린다
- frontier 없이(저장한 지도) 쓸 때의 둘러보기 지점은 손으로 정한 세 곳이다
- **막힘은 직진할 때만 검사**하고, 돌아가는 방향도 오른쪽·왼쪽·반대쪽 순서로 고정이다
- 기억한 위치로 가는 Nav2 도중에는 목표가 보여도 그대로 간다(이미 물체 앞이 목적지라 바꾸지 않음)
- **음성 "멈춰"는 키보드보다 느리다**: Enter → 말하기 → Enter라서 녹음 시작부터 취소까지 약 2초. 로봇이 이미 도착한 뒤에 취소가 갈 때도 있다. 급하면 키보드로 `멈춰`
- **잘못 들은 말을 LLM이 또 해석한다**: "파란 거로 가"를 Whisper가 `타란 타란 거로가.`로 듣자 LLM이 색이 없는 문장에서 `["red", "blue", "green"]`을 지어냈다. 오류가 STT와 LLM 두 단계에서 쌓인다

## 다음

- 카메라가 본 칸을 지도에 표시해서 안 본 쪽부터 탐색하기
- 서버 하나를 C++(rclcpp)로 옮기기
- 음성: 두 번째 Enter 대신 VAD로 말이 끝나면 자동으로 녹음 끝내기, Whisper에 자주 쓰는 단어 힌트 주기, 잘못 들었을 때 되묻기

## 파일

```
color_seeker/
├── color_seeker/color_seeker.py   # 액션·서비스 서버 + 찾기(color/owlv2) + 위치 기억 + 주행
├── color_seeker/commander.py      # 명령 입력(음성/키보드) + LLM 해석 + 액션·서비스 client
├── color_seeker/frontier.py       # 안 가 본 경계 찾기 + 탐색 goal
├── tools/eval_commands.py         # 명령 해석 평가
├── tools/stt_test.py              # 마이크 녹음 → 글자 (ROS 없이)
├── tools/save_frame.py            # /camera/image 한 장 → /tmp/frame.png
├── tools/detect_test.py           # 사진 한 장에 OWLv2 (pipeline)
├── tools/detect_fast.py           # 사진 한 장에 OWLv2 (직접 호출, 시간 재기)
├── color_seeker/nav_client.py     # navigate_to_pose client 연습 (좌표 하나로 Nav2)
├── launch/color_seeker_launch.py  # Gazebo, 로봇/상자 생성, bridge, robot_state_publisher, 노드
├── launch/sim_nav_launch.py       # 위 launch + Nav2(저장한 지도) + RViz 한 번에
├── config/nav2_params.yaml        # Nav2 설정 (base_link, RotationShim 0.6 rad/s + MPPI)
├── config/nav2_view.rviz          # RViz 화면 (지도 + 기억한 물체)
├── config/slam_params.yaml        # 지도 만들 때와 탐색할 때 slam_toolbox 설정
├── maps/room.pgm, room.yaml       # 방 두 개 지도
├── urdf/robot.urdf                # 카메라 + 라이다
└── worlds/                        # world.sdf (방 두 개, sensors 시스템, Fuel 물체 3개 include), 상자 3개
color_seeker_interfaces/action/GoToColor.action, srv/WhereIs.srv
color_seeker_cpp/src/front_distance.cpp   # /scan → 정면 최소 거리 /front_distance (C++)
```
