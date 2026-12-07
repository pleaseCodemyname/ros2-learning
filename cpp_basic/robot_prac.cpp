#include <iostream>
#include <string>

class Drone {
public:
    Drone(std::string name): name_(name) { // 1. Drone d("D1") 2. name_ = D1
        std::cout << name_ << " 만듬, 높이 = " << height_ << std::endl;
    }

    int climb(int dh) { // 돌려주는 타입 + 함수명(받는 타입: 매개변수)
        height_ = height_ + dh;
        if (height_ < 0) {
            height_ = 0;
            std::cout << "땅에 닿음" << std::endl;
        }
        std::cout << name_ << " 높이 변경, 높이 = " << height_ << std::endl;
        return height_; // int climb에서 int가 돌려주는 타입이니깐, return 돌려주겠다는 약속을 해야함
    }

    int get_height() const { // 멤버를 바꾸지 않음
        return height_;
    }

private:
    std::string name_; // 멤버 변수
    int height_ = 0; // 멤버 변수
};

int main() {
    Drone d("D1");
    Drone dd("D2");
    d.climb(5);
    d.climb(-2);
    d.climb(5);
    dd.climb(10);
    d.climb(-100);
    std::cout << "main에서 본 높이 = " << d.get_height() << std::endl;
    std::cout << "main에서 본 높이 = " << dd.get_height() << std::endl;
    return 0;
}