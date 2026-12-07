#include <iostream>
#include <string>

class Robot {
public: 
    Robot(std::string name) : name_(name) { // 생성자(만들 때 받는 것: 이름) : _name(name) name을 받아서 _name에 넣음
        std::cout << name << " 만듬, x = " << x_ << std::endl;
    }

    void move(int dx) {
        x_ = x_ + dx;
        std::cout << name_ << " 이동, x = " << x_ << std::endl;
    }

    int get_x() const {
        return x_;
    }

private:
    int x_ = 0;
    std::string name_;
};

int main() {
    Robot r("R1"); // Robot 객체 생성("name = R1을 넣고")
    r.move(3);
    r.move(-1);
    std::cout << "main에서 본 x = " << r.get_x() << std::endl;
    return 0;
}