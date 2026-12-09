#include <iostream>
#include <string>
#include "rclcpp/rclcpp.hpp"
#include "nav_msgs/msg/occupancy_grid.hpp"
#include <chrono>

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
        int width = msg.info.width;
        int height = msg.info.height;
        int frontier_count = 0;
        auto start = std::chrono::steady_clock::now(); // auto는 람다 때 본 것처럼 "타입은 컴파일러가 정해라"임. 시각 타입 이름이 너무 길어서 auto로 받음.
        for (int row = 0; row < height; row ++) { // unsigned 의미 부호가 없는(부호 = 숫자 앞의 +, -를 말함)
            for (int col = 0; col < width; col++) { // signed(부호 있는): 음수도 담을 수 있는 정수 -> int
                if (is_frontier(msg, row, col) == true) { // unsigned(부호 없는): 0과 양수만 담는 정수 -> size_t, uint32(지도의 width, height)
                    frontier_count++;
                }
            }
        }
        double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count(); // duration<double> = "초 단위 소수로", count()가 "숫자만 꺼내기"
        RCLCPP_INFO(this->get_logger(), "frontier_count: %d elapsed: %f", frontier_count, elapsed);
    }
    bool is_frontier (const nav_msgs::msg::OccupancyGrid & msg, int row, int col) {
        int width = msg.info.width;
        int height = msg.info.height;
        if (msg.data[row * width + col] != 0)  {
            return false;
        }
        int dr[4] = {1, -1, 0, 0}; // 행 방향 이동 4개
        int dc[4] = {0, 0, 1, -1}; // 열 방향 이동 4개
        for (int k = 0; k <= 3; k++){
            int r = row + dr[k];
            int c = col + dc[k];
            if (0 <= r && r < height && 0 <= c && c < width && msg.data[r * width + c] == -1) {
                return true;
            }
        }
        return false;
    }
    rclcpp::Subscription<nav_msgs::msg::OccupancyGrid>::SharedPtr subscription_;
};

int main(int argc, char ** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<MapCounter>());
    rclcpp::shutdown();

    return 0;
}

