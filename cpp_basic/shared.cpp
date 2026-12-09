#include <iostream>
#include <memory>
#include <string>

class Box {
public:
    Box(std::string name) : name_(name) { // 클래스 내의 생성자 함수 (메서드: 멤버함수)
        std::cout << name_ << " 만들어짐" << std::endl;
    }
    ~Box() { // 클래스 내의 소멸자 함수 (메서드: 멤버함수), Box 객체가 사라질 때 불림
        std::cout << name_ << " 사라짐" <<std::endl;
    }
private:
    std::string name_;
};

int main() {
    Box b("box_2");
    std::shared_ptr<Box> p = std::make_shared<Box>("box_3"); // ptr = 포인터(객체가 있는 메로리 위치(주소)를 담는 변수)
    std::cout << p.use_count() << std::endl; // p 하나만 box_3 가리킴 = 1
    auto q = p; // q = p 뒤에는 p와 q 2개가 가리킴
    // "box_3 만들어짐"은 한 번만 나옴 -> q = p는 Box를 새로 만든게 아니라 가리키는 화살표만 하나 더 생긴 것
    // "box_3 사라짐"도 한 번만 나옴 -> 가리키던 둘이 모두 }에서 없어져서 0이 됐을 때 한 번 지워짐
    std::cout << p.use_count() << std::endl; // 2
    q.reset(); // q가 놓음 -> 개수 2 -> 1. 아직 p가 가리키고 있어서 박스는 그대로 있음
    std::cout << p.use_count() << std::endl; // 1
    p.reset(); // p도 놓음 -> 개수 1 -> 0 -> 바로 이 순간 Box가 ㅣ워짐 -> 소멸자가 불려서 "box_3 사라짐"이 찍힘
    std::cout << "p도 놓음" << std::endl; 
    // 왼쪽 std::shared_ptr<Box>: "Box를 가리키는 shared_ptr"라는 타입
    // 오른쪽 std::make_shared<Box>: "Box를 만들어라"
    std::cout << "main 끝" << std::endl;
    return 0;
}