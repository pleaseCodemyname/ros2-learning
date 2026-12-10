import rclpy
import time
import math
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from rclpy.action import ActionClient
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy
from visualization_msgs.msg import Marker, MarkerArray
from std_srvs.srv import SetBool
from std_msgs.msg import Bool


class Frontier(Node):
    def __init__(self):
        super().__init__('frontier')
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.subscription = self.create_subscription(OccupancyGrid, '/map', self.map_callback, qos)
        self.marker_publisher_ = self.create_publisher(MarkerArray, '/frontiers', 10)
        self.nav_client = ActionClient(self, NavigateToPose, '/navigate_to_pose')
        self.busy = False  # 가는 중이면 True
        self.declare_parameter('goal_timeout', 90.0)
        self.done = False  # "탐색 끝"을 이미 알렸으면 True
        self.failed = []  # 못 간 곳들 [(x, y), ...] 아직 없음. 여러개를 담는 목록이라 빈 목록(리스트)로 시작
        self.goal_handle = None  # 지금 가고 있는 goal (없으면 None)
        self.goal_start = 0.0  # goal을 보낸 시각
        self.goal_pos = None  # 목표 위치
        self.enabled = False  # 탐색하라고 시켰으면 True. 켰을 때는 안 감.
        self.explore_service = self.create_service(SetBool, 'explore', self.explore_callback)
        self.done_publisher_ = self.create_publisher(Bool, '/explore_done', 10)
        self.timer = self.create_timer(1.0, self.timer_callback)

    def map_callback(self, msg):
        width = msg.info.width
        height = msg.info.height
        unknown = msg.data.count(-1)  # 모름
        free = msg.data.count(0)  # 빈 칸
        wall = msg.data.count(100)  # 벽
        self.get_logger().info(
            f'지도 {width} * {height}, 모름: {unknown}, 빈 칸: {free}, 벽: {wall}'
        )
        cells = []
        start = time.perf_counter()
        for row in range(height):
            for col in range(width):
                if self.is_frontier(msg, row, col):
                    cells.append((row, col))
        elapsed = time.perf_counter() - start
        groups = self.make_groups(cells)
        groups.sort(key=len, reverse=True)
        big = [g for g in groups if len(g) >= 10]
        self.get_logger().info(
            f'경계: {len(cells)}칸, 덩어리: {len(groups)}개, 10칸 이상: {len(big)}개, 크기: {[len(g) for g in big]}, 걸린 시간: {elapsed:.3f}초'
        )
        array = MarkerArray()
        clear = Marker()
        clear.action = Marker.DELETEALL  # 전에 그린 공을 모두 지움
        array.markers.append(clear)
        for i, g in enumerate(big):
            x, y = self.to_map(msg, self.pick_cell(g))
            self.get_logger().info(f'{len(g)}칸 -> ({x:.2f}, {y:.2f})')
            sphere = Marker()
            sphere.header.frame_id = 'map'
            sphere.ns = 'frontiers'
            sphere.id = i
            sphere.type = Marker.SPHERE
            sphere.pose.position.x = x
            sphere.pose.position.y = y
            sphere.pose.position.z = 0.1
            sphere.scale.x = 0.15
            sphere.scale.y = 0.15
            sphere.scale.z = 0.15
            sphere.color.r = 1.0
            if i == 0:
                sphere.color.g = 0.0
            else:
                sphere.color.g = 1.0
            sphere.color.b = 0.0
            sphere.color.a = 1.0
            array.markers.append(sphere)
        self.marker_publisher_.publish(array)
        if self.goal_handle is not None and not self.goal_left(
            msg, big
        ):  # 근처 경계가 안 남았으면
            self.get_logger().info('근처 경계가 사라져 취소')
            self.cancel_goal()
        if self.enabled and not self.busy:  # 시켰고 가는 중이 아니면
            for g in big:
                x, y = self.to_map(msg, self.pick_cell(g))
                if self.is_failed(x, y):
                    continue
                self.get_logger().info(f'가는 곳: ({x:.2f}, {y:.2f})')
                self.send_goal(x, y)
                break
            else:
                self.finish(big)

    def make_groups(self, cells):
        left = set(cells)  # 아직 안 묶은 칸
        groups = []
        while left:
            start = left.pop()  # 남은 칸이 있으면
            group = [start]  # 아무 칸이나 하나 꺼냄(left에서 사라짐)
            todo = [start]
            while todo:
                row, col = todo.pop()
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        r = row + dr
                        c = col + dc
                        near = (r, c)  # 이웃 칸 하나 (r, c)
                        if near in left:
                            left.remove(near)
                            group.append(near)  # group: 지금 모으는 덩어리 하나 (칸들의 목록)
                            todo.append(near)  # todo: 아직 이웃을 안 본 칸들
            groups.append(group)  # groups: 다 모은 덩어리들
        return groups

    def is_frontier(self, msg, row, col):
        width = msg.info.width
        height = msg.info.height
        if msg.data[row * width + col] != 0:  # 자신이 빈칸이 아니면]
            return False
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:  # 위, 아래, 오른쪽, 왼쪽
            r = row + dr
            c = col + dc
            if 0 <= r < height and 0 <= c < width and msg.data[r * width + c] == -1:
                return True
        return False

    def pick_cell(self, group):
        mean_row = sum(r for r, c in group) / len(group)
        mean_col = sum(c for r, c in group) / len(group)
        best = None
        best_dist = math.inf
        for cell in group:
            dist = math.dist(cell, (mean_row, mean_col))
            if dist < best_dist:
                best = cell
                best_dist = dist
        return best

    def to_map(self, msg, cell):
        row, col = cell
        origin = msg.info.origin.position
        resolution = msg.info.resolution
        x = origin.x + (col + 0.5) * resolution
        y = origin.y + (row + 0.5) * resolution
        return x, y

    def send_goal(self, x, y):
        if not self.nav_client.server_is_ready():
            self.get_logger().warn('Nav2가 아직 준비 안됨')
            return
        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y
        goal.pose.pose.orientation.w = 1.0
        self.busy = True
        self.set_done(False)  # 다시 가기 시작했으니 끝이 아님
        self.goal_start = time.perf_counter()
        self.goal_pos = (x, y)
        future = self.nav_client.send_goal_async(goal)
        future.add_done_callback(self.response_callback)

    def response_callback(self, future):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().warn('goal 거절됨')
            self.busy = False
            return
        self.goal_handle = goal_handle
        goal_handle.get_result_async().add_done_callback(self.result_callback)
        if not self.enabled:  # 응답을 기다리는 사이에 멈추라고 했으면
            self.cancel_goal()

    def result_callback(self, future):
        self.get_logger().info(f'Nav2 결과: {future.result().status}')
        if future.result().status == 6:  # Nav2가 포기함(ABORTED)
            self.failed.append(self.goal_pos)
        self.busy = False
        self.goal_handle = None

    def timer_callback(self):
        if self.goal_handle is None:
            return
        elapsed = time.perf_counter() - self.goal_start
        if elapsed > self.get_parameter('goal_timeout').value:
            self.get_logger().warn(f'{elapsed:.0f}초가 지나 취소')
            self.cancel_goal()
            self.failed.append(self.goal_pos)

    def cancel_goal(self):
        self.goal_handle.cancel_goal_async()
        self.goal_handle = None

    def goal_left(self, msg, big):
        for g in big:
            for cell in g:
                if math.dist(self.to_map(msg, cell), self.goal_pos) < 0.5:
                    return True
        return False

    def is_failed(self, x, y):
        for pos in self.failed:
            if math.dist((x, y), pos) < 0.5:
                return True
        return False

    def finish(self, big):
        if self.done is True:
            return
        self.set_done(True)
        if big:  # 덩어리가 남았으면
            self.get_logger().warn(f'탐색 끝: {len(big)}개 남았지만 못 감')
        else:
            self.get_logger().info('탐색 끝: 남은 경계 없음')

    def explore_callback(self, request, response):
        self.enabled = request.data
        if self.enabled:
            self.set_done(False)
        elif self.goal_handle is not None:  # 멈추라고 했고, 가고 있는 goal이 있으면
            self.cancel_goal()
        self.get_logger().info(f'탐색 {"시작" if self.enabled else "멈춤"}')
        response.success = True
        return response

    def set_done(self, value):
        self.done = value
        msg = Bool()
        msg.data = value
        self.done_publisher_.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    frontier = Frontier()
    try:
        rclpy.spin(frontier)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        frontier.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
