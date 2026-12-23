# ROS2 Learning

ROS2 (Jazzy) 학습 및 실습 기록입니다.

## 프로젝트: [color_seeker](src/color_seeker/README.md)

**말로 시키면 물체를 찾아가는 로봇** (ROS 2 Jazzy + Gazebo Harmonic + Nav2 + 검출 모델 + 로컬 STT + 로컬 LLM)

![demo](src/color_seeker/docs/demo_frontier.gif)

"소화기로 가"라고 하면 지도가 없어도 스스로 방을 탐색해 찾아가고, "소화기 어디 있어?"에는 기억한 지도 위치를 답한다. 말(로컬 STT, faster-whisper) 또는 키보드 → 로컬 LLM(Ollama)이 물체와 의도로 해석(평가 40문장 98%) → 액션 goal → 글로 찾는 검출 모델(OWLv2) + 라이다 + tf로 물체의 지도 위치를 기억 → Nav2로 이동. 물체가 옮겨졌으면 기억을 지우고 다시 찾고, 앞이 막히면 다른 쪽으로 돌아간다. 숫자로 확인한 개선: Nav2 0.9m 67초 → 7초(원인 찾기), 방 두 개에서 빨간 상자 찾기 64.6초 → 32.0초(상자만 있던 때), 처음 보는 지도에서 소화기 찾기 5판 중 3판 → 5판(시뮬레이션, 판마다 새로 켬).

→ [자세히 보기](src/color_seeker/README.md)

## 프로젝트: [grid_planner](src/grid_planner/README.md)

**Nav2 전역 플래너 플러그인을 C++로 직접 구현** (`nav2_core::GlobalPlanner`, costmap 위 8방향 A*)

처음 만든 4방향 A*는 계단 모양 경로 때문에 컨트롤러(MPPI)가 물체 옆에서 멈췄고, 같은 목표에서 NavFn은 지나가는 것을 보고 대각선 이동을 넣어 해결했다(원점 → (4.3, 1.0) 19.1초 도착). 같은 지도의 시작·목표 20쌍에서 NavFn과 비교: 둘 다 20/20 성공, 경로는 3% 길지만 장애물에서 더 떨어진 길(경로 위 최대 cost 49 vs 50~58), 계획 시간은 Release 빌드 기준 약 1 ms(최적화 없이 빌드됐을 때 8 ms).

→ [자세히 보기](src/grid_planner/README.md)

## 환경
- Windows + WSL2 (Ubuntu 24.04), RTX 5060 Ti 16GB
- ROS 2 Jazzy, Gazebo Harmonic (gz sim 8)
- Python, C++(rclcpp), OpenCV, Ollama (llama3.1:8b), faster-whisper, OWLv2, Nav2, slam_toolbox

## 학습 과정

빈 파일에서 직접 타이핑하고, 실행 전에 결과를 먼저 예상한 뒤 `ros2 topic info -v`, `tf2_echo`, 로그로 확인하는 방식으로 진행했습니다.

| 단계 | 내용 | 위치 |
|---|---|---|
| 1. 기본 통신 | turtlesim으로 노드·토픽·Publisher/Subscriber, rqt_graph, launch | `src/my_first_launch`, `src/my_turtle_control` |
| 2. 노드 직접 작성 | 원 그리기, pose 구독, 벽 피하기, tf broadcaster/listener로 거북이 따라가기 | `src/my_turtle_control` |
| 3. 기초 문제 | 빈 노드 → talker/listener → 구독+발행 한 노드 → 조건 판단 → 영상 cx로 거북이 조종 | `drills/d01~d10` |
| 4. OpenCV | numpy 배열로서의 사진, BGR, 흑백, `inRange` 마스크, `nonzero`와 cx | `drills/c01~c07`, `src/my_vision` |
| 5. 서비스·액션 | `/spawn` 서비스 client, `rotate_absolute` 액션 client(feedback, 취소) | `drills/s02, s04`, `basics/b06~b08` |
| 6. URDF + RViz | link/joint, origin, fixed/continuous/revolute, `/joint_states`를 직접 발행해 걷기·바퀴 돌리기 | `urdf_practice/u01~u07` |
| 7. 패키지·파라미터·launch | `ros2 pkg create`, setup.py 등록, `declare_parameter`, 노드 여러 개를 launch로 | `src/step_pkg`, `src/step2_pkg` |
| 8. tf | static transform, `tf2_echo`로 좌표 변환 예상 → 확인, RPY, URDF joint = tf | `src/my_turtle_control` (turtle_tf_broadcaster, turtle_follower) |
| 9. Gazebo | inertial/collision, 캐스터, diff-drive 플러그인, ros_gz_bridge, 카메라 센서, 빨간 상자 따라가기(카메라 피드백 고리) | `gazebo_practice/g02~g04` |
| 10. 재현 | 완성한 것을 빈 화면에서 다시 만들기(talker/listener, 패키지+launch, URDF 부품, follow 노드) | `review/`, `src/review_pkg` |
| 11. 프로젝트 | 위 내용을 묶어 자연어 명령 → LLM → 액션 → 카메라 주행 | `src/color_seeker` |
| 12. Nav2 | 라이다 → robot_state_publisher·/clock → slam_toolbox 지도 → Nav2 → navigate_to_pose client → color_seeker에 위치 기억·둘러보기 연결 | `src/color_seeker` |
| 13. 물체와 기억 | Gazebo Fuel 물체, OWLv2 + 라이다 위치 기억, 기억 파일·RViz 마커, where_is 서비스, 틀린 기억과 막힘 처리 | `src/color_seeker` |
| 14. 탐색 | 지도에서 안 가 본 경계 찾기, 포기 규칙, `/explore` 서비스로 color_seeker와 연결, 다섯 판 측정 | `src/color_seeker` |
| 15. C++ | rclcpp talker/listener, QoS(transient_local)로 지도 받기, service·action 서버, 라이다 정면 거리 노드를 C++로 옮겨 color_seeker에 연결 | `src/cpp_practice`, `src/color_seeker_cpp` |
| 16. 경로 계획 | 격자에서 Dijkstra → A*(동점 처리로 꺼내는 칸 10000 → 199) → Nav2 플래너 플러그인, NavFn과 비교 측정 | `src/grid_planner` |
