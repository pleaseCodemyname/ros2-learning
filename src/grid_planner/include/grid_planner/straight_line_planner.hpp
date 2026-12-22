#ifndef GRID_PLANNER__STRAIGHT_LINE_PLANNER_HPP_
#define GRID_PLANNER__STRAIGHT_LINE_PLANNER_HPP_

#include <memory>
#include <string>

#include "geometry_msgs/msg/pose_stamped.hpp"
#include "nav2_core/global_planner.hpp"
#include "nav2_costmap_2d/costmap_2d_ros.hpp"
#include "nav_msgs/msg/path.hpp"
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_lifecycle/lifecycle_node.hpp"
#include "tf2_ros/buffer.h"

namespace grid_planner
{

  // 시작점에서 목표까지 직선만 그리는 플래너 (플러그인 틀 연습용)
  // 빈칸 ①: 상속받을 부모 클래스 이름 (namespace까지)
  class StraightLinePlanner : public nav2_core::GlobalPlanner
  {
  public:
    StraightLinePlanner() = default;
    ~StraightLinePlanner() = default; // 소멸자

    // 빈칸 ②: 함수 5개 선언
    // /opt/ros/jazzy/include/nav2_core/global_planner.hpp 에서 5개를 그대로 복사한 뒤
    //   - 앞의 virtual 을 지우고
    //   - 끝의 = 0 을 override 로 바꾸세요
    // (부모가 "= 0"으로 비워 둔 함수를 자식이 채우겠다는 표시가 override)
    void configure(
        const rclcpp_lifecycle::LifecycleNode::WeakPtr &parent,
        std::string name, std::shared_ptr<tf2_ros::Buffer> tf,
        std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros) override;

    /**
     * @brief Method to cleanup resources used on shutdown.
     */
    void cleanup() override;

    /**
     * @brief Method to active planner and any threads involved in execution.
     */
    void activate() override;

    /**
     * @brief Method to deactive planner and any threads involved in execution.
     */
    void deactivate() override;

    /**
     * @brief Method create the plan from a starting and ending goal.
     * @param start The starting pose of the robot
     * @param goal  The goal pose of the robot
     * @param cancel_checker Function to check if the action has been canceled
     * @return      The sequence of poses to get from start to goal, if any
     */
    nav_msgs::msg::Path createPlan(
        const geometry_msgs::msg::PoseStamped &start,
        const geometry_msgs::msg::PoseStamped &goal,
        std::function<bool()> cancel_checker) override;

  private:
    rclcpp_lifecycle::LifecycleNode::SharedPtr node_;            // configure에서 받은 노드
    std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros_; // 지도(costmap)
    std::string name_;                                           // 플러그인 이름 (GridBased)
    std::string global_frame_;                                   // 경로의 좌표계 (map)
    double interval_{0.1};                                       // 직선 위 점 간격 (m)
  };

} // namespace grid_planner

#endif // GRID_PLANNER__STRAIGHT_LINE_PLANNER_HPP_
