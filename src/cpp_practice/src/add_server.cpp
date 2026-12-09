#include <iostream>
#include <string>
#include "rclcpp/rclcpp.hpp" // rcl = ROS Client Library++, hpp = header++
#include "example_interfaces/srv/add_two_ints.hpp"

class AddServer: public rclcpp::Node{
public:
    AddServer(): Node("add_server") {
        service_ = this->create_service<example_interfaces::srv::AddTwoInts>(
            "/add_two_ints", 
            [this](const std::shared_ptr<example_interfaces::srv::AddTwoInts::Request> request,
            std::shared_ptr<example_interfaces::srv::AddTwoInts::Response> response)
            { this->add_callback(request, response); });
    }
private:
    void add_callback(
        const std::shared_ptr<example_interfaces::srv::AddTwoInts::Request> request,
        std::shared_ptr<example_interfaces::srv::AddTwoInts::Response> response) {
            response->sum = request->a + request->b;
            RCLCPP_INFO_STREAM(this->get_logger(), "a: " << request->a << ",b: " << request->b << ",sum: "<< response->sum);
        }
    rclcpp::Service<example_interfaces::srv::AddTwoInts>::SharedPtr service_;
};

int main(int argc, char **argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<AddServer>()); // AddServer 객체를 하나 만듬 (이때 생성자 AddServer()가 불려서 Node("add_server")도 같이 실행됨. 그 객체를 가리키는 std::shared_ptr<AddServer>를 돌려줌)
    rclcpp::shutdown();

    return 0;
}