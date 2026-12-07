#include <iostream>

class Student {
public:
    std::string name;
    int score;

    void printInfo() {
        std::cout << name << "의 점수: " << score << std::endl;
    }
};

int main() {
    Student s1;
    s1.name = "min";
    s1.score = 90;
    s1.printInfo();

    return 0;
}