import rclpy
import time
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException
from nav_msgs.msg import OccupancyGrid
from rclpy.qos import QoSProfile, DurabilityPolicy

class Frontier(Node):
    def __init__(self):
        super().__init__('frontier')
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.subscription = self.create_subscription(OccupancyGrid, "/map", self.map_callback, qos)

    def map_callback(self, msg):
        width = msg.info.width
        height = msg.info.height
        resolution = msg.info.resolution
        origin = msg.info.origin.position
        unknown = msg.data.count(-1) # 모름
        free = msg.data.count(0) # 빈 칸
        wall = msg.data.count(100) # 벽
        col = int((0.0 - origin.x) / resolution) # origin의 x
        row = int((0.0 - origin.y) / resolution) # orogin의 y
        index = row * width + col
        value = msg.data[index]
        self.get_logger().info(f"지도 {width} * {height}, 모름: {unknown}, 빈 칸: {free}, 벽: {wall}")
        self.get_logger().info(f"col: {col}, row: {row}, 번호: {index}, 값: {value}")
        cells = []
        start = time.perf_counter()
        for row in range(height):
            for col in range(width):
                if self.is_frontier(msg, row, col):
                    x = origin.x + (col + 0.5) * resolution
                    y = origin.y + (row + 0.5) * resolution
                    cells.append((x, y))
        elapsed = time.perf_counter() - start
        self.get_logger().info(f"경계 칸: {len(cells)}, 처음 5개: {cells[:5]}, {elapsed:.3f}초")

    def is_frontier(self, msg, row, col):
        width = msg.info.width
        height = msg.info.height
        if msg.data[row * width + col] != 0: # 자신이 빈칸이 아니면]
            return False
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]: # 위, 아래, 오른쪽, 왼쪽
            r = row + dr
            c = col + dc
            if 0 <= r < height and 0 <= c < width and msg.data[r * width + c] == -1:
                return True
        return False
        

def main(args=None):
    rclpy.init(args=args)
    frontier = Frontier()
    try:
        rclpy.spin(frontier)
    except(KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        frontier.destroy_node()
        rclpy.try_shutdown()

if __name__ == "__main__":
    main()
        
