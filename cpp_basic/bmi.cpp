#include <iostream>

int main() {
    double height, weight;
    std::cout << "키와 몸무게를 입력해주세요: ";
    std::cin >> height >> weight;

    double bmi;
    bmi = weight / (height * height);
    std::cout << "BMI = " << bmi << std::endl;
    if (bmi < 18.5) {
        std::cout << "저체중" << std::endl;
    } else if (bmi < 25.0) {
        std::cout << "정상" << std::endl;
    } else if (bmi < 30.0) {
        std::cout << "과체중" << std::endl;
    } else {
        std::cout <<"비만" << std::endl;
    }
}