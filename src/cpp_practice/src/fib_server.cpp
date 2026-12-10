#include <iostream>
#include <string>
#include "rclcpp/rclcpp.hpp"
#include "rclcpp_action/rclcpp_action.hpp"
#include "example_interfaces/action/fibonacci.hpp"
#include <thread>
#include <chrono>

class FibServer: public rclcpp::Node {
public:
    using Fibonacci = example_interfaces::action::Fibonacci; // using 별명 = 원래 이름;
    using GoalHandle = rclcpp_action::ServerGoalHandle<Fibonacci>; // 클라이언트가 목표를 보내면 서버는 그 목표마다 손잡이를 하나 받음. 이 손잡이로 목표 내용 꺼내기, 피드백 보내기, 결과 보내기, 취소 됐는지 확인
    FibServer(): Node("fib_server") {
        action_server_ = rclcpp_action::create_server<Fibonacci>(
            this,
            "fibonacci",
            [this]
            (const rclcpp_action::GoalUUID & uuid,
            std::shared_ptr<const Fibonacci::Goal> goal)
            { return this->handle_goal(uuid, goal); },
            [this]
            (const std::shared_ptr<GoalHandle> goal_handle)
            { return this->handle_cancel(goal_handle) ;},
            [this]
            (const std::shared_ptr<GoalHandle> goal_handle)
            { this->handle_accepted(goal_handle) ;}
        );
    }

private:
    /**
     * 돌려주는 타입: rclcpp_action::GoalResponse: "받을게/거절할게" 대답
     * uuid: 목표마다 붇는 고유번호
     * goal: 받은 목표. ros2 interface show에서 본 Goal 부분(int32 order)이 들어있음. shared_ptr라서 goal->order로 꺼냄.
     */
    rclcpp_action::GoalResponse handle_goal(
        const rclcpp_action::GoalUUID & uuid,
        std::shared_ptr<const Fibonacci::Goal> goal)
    {
        RCLCPP_INFO_STREAM(this->get_logger(), "목표 받음: order = " << goal->order);
        (void)uuid; // "uuid는 일부러 안 쓴다"고 컴파일러에게 알리는 표시. 없으면 unused parameter 경고가 남.
        return rclcpp_action::GoalResponse::ACCEPT_AND_EXECUTE;
    }
    /**
     * 돌려주는 타입: rclcpp_action::CancelResponse: 취소를 "받아들일게/거절할게"
     * goal_handle: 취소하려는 목표의 손잡이. 아까 using으로 만든 별명 GoalHandle을 여기서 처음 사용
     */
    rclcpp_action::CancelResponse handle_cancel(
        const std::shared_ptr<GoalHandle> goal_handle)
    {
        RCLCPP_INFO_STREAM(this->get_logger(), "취소 요청 받음");
        (void)goal_handle; // 사용 안함
        return rclcpp_action::CancelResponse::ACCEPT;
    }
    /*
    - 피보나치를 1초에 하나씩 만들면 order가 10일 때 10초가 걸림. 이일을 콜백 안에서 그냥 하면, 그 10초 동안 노드가 다른 콜백을 전혀 못부름(spin이 콜백이 끝나기를 기다리니깐) 그러면 취소 요청이 와도 handle_cancel이 불리지 않음.
    - 그래서 오래 걸리는 일은 thread로 따로 돌림. thread = 동시에 따로 돌아가는 실행 흐름
    */
    void handle_accepted(const std::shared_ptr<GoalHandle> goal_handle) {
        std::thread{[this, goal_handle](){ this->execute(goal_handle); } }.detach(); // 람다를 새 스레드에서 실행 -> .detach(): 그 스레드를 "알아서 끝까지 돌아라"하고 놓아주기
    }

    void execute(const std::shared_ptr<GoalHandle> goal_handle)
    {
        const auto goal = goal_handle->get_goal(); // 클라이언트가 보낸 goal을 꺼냄 goal->order
        auto feedback = std::make_shared<Fibonacci::Feedback>(); // 중간에 보낼 feedback과 
        auto result = std::make_shared<Fibonacci::Result>(); //마지막에 보낼 result 상자를 만듬. 둘 다 안에 sequence가 있음.
        feedback->sequence.push_back(0);
        feedback->sequence.push_back(1);
        for (int i = 1; i < goal->order; i++) {
            if (goal_handle->is_canceling()) {
                result->sequence = feedback->sequence;
                goal_handle->canceled(result);
                return;
            }
            feedback->sequence.push_back(feedback->sequence[i] + feedback->sequence[i-1]);
            goal_handle->publish_feedback(feedback); // 지금까지 만든 sequence를 클라이언트에 보냄
            std::this_thread::sleep_for(std::chrono::seconds(1)); // 이 스레드를 1초 멈춤
        }
        
        result->sequence = feedback->sequence;

        goal_handle->succeed(result); // "성공했다"는 result를 보냄
        
    }
    rclcpp_action::Server<Fibonacci>::SharedPtr action_server_;
};

int main(int argc, char**argv) {
    rclcpp::init(argc, argv);
    rclcpp::spin(std::make_shared<FibServer>());
    rclcpp::shutdown();

    return 0;
}