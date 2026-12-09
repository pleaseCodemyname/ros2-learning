#include <iostream>
#include <string>
#include "rclcpp/rclcpp.hpp"
#include "nav_msgs/msg/occupancy_grid.hpp"

class MapCounter : public rclcpp::Node{
public:
    MapCounter(): Node("map_counter"){
    subscription_ = this->create_subscription<nav_msgs::msg::OccupancyGrid>(
        "/map", rclcpp::QoS(10).transient_local(),
        [this](const nav_msgs::msg::OccupancyGrid & msg) { this->map_callback(msg); });
    }    

private:
    void map_callback (const nav_msgs::msg::OccupancyGrid & msg) {
        RCLCPP_INFO(this -> get_logger(), "가로칸 수: %d", msg.info.width);
        RCLCPP_INFO(this -> get_logger(), "세로칸 수: %d", msg.info.height);
        RCLCPP_INFO(this -> get_logger(), "한 칸 크기: %f", msg.info.resolution);
        int free_count = 0;
        int wall_count = 0;
        int unknown_count = 0;
        for (size_t i = 0; i < msg.data.size(); i++) { // size_t = 개수나 크기를 담는 용도로 정해둔 정수 타입 1. 음수가 없음(unsigned). 개수나 크기는 0보다 작을 수 없음 2. 아주 큰 수까지 담을 수 있음. 64비트는 unsigned long과 같아서, 약 1800경까지 담김. int는 약 21억까지.
            if (msg.data[i] == 0) { // vector를 도는 for문에서는 i를 size_로 쓴다
                free_count += 1;
            } else if (msg.data[i] == 100) {
                wall_count += 1;
            } else if (msg.data[i] == -1) {
                unknown_count += 1;
            }
        }
        RCLCPP_INFO(this->get_logger(), "wall_count: %d", wall_count);
        RCLCPP_INFO_STREAM(this->get_logger(), "free_count: " << free_count << ", unknown_count: " << unknown_count);
    }
    rclcpp::Subscription<nav_msgs::msg::OccupancyGrid>::SharedPtr subscription_;
};

int main(int argc, char ** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<MapCounter>());
    rclcpp::shutdown();

    return 0;
}

