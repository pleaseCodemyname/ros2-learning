# 플래너 비교: 같은 costmap, 같은 시작·목표 쌍을 두 플래너에 /compute_path_to_pose로 물어 계획 시간·경로 길이를 잰다(로봇은 안 움직임).
# 준비: nav2_params.yaml planner_server의 planner_plugins에 두 이름(기본 GridBased=NavFn, AStar=grid_planner)을 등록하고 sim_nav_launch.py를 켠 상태.
# 사용: python3 src/grid_planner/tools/plan_compare.py [쌍 수=20] [반복=3]   (먼저 source install/setup.bash)
# 결과: 표 출력 + ~/measure/plan_<시각>.csv
import sys, time, math, random, os, statistics
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from nav_msgs.msg import OccupancyGrid
from geometry_msgs.msg import PoseStamped
from nav2_msgs.action import ComputePathToPose

PAIRS = int(sys.argv[1]) if len(sys.argv) > 1 else 20
REP = int(sys.argv[2]) if len(sys.argv) > 2 else 3
PLANNERS = ['GridBased', 'AStar']
MIN_DIST = 2.0   # 시작·목표 최소 거리(m)

rclpy.init()
n = Node('plan_compare')
box = {}
q = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL, reliability=ReliabilityPolicy.RELIABLE)
n.create_subscription(OccupancyGrid, '/global_costmap/costmap', lambda m: box.__setitem__('m', m), q)
ac = ActionClient(n, ComputePathToPose, 'compute_path_to_pose')
t0 = time.time()
while 'm' not in box and time.time() - t0 < 15:
    rclpy.spin_once(n, timeout_sec=0.5)
if 'm' not in box:
    print('global costmap을 못 받음(Nav2가 켜졌나?)'); sys.exit(1)
if not ac.wait_for_server(timeout_sec=10):
    print('compute_path_to_pose 서버 없음'); sys.exit(1)
m = box['m']; info = m.info; W, H, RES = info.width, info.height, info.resolution
OX, OY = info.origin.position.x, info.origin.position.y

def cell_cost(x, y):
    mx, my = int((x - OX) / RES), int((y - OY) / RES)
    if not (0 <= mx < W and 0 <= my < H): return 100
    v = m.data[my * W + mx]
    return 100 if v < 0 else v   # 0~100 (OccupancyGrid로 줄인 값), 모름은 100으로

# 쌍 고르기: 비용 0인 칸끼리, 시드 고정이라 매번 같은 쌍
free = [(OX + (i % W + 0.5) * RES, OY + (i // W + 0.5) * RES) for i, v in enumerate(m.data) if v == 0]
rng = random.Random(42); pairs = []
while len(pairs) < PAIRS:
    a, b = rng.choice(free), rng.choice(free)
    if math.dist(a, b) >= MIN_DIST: pairs.append((a, b))

def pose(x, y):
    p = PoseStamped(); p.header.frame_id = 'map'
    p.pose.position.x, p.pose.position.y = x, y; p.pose.orientation.w = 1.0
    return p

def ask(planner, a, b):
    g = ComputePathToPose.Goal(); g.goal = pose(*b); g.start = pose(*a); g.use_start = True; g.planner_id = planner
    w0 = time.perf_counter()
    f = ac.send_goal_async(g); rclpy.spin_until_future_complete(n, f, timeout_sec=10)
    h = f.result()
    if h is None or not h.accepted: return None
    r = h.get_result_async(); rclpy.spin_until_future_complete(n, r, timeout_sec=20)
    if r.result() is None: return None
    wall = (time.perf_counter() - w0) * 1e3   # 벽시계 왕복(ms): 액션 왕복이 섞이지만 두 플래너에 같게 붙음
    res = r.result().result; ps = res.path.poses
    if res.error_code != 0 or len(ps) < 2: return None
    pts = [(p.pose.position.x, p.pose.position.y) for p in ps]
    if math.dist(pts[-1], b) > 0.5: return None      # 목표 근처까지 안 간 경로는 실패로
    length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    ms = res.planning_time.sec * 1e3 + res.planning_time.nanosec / 1e6   # 시뮬레이션 시계(1 ms 단위로 끊김)
    return ms, length, len(pts), max(cell_cost(*p) for p in pts), wall

rows = []
print(f'map {W}x{H} res {RES}, 쌍 {PAIRS}개, 반복 {REP}')
print(f"{'#':>2} {'직선m':>5} | " + ' | '.join(f'{p:>9} ms  왕복ms  길이m  점수 최대cost' for p in PLANNERS))
for k, (a, b) in enumerate(pairs):
    line = f'{k:>2} {math.dist(a, b):5.2f} | '; row = [k, a[0], a[1], b[0], b[1]]
    for p in PLANNERS:
        rs = [ask(p, a, b) for _ in range(REP)]
        if any(r is None for r in rs):
            line += f"{'실패':>9}                              | "; row += [p, '', '', '', '', '']; continue
        ms = statistics.median(r[0] for r in rs); wl = statistics.median(r[4] for r in rs); _, L, N, C, _ = rs[0]
        line += f'{ms:9.1f}  {wl:6.1f}  {L:5.2f}  {N:4d} {C:6d}  | '; row += [p, f'{ms:.2f}', f'{L:.3f}', N, C, f'{wl:.2f}']
    print(line); rows.append(row)

out = os.path.expanduser(f"~/measure/plan_{time.strftime('%m%d_%H%M%S')}.csv"); os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w') as fo:
    fo.write('k,sx,sy,gx,gy,' + ','.join(f'{p}_name,{p}_ms,{p}_len,{p}_pts,{p}_maxcost,{p}_wall' for p in PLANNERS) + '\n')
    for r in rows: fo.write(','.join(str(v) for v in r) + '\n')

# 요약: 둘 다 성공한 쌍만
both = [r for r in rows if r[6] != '' and r[12] != '']
print(f'\n둘 다 성공 {len(both)}/{len(rows)}쌍')
for i, p in enumerate(PLANNERS):
    j = 6 + i * 6; fails = sum(1 for r in rows if r[j] == '')
    if both:
        print(f'{p:>9}: 계획 시간 중앙값 {statistics.median(float(r[j]) for r in both):.1f} ms(시뮬 시계), '
              f'왕복 중앙값 {statistics.median(float(r[j + 4]) for r in both):.1f} ms(벽시계), '
              f'경로 길이 평균 {statistics.mean(float(r[j + 1]) for r in both):.2f} m, 실패 {fails}')
print('csv:', out)
rclpy.shutdown()
