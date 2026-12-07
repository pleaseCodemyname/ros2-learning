#include <iostream>
#include <string>

class Battery {
public:
    Battery(std::string name): name_(name) {
        std::cout << name_ << "이름 받음" << std::endl;
    }

    void use(int amount) {
        battery -=amount;
        if (battery < 0) {
            battery = 0;
            std::cout << "0으로 받음" << std::endl;
        }
    }

    void charge(int amount) {
        battery += amount;
        if (battery > 100) {
            battery = 100;
            std::cout << "100 이상임" << std::endl;
        }
    }

    int get_level() const {
        return battery;
    }

    bool is_low() const {
        if (battery < 20) {
            return true;
        } else {
            return false;
        }
    }

private:
    std::string name_;
    int battery = 100;
};

int main() {
    Battery r1("r1");
    Battery r2("r2");

    r1.use(30);
    r1.use(60);
    r2.use(150);

    std::cout << "r1: " << r1.get_level() << ", " << r1.is_low() << std::endl;
    std::cout << "r2: " << r2.get_level() << ", " << r2.is_low() << std::endl;

    r2.charge(50);
    r1.charge(80);

    std::cout << r1.get_level() << std::endl;
    std::cout << r2.get_level() << std::endl;

    return 0;
}