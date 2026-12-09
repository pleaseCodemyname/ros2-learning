#include <iostream>
#include <string>
// 람다 모양: [캡처] (매개 변수) { 본문 }

class Robot2 {
public:
    void run() {
        auto say = [this](){std::cout << name_ << " 출발" << std::endl;}; // this: 지금 이 메서드를 부른 객체의 주소
        std::cout << this << std::endl;
        say();
    }
private:
    std::string name_ = "R1";
};

int main() {
    auto hello = [](){ std::cout << "안녕" << std::endl; };
    hello();
    auto greet = [](std::string name){ std::cout << name << " 안녕" << std::endl; }; // parmeter(std::string::name)
    greet("상현"); // argument = 상현
    auto add = [](int a, int b){ return a + b; };
    int bonus = 10;
    auto add_bonus = [bonus](int x){ return x + bonus; };
    std::cout << add_bonus(5) << std::endl;
    std::cout << add(3, 4) << std::endl;
    Robot2 r;
    r.run(); // run 안에서 this = r의 주소
    std::cout << &r << std::endl;
    return 0;
}