#include <iostream>
#include <string>

class Lamp{
public:
    Lamp(std::string name): name_(name) {
        std::cout << name_ << " 만듬, 밝기 = " << brightness_ << std::endl;
    }    

    int set_brightness(int brightness) {
        if (brightness > 100) {
            brightness_ = 100;
        } else {
            brightness_ = brightness;
        }
        std::cout << name_ << " 밝기 = " << brightness_ << std::endl;
        return brightness_;
    }

    int get_brightness() const {
        return brightness_;
    }

private:
    std::string name_; // 클래스 안에서만 사용 가능
    int brightness_ = 0;
};

int main() {
    Lamp l1("L1");
    l1.set_brightness(50);
    l1.set_brightness(150);
    std::cout << "main에서 본 L1" << "밝기 = " << l1.get_brightness() << std::endl;    
    return 0;
}

