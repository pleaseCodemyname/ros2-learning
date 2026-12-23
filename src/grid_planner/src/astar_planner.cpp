#include "grid_planner/astar_planner.hpp"
#include <vector>
#include <cmath>
#include <functional>
#include <tuple>
#include <queue>
#include <algorithm>
#include "nav2_core/planner_exceptions.hpp"

#include "nav2_util/node_utils.hpp"

using T = std::tuple<int, int, int, int>;

namespace grid_planner
{

  void AstarPlanner::configure(
      const rclcpp_lifecycle::LifecycleNode::WeakPtr &parent,
      std::string name, std::shared_ptr<tf2_ros::Buffer> /*tf*/,
      std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros)
  {
    node_ = parent.lock(); // WeakPtr → SharedPtr (planner_server 노드)
    name_ = name;          // "GridBased"
    costmap_ros_ = costmap_ros;
    global_frame_ = costmap_ros_->getGlobalFrameID(); // "map"

    RCLCPP_INFO(node_->get_logger(), "AstarPlanner configure");
  }

  void AstarPlanner::cleanup()
  {
    RCLCPP_INFO(node_->get_logger(), "AstarPlanner cleanup");
  }

  void AstarPlanner::activate()
  {
    RCLCPP_INFO(node_->get_logger(), "AstarPlanner activate");
  }

  void AstarPlanner::deactivate()
  {
    RCLCPP_INFO(node_->get_logger(), "AstarPlanner deactivate");
  }

  nav_msgs::msg::Path AstarPlanner::createPlan(
      const geometry_msgs::msg::PoseStamped &start,
      const geometry_msgs::msg::PoseStamped &goal,
      std::function<bool()> /*cancel_checker*/)
  {
    nav_msgs::msg::Path path;
    path.header.stamp = node_->now();
    path.header.frame_id = global_frame_;

    // costmap 위 8방향 A*: 시작·목표를 칸 번호로 바꾸고, 칸을 펼쳐 목표까지 가장 싼 길을 찾는다
    nav2_costmap_2d::Costmap2D *costmap = costmap_ros_->getCostmap(); // nav2_costmap_2d::Costmap2D*(포인터)를 돌려줌.
    unsigned int size_x = costmap->getSizeInCellsX();
    unsigned int size_y = costmap->getSizeInCellsY();
    double res = costmap->getResolution();

    double x0 = start.pose.position.x;
    double y0 = start.pose.position.y;
    double x1 = goal.pose.position.x;
    double y1 = goal.pose.position.y;
    unsigned int sx, sy;
    bool start_ok = costmap->worldToMap(x0, y0, sx, sy); // 가로 위치, 세로 위치, 칸 번호를 받을 가로 변수, 칸 번호를 받을 세로 변수
    unsigned int gx, gy;                                 // 칸 번호 변수 이름
    bool goal_ok = costmap->worldToMap(x1, y1, gx, gy);  // 가로 시작 위치, 세로 시작 위치, 칸 번호 가로, 칸 번호 세로
    if (!start_ok) {
      throw nav2_core::StartOutsideMapBounds("시작이 맵 밖입니다.");
    }
    if (!goal_ok) {
      throw nav2_core::GoalOutsideMapBounds("목표가 맵 밖입니다.");
    }
    unsigned char start_cost = costmap->getCost(sx, sy);
    unsigned char goal_cost = costmap->getCost(gx, gy);
    RCLCPP_INFO(node_->get_logger(),
                "map %u x %u, res %.3f | start (%u,%u) ok=%d cost=%d | goal (%u,%u) ok=%d cost=%d",
                size_x, size_y, res, sx, sy, start_ok, (int)start_cost, gx, gy, goal_ok, (int)goal_cost);
    if (start_cost == 254) {
      throw nav2_core::StartOccupied("시작이 벽 안입니다.");
    }
    if (goal_cost >= 253) {
        throw nav2_core::GoalOccupied("목표가 벽 안이거나 벽에 너무 가깝습니다.");
    }
    int dr[8] = {-1, 1, 0, 0, -1, -1, 1, 1};
    int dc[8] = {0, 0, -1, 1, -1, 1, -1, 1};
    std::vector<std::vector<int>> dist(size_y, std::vector<int>(size_x, (int)1e9));
    std::vector<std::vector<std::pair<int, int>>> parent(size_y, std::vector<std::pair<int, int>>(size_x, {-1, -1}));
    std::priority_queue<T, std::vector<T>, std::greater<T>> pq;
    dist[sy][sx] = 0;
    int dx0 = std::abs((int)gx - (int)sx);
    int dy0 = std::abs((int)gy - (int)sy);
    int h0 = 14 * std::min(dx0, dy0) + 10 * (std::max(dx0, dy0) - std::min(dx0, dy0));
    pq.push({h0, h0, (int)sy, (int)sx}); // pq : (4, 0, 0)

    int pops = 0;
    while (!pq.empty()) {
      auto [f, h, r, c] = pq.top(); // f = 4, r = 0, c = 0 > 4,1,0 >
      pq.pop();                     // pq : () > 12,0,1
      pops++;
      if (r == (int)gy and c == (int)gx)
        break;
      for (int d = 0; d < 8; d++)
      {
        int nr = r + dr[d]; // 1) 0 + -1 = -1 > 2) 0 + 1 = 1 > 3) 1-1= 0
        int nc = c + dc[d]; // 1) 0 + 0 = 0 > 2) 0 + 0 = 0 > 3) 0-0=0
        if (nr < 0 or nr > (int)size_y - 1 or nc < 0 or nc > (int)size_x - 1)
        {
          continue;
        }
        unsigned char cost = costmap->getCost(nc, nr);
        if (cost >=253)
        {
          continue;
        }
        int step = (d < 4) ? 10 : 14;
        int nd = dist[r][c]+ step + (int)cost;
        if (nd < dist[nr][nc])
        {
          dist[nr][nc] = nd;
          parent[nr][nc] = {r ,c};
          int dx = std::abs((int)gx - nc);
          int dy = std::abs((int)gy - nr);
          int nh = 14 * std::min(dx, dy) + 10 * (std::max(dx, dy) - std::min(dx, dy));
          pq.push({nd + nh, nh, nr, nc});
        }
      }
    }
    RCLCPP_INFO(node_->get_logger(), "A*: pops %d, goal cost %d", pops, dist[gy][gx]);
    if (dist[gy][gx] == (int)1e9 ) {
      throw nav2_core::NoValidPathCouldBeFound("목표까지 길이 없습니다.");
    }
    std::vector<std::pair<int, int>> cells; // 경로 칸들 (세로, 가로)
    int cy = (int)gy; // 지금 칸: 목표 칸(gx, gy)에서 시작
    int cx = (int)gx; 
    while (cy != -1) {
      cells.push_back({cy, cx}); // 지금 칸을 모으고
      auto [py, px] = parent[cy][cx]; // 이전 칸을 꺼내서
      cy = py;
      cx = px;
    }
    std::reverse(cells.begin(), cells.end()); // 시작 -> 목표 순서로

    for (auto [cy2, cx2] : cells) { // cells의 칸을 하나씩 (세로, 가로)
      double wx, wy;
      costmap->mapToWorld(cx2, cy2, wx, wy); // 칸 번호 -> m 좌표
      geometry_msgs::msg::PoseStamped pose;
      pose.header = path.header;
      pose.pose.position.x = wx;
      pose.pose.position.y = wy;
      pose.pose.orientation.w = 1.0;
      path.poses.push_back(pose);
    }

    path.poses.back().pose.orientation = goal.pose.orientation; // 마지막 점은 목표 방향
    RCLCPP_INFO(node_->get_logger(), "createPlan: %zu cells, %zu points", cells.size(), path.poses.size());
    return path;
  }

} // namespace grid_planner

// 이 클래스를 nav2_core::GlobalPlanner 플러그인으로 등록 (pluginlib가 이름으로 찾아 불러옴)
#include "pluginlib/class_list_macros.hpp"
PLUGINLIB_EXPORT_CLASS(grid_planner::AstarPlanner, nav2_core::GlobalPlanner)
