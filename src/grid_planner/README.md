# grid_planner

**Nav2 전역 플래너 플러그인을 C++로 직접 구현** (ROS 2 Jazzy, `nav2_core::GlobalPlanner`)

costmap 위에서 8방향 A*로 경로를 찾는다. color_seeker의 Nav2 설정에 기본 플래너(NavFn)와 함께 `AStar`라는 이름으로 올라가 있어서, 같은 지도·같은 시작·목표로 두 플래너를 비교할 수 있다.

## 무엇을 하나

planner_server가 `createPlan(start, goal)`을 부르면:

1. `costmap_ros_->getCostmap()`으로 지도를 꺼내고, `worldToMap`으로 시작·목표 위치(m)를 칸 번호로 바꾼다
2. 8방향 A*로 칸을 펼친다
   - 칸에 들어가는 비용 = 곧게 10 / 대각선 14 + 그 칸의 costmap 비용(0~252)
   - 비용 253 이상(로봇 몸이 닿는 칸, 벽, 모르는 칸)은 지나가지 않는다
   - h = 14 × min(dx, dy) + 10 × (max(dx, dy) − min(dx, dy)) (장애물이 없을 때 대각선 + 직선으로 가는 비용)
   - 우선순위 큐에 `(f, h, 세로, 가로)`를 넣어 f가 같으면 h가 작은 칸(목표에 가까운 칸)부터 꺼낸다
3. 목표 칸에 닿으면 `parent` 배열을 거꾸로 따라가 칸 목록을 만들고, `mapToWorld`로 m 좌표 경로(`nav_msgs/Path`)를 돌려준다

## 4방향 → 8방향으로 바꾼 이유

처음에는 상하좌우 4방향(칸 비용 1 + cost)으로 만들었다.

| | 원점 → (4.3, 1.0) |
|---|---|
| 4방향 A* | 경로는 벽을 피해 나왔지만(경로 위 최대 cost 50/100, 못 가는 칸 없음) 로봇이 (1.09, 0.62)에서 멈춤. `Failed to make progress` → 제자리 회전 → 대기 반복 |
| NavFn (같은 목표) | 약 15초에 도착 |
| 8방향 A* | **19.1초에 도착** |

멈췄을 때 확인한 것: 컨트롤러(MPPI) 출력이 직진 0.00 m/s · 회전 0.03 rad/s. 경로는 계단 모양으로 올라가다 직각으로 꺾여 물체 윗변에 바짝 붙어 지나갔다. 지도·컨트롤러·목표가 같고 플래너만 바꿨을 때 NavFn은 지나갔으므로, 원인을 **경로 모양(계단 + 직각 꺾임)**으로 보고 대각선 이동을 넣었다.

## NavFn과 비교

같은 global costmap에서 시작·목표 쌍 20개(빈 칸끼리, 2 m 이상, 시드 고정)를 두 플래너에 `/compute_path_to_pose`로 물었다. 로봇은 움직이지 않고, 쌍마다 3번씩 재서 중앙값을 썼다.

| | NavFn | grid_planner (8방향 A*) |
|---|---|---|
| 성공 | 20/20 | 20/20 |
| 경로 길이 평균 | 4.17 m | 4.29 m (+3%) |
| 경로 위 최대 cost (0~100) | 50~58 | 49 (20쌍 모두) |
| 계획 시간 중앙값 | 0 ms | 1 ms |

- **3% 긴 이유**: 0°·45°·90° 방향으로만 움직여서, 비스듬한 직선을 지그재그로 근사한다. NavFn은 칸마다 비용 합을 계산해 둔 뒤 그 값이 줄어드는 방향으로 따라 내려가므로 아무 각도로나 간다.
- **최대 cost가 낮은 이유**: 빈 칸 한 칸을 10으로 쳐서, 같은 costmap 비용을 NavFn보다 무겁게 본다. 조금 돌더라도 물체에서 더 떨어진 길을 고른다.
- **계획 시간**: `planning_time`은 시뮬레이션 시계라 1 ms 단위로 끊긴다(NavFn의 0 ms = 1 ms 미만). 처음에는 8 ms였는데, 빌드 타입이 비어 있어 최적화 없이 컴파일되고 있었다. CMakeLists에서 기본을 Release(`-O3`)로 바꾼 뒤 1 ms. 벽시계로 잰 액션 왕복은 A* 6.4 ms, NavFn 9.4 ms였지만 경로 메시지 크기(NavFn 경로의 점이 약 2배) 같은 것이 섞여 있어 "둘 다 수 ms"까지만 말할 수 있다.

측정 스크립트: [`tools/plan_compare.py`](tools/plan_compare.py)

## 실행

```bash
cd ~/ros2_ws
colcon build --packages-select grid_planner color_seeker   # 빌드 타입을 안 주면 Release
source install/setup.bash

# 터미널 1: Gazebo + Nav2 + RViz (planner_server에 GridBased=NavFn, AStar=grid_planner 둘 다 올라감)
ros2 launch color_seeker sim_nav_launch.py

# 터미널 2: 두 플래너 비교 (로봇은 안 움직임)
python3 src/grid_planner/tools/plan_compare.py 20 3
```

로봇 주행에 직접 쓰려면 `src/color_seeker/config/nav2_params.yaml`의 `GridBased:` 아래 `plugin:`을 `"grid_planner::AstarPlanner"`로 바꾸고 color_seeker를 다시 빌드한다. 켜질 때 로그에 `Created global planner plugin … of type grid_planner::AstarPlanner`가 나오면 올라간 것이다.

## 실패 알리기

처음에는 실패를 알리지 않았다. 지도 밖 목표 (20, 0)을 주면 칸 번호 (440, 42)가 가로 161칸을 넘었는데도 그대로 진행했다. A*는 목표를 만나지 못해 12370칸을 다 펼쳤고, 배열 범위 밖의 `dist`·`parent` 값(에러 없이 읽힌 쓰레기 값)을 따라 77점짜리 엉뚱한 경로를 만든 뒤 `SUCCEEDED`로 끝났다.

지금은 `nav2_core/planner_exceptions.hpp`의 예외를 던져 planner_server가 액션을 실패(ABORTED)로 끝내고 이유를 `error_code`로 알린다.

| 상황 | 검사 | 예외 | error_code |
|---|---|---|---|
| 시작이 지도 밖 | `worldToMap`이 false | `StartOutsideMapBounds` | 203 |
| 목표가 지도 밖 | `worldToMap`이 false | `GoalOutsideMapBounds` | 204 |
| 시작이 벽 | 시작 칸 cost == 254 | `StartOccupied` | 205 |
| 목표가 벽이거나 너무 가까움 | 목표 칸 cost ≥ 253 | `GoalOccupied` | 206 |
| 목표까지 길이 없음 | A* 뒤 목표 칸 `dist`가 처음 값(1e9) 그대로 | `NoValidPathCouldBeFound` | 208 |

시작은 254(벽)일 때만 실패로 본다. 로봇이 벽에 붙어 서 있으면 시작 칸이 253일 수 있고, A*는 시작 칸의 cost를 보지 않고 출발하기 때문이다. 목표는 A*가 들어가지 않는 기준(253 이상)과 같게 맞췄다.

확인: 지도 밖 (20, 0) → ABORTED, 벽 (1.985, −1.465) cost 254 → ABORTED, 정상 (4.3, 1.0) → 고치기 전과 같은 4437 pops, 87칸.

## 한계

- 길이 없는 경우(`NoValidPathCouldBeFound`)는 이 지도에서 시험하지 못했다. 시작과 이어지지 않는 빈칸 78개가 모두 벽 틈이라 inflation 때문에 cost가 253 이상이 되어 `GoalOccupied`에서 먼저 걸린다
- 경로가 45° 단위라 꺾이는 곳이 각지다. 경로를 부드럽게 다듬는 단계(smoother)는 없다
- 계획 중 취소(`cancel_checker`)를 보지 않는다. 지도가 161 × 85칸이라 1 ms 안에 끝나서 지금은 문제가 없다
- 시뮬레이션에서만 확인했다

## 파일

```
include/grid_planner/astar_planner.hpp   # 클래스 선언 (nav2_core::GlobalPlanner 상속)
src/astar_planner.cpp                    # configure/activate/deactivate/cleanup, createPlan(A*), PLUGINLIB_EXPORT_CLASS
planner_plugin.xml                       # pluginlib에 클래스 이름 등록
CMakeLists.txt                           # 공유 라이브러리, 플러그인 xml 내보내기, 기본 Release
tools/plan_compare.py                    # NavFn과 비교 측정
```
