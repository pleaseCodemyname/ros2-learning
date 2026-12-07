#include <iostream>

class Car { // car클래스 정의
public:
    std::string brand; // string은 표준 라이브러리 안에 있는 타입이라, std를 붙여야함, 멤버 변수(객체 속성)
    int speed; // 멤버 변수(객체 속성)

    void drive() { // 멤버 함수(객체 동작)
        std::cout << brand << " 자동차가 " << speed << "km/h로 달립니다." << std::endl;
    }
}; // class 마지막이라 ; 필요

int main() {
    Car myCar; // Car 클래스 기반으로 객체 생성
    myCar.brand = "Hyundai"; // 객체 속성의 값 생성
    myCar.speed = 100; // 객체 속성의 값 생성
    myCar.drive(); // 메서드 호출

    return 0;
}