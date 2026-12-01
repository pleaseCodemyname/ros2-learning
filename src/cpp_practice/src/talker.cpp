#include <chrono>
#include <string>
#include "rclcpp/rclcpp.hpp"
#include "std_msgs/msg/string.hpp"

class Talker : public rclcpp::Node
{
  public:
  Talker(): Node("talker") // 노드이름: talker
  {
    publisher_ = this->create_publisher<std_msgs::msg::String>("/chat", 10); // 토픽: chat
    timer_ = this->create_wall_timer(
      std::chrono::seconds(1), // 1초마다
      [this]() { this->timer_callback(); }); // 타이머가 부를 함수를 그 자리에서 만든 것(람다). [this]는 안에서 이 노드를 쓰겠다는 의미
  }

  private:
  void timer_callback()
  {
    std_msgs::msg::String msg;
    msg.data = "hello " + std::to_string(count_);
    publisher_->publish(msg);
    RCLCPP_INFO(this->get_logger(), "보냄: %s", msg.data.c_str()); // %s가 C++문자열을 바로 못 받아서 바꿔줌
    count_++;
  }

  rclcpp::Publisher<std_msgs::msg::String>::SharedPtr publisher_;
  rclcpp::TimerBase::SharedPtr timer_;
  int count_ = 0;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  rclcpp::spin(std::make_shared<Talker>()); // 만든 클래스 이름
  rclcpp::shutdown();
  return 0;
}