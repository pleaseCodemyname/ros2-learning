#include <iostream>
#include <string>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/string.hpp"

class Listener : public rclcpp::Node{  // ROS2 Node를 바탕으로 만든 클래스 자식 클래스 : 부모 클래스
public:
    Listener(): Node("listener"){
    subscription_ = this->create_subscription<std_msgs::msg::String>(
        "/chat", 10,
        [this](const std_msgs::msg::String & msg) { this->topic_callback(msg); });
    }

private:
    void topic_callback (const std_msgs::msg::String & msg) { // 복사하지 않고 원래 메시지를 읽기만
        RCLCPP_INFO(this -> get_logger(), "받음: %s", msg.data.c_str());
        RCLCPP_INFO_STREAM(this->get_logger(), "받음: " << msg.data);
    }
    rclcpp::Subscription<std_msgs::msg::String>::SharedPtr subscription_;
};

int main(int argc, char ** argv) { // argc = argument count(단어 개수), argv = argumetn values (단어들), char **: 문자열들의 첫 주소 = 문자열 여러 개
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<Listener>());
    rclcpp::shutdown();
    
    return 0;
}