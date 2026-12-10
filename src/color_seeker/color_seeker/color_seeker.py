# Pub(무엇을 내보내나?): 속도/회전 명령, 인터페이스: geometry_msgs/msg/Twist, 토픽: /cmd_vel
# Sub(무엇을 알아야 하나?): 로봇 카메라 사진, 인터페이스: sensor_msgs/msg/Image, 토픽: /camera/image
# 타이머(받는 것 없이 반복할 일이 있나?): 없음, 사진이 올 때마다(약 29번/초) 콜백에서 판단하면 됨

import rclpy
import numpy as np
import cv2
import time
import math
import os
import json
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException, MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup, MutuallyExclusiveCallbackGroup
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Image, LaserScan
from std_msgs.msg import Float32
from cv_bridge import CvBridge
from rclpy.action import ActionServer, CancelResponse, ActionClient
from color_seeker_interfaces.action import GoToColor
from color_seeker_interfaces.srv import WhereIs
from nav_msgs.msg import Odometry
from rcl_interfaces.msg import ParameterDescriptor
from tf2_ros import Buffer, TransformListener, TransformException
from nav2_msgs.action import NavigateToPose
from visualization_msgs.msg import Marker, MarkerArray
from std_msgs.msg import Bool
from std_srvs.srv import SetBool


def iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    w = max(0, min(ax2, bx2) - max(ax1, bx1))  # 겹친 가로
    h = max(0, min(ay2, by2) - max(ay1, by1))  # 겹친 세로
    inter = w * h  # 겹친 넓이
    area_a = (ax2 - ax1) * (ay2 - ay1)  # a 넓이 | A의 가로 (ax2 - ax1) * A의 세로 (ay2 - ay1)
    area_b = (bx2 - bx1) * (by2 - by1)  # b 넓이 | B의 가로 (bx2 - bx1) * B의 세로 (by2 - by1)
    total = area_a + area_b - inter  # 전체 = a넓이 + b넓이 - 겹친 넓이
    if total == 0:
        return 0.0
    else:
        return inter / total


class ColorSeeker(Node):
    def __init__(self):
        super().__init__('color_seeker')
        self.subscription = self.create_subscription(
            Image,
            '/camera/image',
            self.color_seeker_callback,
            1,
            callback_group=MutuallyExclusiveCallbackGroup(),
        )
        self.odom_subscription = self.create_subscription(
            Odometry,
            '/odom',
            self.odom_callback,
            10,
            callback_group=MutuallyExclusiveCallbackGroup(),
        )
        self.scan_subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10,
            callback_group=MutuallyExclusiveCallbackGroup(),
        )
        self.front_subscription = self.create_subscription(
            Float32,
            '/front_distance',
            self.front_callback,
            10,
            callback_group=MutuallyExclusiveCallbackGroup(),
        )
        self.publisher_ = self.create_publisher(Twist, '/cmd_vel', 10)
        self.marker_publisher_ = self.create_publisher(MarkerArray, '/seen_objects', 10)
        self.marker_timer = self.create_timer(1.0, self.marker_callback)
        self.nav_client = ActionClient(
            self, NavigateToPose, '/navigate_to_pose', callback_group=ReentrantCallbackGroup()
        )
        self.bridge = CvBridge()
        self.action_server = ActionServer(
            self,
            GoToColor,
            'go_to_color',
            self.execute_callback,
            callback_group=ReentrantCallbackGroup(),
            cancel_callback=self.cancel_callback,
        )
        self.where_service = self.create_service(
            WhereIs,
            'where_is',
            self.where_is_callback,
            callback_group=MutuallyExclusiveCallbackGroup(),
        )
        self.explore_done = False  # frontier가 탐색을 끝냈으면 True
        self.spots = []  # 탐색하면서 지나온 자리 (x, y)
        self.explore_client = self.create_client(
            SetBool, 'explore', callback_group=ReentrantCallbackGroup()
        )
        self.explore_subscription = self.create_subscription(
            Bool, '/explore_done', self.explore_done_callback, 10
        )
        self.declare_parameter('stop_count', 70000)
        self.declare_parameter('turn_speed', 0.3)
        self.declare_parameter('forward_speed', 0.2)
        self.declare_parameter(
            'detector', 'color', ParameterDescriptor(read_only=True)
        )  # param set 거절됨
        self.declare_parameter('search_turn_speed', 1.0)
        self.declare_parameter('search_time', 10.0)
        self.declare_parameter('stop_distance', 0.45)  # 기본값(라이다 기준)
        self.stop_offsets = {'office_chair': 0.43}  # 라이다가 못 보는만큼 더
        self.tf_buffer = Buffer()  # Buffer는 들어온 tf를 쌓아두는 곳
        self.tf_listener = TransformListener(
            self.tf_buffer, self
        )  # TransformListener는 /tf를 구독해서 Buffer에 넣어 줌
        self.target_color = None
        self.pixel_count = 0
        self.last_distance = None
        self.arrived = False
        self.blocked = False
        self.current_goal = None
        self.scan = None
        self.front_distance = math.inf  # None이 아니라 inf로 둔 이유: 값이 아직 안 왔을 때 "앞에 아무것도 없음"으로 처리되면, front < stop_at 비교가 에러없이 False가 됨
        self.turn_rate = 0.0  # 지금 도는 속도
        self.capture_turn = 0.0  # 사진을 받은 순간의 도는 속도
        self.capture_time = 0.0  # 사진에 적힌 시간
        self.search_points = [(4.0, 0.0), (5.0, 0.5), (0.0, 0.0)]
        self.yaw = 0.0
        self.turned = 0.0  # 지금까지 돈 각도를 모두 더한 값
        self.x = 0.0
        self.y = 0.0
        self.color_ranges = {
            'blue': (np.array([60, 0, 0]), np.array([255, 50, 50])),
            'green': (np.array([0, 60, 0]), np.array([50, 255, 50])),
            'red': (
                np.array([0, 0, 60]),
                np.array([50, 50, 255]),
            ),
        }
        self.target_texts = {
            'blue': 'blue box',
            'green': 'green box',
            'red': 'red box',
            'fire_extinguisher': 'fire extinguisher',
            'traffic_cone': 'traffic cone',
            'office_chair': 'office chair',
        }
        self.text_to_name = {text: name for name, text in self.target_texts.items()}
        self.get_logger().debug(f'{self.text_to_name}')
        self.last_time = None  # None인 이유: 첫 콜백에는 "직전"이 없어서 빼기를 할 수 없음
        self.seen_time = {}
        self.seen_score = {}
        self.memory_file = os.path.expanduser('~/.ros/color_seeker_memory.json')
        self.save_timer = self.create_timer(2.0, self.save_memory)
        self.seen_pos = {}
        if os.path.exists(self.memory_file):
            with open(self.memory_file) as f:
                memory = json.load(f)
            for name, item in memory.items():
                self.seen_pos[name] = (item['x'], item['y'])
                self.seen_time[name] = item['time']
                self.seen_score[name] = item.get('score', 0.0)
            self.get_logger().info(f'기억 불러옴: {self.seen_pos}')
        self.seen_yaw = {}
        self.target_yaw = None  # 0개 갈래와 멈춤 갈래: 각각 publish 전에 self.target_yaw = None 추가 b/c odometry가 예전 방향으로 계속 조종하지 않게 | cx 갈래: 1단계의 지역 변수 target_yaw를 self.target_yaw에 저장. 그 아래 cx로 왼쪽/오른쪽/직진을 정하고 publish하던 부분은 지움. 이제 그 일은 odometry 콜백이 함
        self.detector = self.get_parameter('detector').value
        self.nav_distance = 0.0
        self.miss_count = 0
        if self.detector == 'owlv2':
            from transformers import Owlv2Processor, Owlv2ForObjectDetection
            import torch

            start = time.perf_counter()
            name = 'google/owlv2-base-patch16-ensemble'
            self.processor = Owlv2Processor.from_pretrained(name)
            self.model = Owlv2ForObjectDetection.from_pretrained(name).to('cuda')
            image = np.zeros((240, 320, 3), np.uint8)  # frame.shape와 같은 순서(세로, 가로, 3)
            inputs = self.processor(text=[['red box']], images=image, return_tensors='pt').to(
                'cuda'
            )  # __init__ 에서만 사용하고 버리는 값이라, self.을 안 붙임
            with torch.no_grad():
                self.model(**inputs)
            self.get_logger().info(f'OWLv2 준비: {time.perf_counter() - start:.2f}초')
            self.targets = self.target_texts
        else:
            self.targets = self.color_ranges

    def color_seeker_callback(self, msg):
        now = time.perf_counter()
        if self.last_time is not None:
            self.get_logger().debug(f'간격: {now - self.last_time:.2f}')
        self.last_time = now
        capture_yaw = self.yaw  # sleep(=검출)동안 로봇이 돌아서 slef.yaw가 바뀌니까, 사진을 받은 순간의 yaw를 지역 변수에 먼저 적어둠. "찍었을 때 yaw"
        capture_scan = self.scan
        self.capture_turn = self.turn_rate
        self.capture_time = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        map_pose = self.get_map_pose()
        frame = self.bridge.imgmsg_to_cv2(
            msg, 'bgr8'
        )  # msg를 -> Opencv로 바꾸는 함수: imgmsg_to_cv2
        if self.detector == 'owlv2':
            texts = list(self.target_texts.values())
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            inputs = self.processor(text=[texts], images=rgb, return_tensors='pt').to('cuda')
            import torch

            with torch.no_grad():
                outputs = self.model(**inputs)
            results = self.processor.post_process_grounded_object_detection(
                outputs, threshold=0.05, target_sizes=[(240, 320)], text_labels=[texts]
            )[0]
            found = {}
            for score, label, box in zip(
                results['scores'], results['text_labels'], results['boxes']
            ):
                name = self.text_to_name[label]
                score = score.item()  # 텐서 -> 숫자
                if name not in found or score > found[name][0]:
                    found[name] = (score, box)
            kept = {}
            for name, (score, box) in found.items():
                duplicate = False
                for other, (other_score, other_box) in found.items():
                    if (
                        other != name
                        and other_score > score
                        and iou(box.tolist(), other_box.tolist()) > 0.5
                    ):
                        duplicate = True
                if duplicate is False:
                    kept[name] = (score, box)
            found = kept
            self.get_logger().debug(f'found: {found}', throttle_duration_sec=1.0)
            for name, (score, box) in found.items():
                xmin, ymin, xmax, ymax = box.tolist()
                cx = (xmin + xmax) / 2
                ground = self.ground_distance(ymax)
                lidar, _ = self.measure(xmin, xmax, capture_scan)
                self.get_logger().debug(
                    f'본 것: {name} {score:.2f} 카메라 {ground:.2f} 라이다 {lidar:.2f} x {xmin:.0f}~{xmax:.0f}'
                )
                if ground <= 2.5:
                    self.seen_yaw[name] = capture_yaw + (160 - cx) / 320 * 1.047
                self.save_pos(name, score, xmin, xmax, ymax, map_pose, capture_scan)
        else:
            for (
                name,
                (lower, upper),
            ) in self.color_ranges.items():  # items()는 딕셔너리의 (키, 값) 쌍을 하나씩 꺼내줌. 값이 튜플이라 (lower, upper)로 바로 나눠받을 수 있음
                m = cv2.inRange(frame, lower, upper)
                m_ys, m_xs = np.nonzero(m)
                if (
                    len(m_xs) > 20
                ):  # 기억 기준을 낮춤: cx 갈래는 1칸만 보여도 동작하는데 기억은 500칸이어야 갱신돼서, 가장자리에서 둘이 반대 방향을 가리켰음
                    m_cx = m_xs.mean()  # 물체가 가로 몇 번째 칸에 있나
                    direction = (
                        capture_yaw + (160 - m_cx) / 320 * 1.047
                    )  # 물체가 얼마나 벗어났는지 계산하는 자리
                    self.seen_yaw[name] = direction
                    self.save_pos(
                        name, 1.0, m_xs.min(), m_xs.max(), m_ys.max(), map_pose, capture_scan
                    )
        self.get_logger().debug(f'seen: {self.seen_yaw}', throttle_duration_sec=1.0)
        if self.target_color is None or self.arrived == True:
            return
        stop_count = self.get_parameter('stop_count').value
        stop_distance = self.get_parameter('stop_distance').value
        turn_speed = self.get_parameter('turn_speed').value
        search_turn_speed = self.get_parameter('search_turn_speed').value
        forward_speed = self.get_parameter('forward_speed').value
        color = self.target_color  # color = self.get_parameter("color").value 이제 색은 goal로 오니까 이 줄을 수첩에서 읽도록 바꾸기
        self.get_logger().debug(f'{frame.shape}', throttle_duration_sec=1.0)
        if color not in self.targets:
            self.get_logger().warn(f'{color} 목록에 없는 이름입니다.', throttle_duration_sec=1.0)
            cmd = Twist()
            self.publisher_.publish(cmd)
            return
        distance = math.inf
        if self.detector == 'owlv2':
            if color not in found:
                area = 0
            else:
                score, box = found[color]
                xmin, ymin, xmax, ymax = box.tolist()
                cx = (xmin + xmax) / 2
                area = int(xmax - xmin) * int(ymax - ymin)
                distance, _ = self.measure(xmin, xmax, capture_scan)
                target_ground = self.ground_distance(ymax)
                self.last_distance = distance
                self.miss_count = 0
                self.target_yaw = capture_yaw + (160 - cx) / 320 * 1.047
                self.get_logger().info(
                    f'cx: {cx:.0f}, target_yaw: {self.target_yaw:.2f}', throttle_duration_sec=1.0
                )  # .0f = 소수점 아래 0자리, .2f: 소수점 아래 2자리까지만 보여주는 형식
        else:
            lower, upper = self.color_ranges[color]
            mask = cv2.inRange(frame, lower, upper)
            num, labels, stats, centroids = cv2.connectedComponentsWithStats(mask)
            self.get_logger().debug(
                f'num: {num}, stats: {stats}, centroids: {centroids}', throttle_duration_sec=1.0
            )
            if num == 1:
                area = 0
            else:
                biggest = np.argmax(stats[1:, cv2.CC_STAT_AREA]) + 1  # 가장 큰 덩어리 번호 찾기
                area = int(stats[biggest, cv2.CC_STAT_AREA])
                cx = centroids[biggest][0]
                left = stats[biggest, cv2.CC_STAT_LEFT]
                width = stats[biggest, cv2.CC_STAT_WIDTH]
                right = left + width - 1
                top = stats[biggest, cv2.CC_STAT_TOP]
                height = stats[biggest, cv2.CC_STAT_HEIGHT]
                distance, _ = self.measure(left, right, capture_scan)  # _ 는 칸 번호는 안쓴다는 뜻
                target_ground = self.ground_distance(top + height - 1)
                self.last_distance = distance
                self.miss_count = 0
                self.save_pos(color, 1.0, left, right, top + height - 1, map_pose, capture_scan)
                self.target_yaw = capture_yaw + (160 - cx) / 320 * 1.047
                self.get_logger().info(
                    f'cx: {cx:.0f}, target_yaw: {self.target_yaw:.2f}', throttle_duration_sec=1.0
                )  # .0f = 소수점 아래 0자리, .2f: 소수점 아래 2자리까지만 보여주는 형식
        if (
            area > 0 and target_ground > 2.5
        ):  # 멀리 본 건 카메라로 안 감(장애물을 안 봄) -> 못본 것으로
            area = 0
            self.target_yaw = None
        self.pixel_count = area  # 사진마다 칸 수를 수첩에 적음(지금까지 계산한 칸 수)
        self.get_logger().info(
            f'{area}, {distance:.2f}', throttle_duration_sec=1.0
        )  # 8950: 로봇 카메라 사진 한 장 안에서 빨간 범위를 통과한 픽셀(칸)수. 가로320칸, 세로 240칸 모두 76800칸(URDF 센서에 적은 <width><height>)
        cmd = Twist()
        stop_at = stop_distance + self.stop_offsets.get(color, 0.0)
        if area == 0:  # 빨간 칸 0개: 제자리에서 왼쪽으로 천천히 회전
            if self.last_distance is not None and self.last_distance < stop_at + 0.5:
                front = self.front_distance
                self.last_distance = front
                self.get_logger().info(f'놓침, 정면 라이다 {front:.2f}', throttle_duration_sec=1.0)
                if front < stop_at:
                    self.target_yaw = None
                    self.arrived = True  # 멈추는 순간 도착을 표시
                    self.publisher_.publish(cmd)  # 정면 라이다가 멈출 거리 안: 멈춤
                    return
                return
            if self.target_yaw is not None and self.miss_count < 3:
                self.miss_count += 1
                return  # target_yaw를 남겨 둠 -> odometry 콜백이 그 방향으로 계속 감
            if color in self.seen_yaw:  # 기억이 있으면
                diff = (
                    self.seen_yaw[color] - self.yaw
                )  # 물체 방향 - 지금 방향 = 얼마나 더 돌아야 하나?
                diff = math.atan2(
                    math.sin(diff), math.cos(diff)
                )  # 빼기 결과는 -6.28 ~ 6.28이 될 수 있음. 이 줄이 그걸 -3.14 ~ 3.14로 바꿔줌. 같은 방향을 가리키는 각도 중 가장 짧은 쪽으로 정리하는 것.
                self.get_logger().info(f'diff: {diff}', throttle_duration_sec=1.0)
                if abs(diff) < 0.1:
                    self.get_logger().warn('기억한 방향에 없음, 다시 찾기')
                    del self.seen_yaw[color]
                if diff > 0:
                    cmd.angular.z = search_turn_speed
                else:
                    cmd.angular.z = -search_turn_speed
            else:
                cmd.angular.z = search_turn_speed  # 반시계방향(왼쪽)으로 회전
            self.target_yaw = None
            self.publisher_.publish(cmd)
            return
        elif distance < stop_at or area > stop_count:
            self.target_yaw = None
            self.arrived = True  # 멈추는 순간 도착을 표시
            self.publisher_.publish(cmd)  # 빨간 칸이 많음 = 아주 가까움: 멈춤
            return

    def execute_callback(self, goal_handle):
        self.miss_count = 0
        if goal_handle.request.color not in self.targets:
            self.get_logger().warn(
                f'{goal_handle.request.color}: {list(self.targets)} 중 하나여야 합니다.'
            )
            goal_handle.abort()
            result = GoToColor.Result()
            result.success = False
            return result
        color = goal_handle.request.color
        self.get_logger().info(f'기억: {self.seen_pos}')
        self.current_goal = goal_handle
        if color in self.seen_pos:
            self.nav_to_box(color, goal_handle)
        self.pixel_count = 0
        self.blocked = False
        self.last_distance = None
        self.target_color = goal_handle.request.color
        self.arrived = False
        search_start = time.perf_counter()
        turn_start = self.turned
        points = list(self.search_points)
        explored = False  # 탐색을 시켜봤으면 True
        turns = [1.57, -1.57, 3.14]  # 오른쪽, 왼쪽, 반대쪽에서
        while not self.arrived:
            if (
                self.current_goal is not goal_handle
            ):  # 다른 goal이 들어와서 이 goal은 더 이상 지금 goal이 아니라는 뜻, 해당 경우 target_color와 Twist를 건드리지 않고 goal_handle.abort() -> result success False -> return만 함. 공유하는 값은 이제 새 goal 것이니깐, 이렇게하면 client가 취소를 안 보내도 이전 goal이 스스로 끝남
                goal_handle.abort()
                result = GoToColor.Result()
                result.success = False
                return result
            if goal_handle.is_cancel_requested:
                cmd = Twist()
                self.publisher_.publish(cmd)
                self.target_color = None
                self.target_yaw = None
                goal_handle.canceled()
                result = GoToColor.Result()
                result.success = False
                return result
            if self.blocked:
                self.get_logger().warn(f'{color}: 앞이 막힘')
                self.target_color = None
                self.target_yaw = None
                cmd = Twist()
                self.publisher_.publish(cmd)
                if turns:
                    turn = turns.pop(0)
                    status = self.nav_to_box(color, goal_handle, turn)
                    if status == 4:
                        self.blocked = False
                        self.last_distance = None
                        self.miss_count = 0
                        self.target_color = color
                        search_start = time.perf_counter()
                        turn_start = self.turned
                    continue
                goal_handle.abort()
                result = GoToColor.Result()
                result.success = False
                return result
            if (
                color in self.seen_pos
                and self.target_yaw is None
                and self.looked_around(search_start, turn_start)
            ):
                self.get_logger().warn(f'{color}: 기억한 자리에 없음, 기억 지우기')
                del self.seen_pos[color]
                del self.seen_time[color]
                self.seen_score.pop(color, None)
            if color not in self.seen_pos and self.looked_around(search_start, turn_start):
                if not explored:
                    explored = True
                    self.target_color = None
                    self.target_yaw = None
                    cmd = Twist()
                    self.publisher_.publish(cmd)
                    self.get_logger().info(f'{color} 못 찾음, 탐색 시작')
                    status = self.explore(color, goal_handle)
                    if status is not None:  # 탐색을 했으면
                        points = []  # 정해둔 점은 안씀 (빈 리스트)
                        if status == 'done':  # 탐색이 끝났으면
                            points = self.spots[
                                ::-1
                            ]  # 지나온 자리를 뒤에서부터 [::-1] 리스트를 거꾸로 한 것
                            self.get_logger().info(f'지나온 자리 {len(points)}곳 다시 보기')
                    if status == 'seen':
                        status = self.nav_to_box(color, goal_handle)
                    if status is None:
                        continue
                    self.target_color = color
                    search_start = time.perf_counter()
                    turn_start = self.turned
                elif points:
                    x, y = points.pop(0)
                    self.target_color = None
                    self.target_yaw = None
                    cmd = Twist()
                    self.publisher_.publish(cmd)
                    self.get_logger().info(f'{color} 못 찾음, ({x}, {y})로 둘러보러 감')
                    status = self.nav_to(x, y, 0.0, goal_handle, color)
                    self.get_logger().info(f'Nav2 결과: {status}')
                    if status == 'seen':
                        status = self.nav_to_box(color, goal_handle)
                    if status is None:
                        continue
                    self.target_color = color
                    search_start = time.perf_counter()
                    turn_start = self.turned
                else:
                    self.get_logger().warn(f'{color}: 둘러보기 지점을 다 돌았는데 없음')
                    cmd = Twist()
                    self.target_color = None
                    self.target_yaw = None
                    self.publisher_.publish(cmd)
                    goal_handle.abort()
                    result = GoToColor.Result()
                    result.success = False
                    return result
            feedback = GoToColor.Feedback()
            feedback.pixel_count = self.pixel_count
            if self.pixel_count == 0:
                feedback.state = 'searching'
            else:
                feedback.state = 'approaching'
            goal_handle.publish_feedback(feedback)
            time.sleep(0.5)

        cmd = Twist()
        self.publisher_.publish(cmd)
        self.target_color = None
        self.target_yaw = None
        goal_handle.succeed()
        result = GoToColor.Result()
        result.success = True
        return result

    def cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT

    def odom_callback(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y
        z = msg.pose.pose.orientation.z
        w = msg.pose.pose.orientation.w
        yaw = math.atan2(2 * w * z, 1 - 2 * (z**2))
        diff = yaw - self.yaw
        diff = math.atan2(math.sin(diff), math.cos(diff))
        self.turned += abs(diff)
        self.yaw = yaw
        self.turn_rate = msg.twist.twist.angular.z
        if self.target_color is None or self.target_yaw is None or self.arrived:
            return
        diff = self.target_yaw - self.yaw
        diff = math.atan2(math.sin(diff), math.cos(diff))
        cmd = Twist()
        if diff > 0.065:
            cmd.angular.z = self.get_parameter('turn_speed').value
        elif diff < -0.065:
            cmd.angular.z = -self.get_parameter('turn_speed').value
        else:
            stop_at = self.get_parameter('stop_distance').value + self.stop_offsets.get(
                self.target_color, 0.0
            )
            front = self.front_distance
            if (
                self.last_distance is not None
                and self.last_distance < stop_at + 0.2
                and front < stop_at
            ):
                self.target_yaw = None
                self.arrived = True
                self.get_logger().info(f'도착(odometry), 정면 라이다: {front:.2f}')
            elif self.path_blocked() is True:
                self.blocked = True
            else:
                cmd.linear.x = self.get_parameter('forward_speed').value
        self.publisher_.publish(cmd)
        self.get_logger().debug(f'yaw: {self.yaw}', throttle_duration_sec=1.0)

    def scan_callback(self, msg):
        self.scan = msg

    def front_callback(self, msg):
        self.front_distance = msg.data

    def path_blocked(self):
        if self.scan is None:
            return False
        for i, r in enumerate(self.scan.ranges):
            if not math.isfinite(r):
                continue
            angle = self.scan.angle_min + i * self.scan.angle_increment
            x = r * math.cos(angle)  # 앞쪽
            y = r * math.sin(angle)  # 왼쪽
            if 0 < x < 0.32 and abs(y) < 0.22:
                return True
        return False

    def save_pos(self, name, score, x_left, x_right, ymax, map_pose, scan):
        distance, space_num = self.measure(x_left, x_right, scan)
        ground = self.ground_distance(ymax)
        if (
            math.isfinite(distance)
            and map_pose is not None
            and math.isfinite(ground)
            and 0.8 < distance / ground < 1.5
            and 0.6 < distance < 3.0
            and abs(self.capture_turn) < 0.7
        ):
            map_x, map_y, map_yaw = map_pose
            angle = scan.angle_min + space_num * scan.angle_increment
            box_x = map_x + distance * math.cos(map_yaw + angle)
            box_y = map_y + distance * math.sin(map_yaw + angle)
            for other, (x, y) in list(self.seen_pos.items()):
                if (
                    other != name
                    and math.dist((box_x, box_y), (x, y)) < 0.3
                    and self.seen_score.get(other, 0.0) > score
                ):
                    self.get_logger().info(
                        f'내 이름: {name}, 내 점수: {score:.2f}, 상대이름: {other}, 상대 점수{self.seen_score.get(other, 0.0):.2f}',
                        throttle_duration_sec=1.0,
                    )
                    return
            old = self.seen_pos.get(name)
            if old is not None and math.dist((box_x, box_y), old) < 0.3:
                score = max(score, self.seen_score.get(name, 0.0))
            self.seen_score[name] = score
            self.seen_time[name] = time.time()
            self.seen_pos[name] = (box_x, box_y)
            scan_time = scan.header.stamp.sec + scan.header.stamp.nanosec * 1e-9
            self.get_logger().debug(
                f'{name} 위치: ({box_x:.2f}, {box_y:.2f}), 점수: {score:.2f}, 거리: {distance:.2f}, 회전: {self.capture_turn:.2f}, 차이: {self.capture_time - scan_time:.2f}',
                throttle_duration_sec=1.0,
            )

    def get_map_pose(self):
        try:
            t = self.tf_buffer.lookup_transform('map', 'base_link', rclpy.time.Time())
        except TransformException:
            return None
        x = t.transform.translation.x
        y = t.transform.translation.y
        z = t.transform.rotation.z
        w = t.transform.rotation.w
        yaw = math.atan2(2 * w * z, 1 - 2 * (z**2))
        return (x, y, yaw)

    def nav_to(self, x, y, yaw, goal_handle, watch_color=None):
        if not self.nav_client.wait_for_server(timeout_sec=1.0):
            self.get_logger().warn('Nav2 서버 없음')
            return None
        self.nav_distance = 0.0
        goal = NavigateToPose.Goal()  # frame_id: "map", position: x, y
        goal.pose.header.frame_id = 'map'
        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y
        goal.pose.pose.orientation.z = math.sin(yaw / 2)
        goal.pose.pose.orientation.w = math.cos(yaw / 2)
        future = self.nav_client.send_goal_async(
            goal, feedback_callback=self.nav_feedback_callback
        )
        while not future.done():
            time.sleep(0.1)
        nav_handle = future.result()
        if not nav_handle.accepted:
            self.get_logger().warn('Nav2가 goal 거절')
            return None
        result_future = nav_handle.get_result_async()
        last_feedback = time.perf_counter()
        while not result_future.done():
            if goal_handle.is_cancel_requested or self.current_goal is not goal_handle:
                self.get_logger().warn('Nav2 이동 중 취소')
                nav_handle.cancel_goal_async()  # Nav2에게 "그만 가"라고 지시
                return None
            if watch_color is not None and watch_color in self.seen_pos:
                self.get_logger().info(f'{watch_color} 보임, 둘러보기 멈추고 상자 앞으로')
                nav_handle.cancel_goal_async()
                while not result_future.done():
                    time.sleep(0.1)
                return 'seen'
            if time.perf_counter() - last_feedback > 0.5:
                feedback = GoToColor.Feedback()
                feedback.pixel_count = self.pixel_count
                feedback.state = 'navigating'
                feedback.distance_remaining = self.nav_distance
                goal_handle.publish_feedback(feedback)
                last_feedback = time.perf_counter()
            time.sleep(0.1)
        return result_future.result().status

    def nav_feedback_callback(self, feedback_msg):
        self.nav_distance = feedback_msg.feedback.distance_remaining

    def nav_to_box(self, color, goal_handle, turn=0.0):
        map_pose = self.get_map_pose()
        if map_pose is None or color not in self.seen_pos:
            return None
        rx, ry, _ = map_pose
        bx, by = self.seen_pos[color]
        yaw = math.atan2(by - ry, bx - rx) + turn
        stop_distance = self.get_parameter('stop_distance').value
        offset = self.stop_offsets.get(color, 0.0)
        approach = stop_distance + offset + 0.6
        gx = bx - approach * math.cos(yaw)
        gy = by - approach * math.sin(yaw)
        self.get_logger().info(
            f'Nav2로 {color} 앞 ({gx:.2f}, {gy:.2f}), yaw {yaw:.2f}, 거리 {approach:.2f}'
        )
        status = self.nav_to(gx, gy, yaw, goal_handle)
        self.get_logger().info(f'Nav2 결과: {status}')
        return status

    def measure(self, x_left, x_right, scan):
        if scan is None:
            return math.inf, None
        angle_left = (160 - x_left) / 320 * 1.047
        angle_right = (160 - x_right) / 320 * 1.047
        num_left = round((angle_left - scan.angle_min) / scan.angle_increment)
        num_right = round((angle_right - scan.angle_min) / scan.angle_increment)
        distance = math.inf
        space_num = None
        for i in range(num_right, num_left + 1):
            r = scan.ranges[i]
            if math.isfinite(r) and r < distance:
                distance = r
                space_num = i
        self.get_logger().debug(
            f'범위: {num_right}~{num_left}, 고른칸: {space_num}, 거리: {distance}',
            throttle_duration_sec=1.0,
        )
        return distance, space_num

    def ground_distance(self, ymax):
        f = 160 / math.tan(1.047 / 2)  # 약 277.1. 초점 거리를 칸 단위로 쓴 값
        angle = 0.1 + math.atan(
            (ymax - 120) / f
        )  # 상자 아랫변으로 가는 선이 수평에서 아래로 몇 rad인가
        if angle <= 0:
            return math.inf
        return (
            0.175 / math.tan(angle) + 0.175
        )  # 바닥에 닿는 거리 + 카메라가 몸통보다 앞에 있는 0.175

    def marker_callback(self):
        array = MarkerArray()
        for i, (name, (x, y)) in enumerate(list(self.seen_pos.items())):
            sphere = Marker()
            sphere.header.frame_id = 'map'
            sphere.ns = 'objects'
            sphere.id = i
            sphere.type = Marker.SPHERE
            sphere.pose.position.x = x
            sphere.pose.position.y = y
            sphere.pose.position.z = 0.1
            sphere.scale.x = 0.15
            sphere.scale.y = 0.15
            sphere.scale.z = 0.15
            sphere.color.r = 1.0
            sphere.color.g = 1.0
            sphere.color.b = 0.0
            sphere.color.a = 1.0
            array.markers.append(sphere)
            label = Marker()
            label.header.frame_id = 'map'
            label.ns = 'labels'
            label.id = i
            label.type = Marker.TEXT_VIEW_FACING
            label.pose.position.x = x
            label.pose.position.y = y
            label.pose.position.z = 0.35
            label.scale.x = 0.15
            label.scale.y = 0.15
            label.scale.z = 0.15
            label.color.r = 1.0
            label.color.g = 1.0
            label.color.b = 1.0
            label.color.a = 1.0
            label.text = name
            array.markers.append(label)
        self.marker_publisher_.publish(array)

    def save_memory(self):
        memory = {}
        for name, (x, y) in list(self.seen_pos.items()):
            memory[name] = {
                'x': x,
                'y': y,
                'time': self.seen_time[name],
                'score': self.seen_score.get(name, 0.0),
            }
        with open(self.memory_file, 'w') as f:  # "w"는 쓰기(덮어쓰기)
            json.dump(memory, f)  # dump(딕셔너리 -> 글자), loads(글자 -> 딕셔너리)

    def where_is_callback(self, request, response):
        if request.name in self.seen_pos:
            x, y = self.seen_pos[request.name]  # 기억에서 꺼내기 (튜플 나눠 받기)
            response.x = x
            response.y = y
            now = time.time()
            response.seconds_ago = now - self.seen_time[request.name]
            response.found = True
        else:
            response.found = False
        self.get_logger().info(f'어디 있어: {request.name} -> {response.found}')
        return response

    def looked_around(self, search_start, turn_start):
        if self.turned - turn_start > 2 * math.pi:
            return True
        search_time = self.get_parameter('search_time').value
        return time.perf_counter() - search_start > search_time

    def is_new_spot(self, x, y):
        for sx, sy in self.spots:
            if math.dist((x, y), (sx, sy)) < 1.5:  # 적어둔 자리와 가까우면
                return False
        return True  # 가까운 자리가 하나도 없음

    def explore(self, color, goal_handle):
        self.explore_done = False
        self.spots = []
        if not self.set_explore(True):
            return None
        while True:
            pose = self.get_map_pose()  # (x, y, yaw) 모르면  None
            if pose is not None and self.is_new_spot(pose[0], pose[1]):
                self.spots.append((pose[0], pose[1]))
            if goal_handle.is_cancel_requested or self.current_goal is not goal_handle:
                status = None
                break
            if color in self.seen_pos:
                status = 'seen'
                break
            if self.explore_done:
                status = 'done'
                break
            feedback = GoToColor.Feedback()
            feedback.state = 'exploring'
            goal_handle.publish_feedback(feedback)
            time.sleep(0.5)
        self.set_explore(False)
        time.sleep(0.5)
        self.get_logger().info(f'탐색 결과: {status}')
        return status

    def explore_done_callback(self, msg):
        self.explore_done = msg.data

    def set_explore(self, value):
        if not self.explore_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn('탐색 서비스 없음')
            return False
        request = SetBool.Request()
        request.data = value
        future = self.explore_client.call_async(request)
        while not future.done():
            time.sleep(0.1)
        return True


def main(args=None):
    rclpy.init(args=args)
    color_seeker = ColorSeeker()
    try:
        executor = MultiThreadedExecutor()
        executor.add_node(color_seeker)
        executor.spin()
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        color_seeker.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
