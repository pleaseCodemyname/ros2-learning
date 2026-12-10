#include <iostream>
#include <string>
#include "rclcpp/rclcpp.hpp"
#include "sensor_msgs/msg/laser_scan.hpp"
#include "std_msgs/msg/float32.hpp"
#include <cmath>
#include <limits>

class FrontDistance: public rclcpp::Node {
public:
    FrontDistance(): Node("front_distance") {
    scan_sub_ = create_subscription<sensor_msgs::msg::LaserScan>(
        "/scan", 10, 
        [this]
        (const sensor_msgs::msg::LaserScan & msg) // scan _callback이 받는 것
        { scan_callback(msg); }
    );
    front_pub_ = create_publisher<std_msgs::msg::Float32>(
        "/front_distance", 10);
    }
    
private:
    rclcpp::Subscription<sensor_msgs::msg::LaserScan>::SharedPtr scan_sub_;
    rclcpp::Publisher<std_msgs::msg::Float32>::SharedPtr front_pub_;
    
    void scan_callback(const sensor_msgs::msg::LaserScan & msg) {
        float distance = std::numeric_limits<float>::infinity(); // 시작값 = 무한대
        int count = 0;
        for (size_t i = 0; i < msg.ranges.size(); i++) {
            float r = msg.ranges[i];
            float angle = msg.angle_min + i * msg.angle_increment;
            if (std::fabs(angle) <= 0.0654) {
                count++;
                if(std::isfinite(r) && r < distance) { // r이 inf/nan이 아니면 true
                    distance = r;
                }
            }
        }
        std_msgs::msg::Float32 msg_out;
        msg_out.data= distance;
        front_pub_->publish(msg_out);
        RCLCPP_INFO_THROTTLE(this->get_logger(),*this->get_clock(), 1000, "count: %d, distance: %f", count, distance);

    }
};

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<FrontDistance>()); // 타입: <FrontDistance> make_shared<FrontDistance>(): FrontDistance 타입의 객체를 만들고 shared_ptr을 돌려줌(주소)
    rclcpp::shutdown();
    return 0;
}

