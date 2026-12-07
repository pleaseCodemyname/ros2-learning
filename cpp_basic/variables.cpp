#include <iostream>

int main() {
    int a = 10; // 정수형 변수 -> 메모리에 정수 10 저장
    double pi = 3.14; // 실수형 변수 -> 메모리에 실수 3.14 저장
    char ch = 'A'; // 문자형 변수 (대문자는 안됨) -> 메모리에 'A' 저장
    bool flag = true; // 논리형 변수 -> 메모리에 fllag 저장 -> true = 1로 출력

    std::cout << "정수:" << a << std::endl; // 10
    std::cout << "실수:" << pi << std::endl; // 3.14
    std::cout << "문자:" << ch << std::endl; // A
    std::cout << "논리:" << flag << std::endl; // 1

    // 산술 연산
    int x = 7, y = 3;
    std::cout << "x + y = " << x + y << std::endl; // 10
    std::cout << "x % y = " << x % y << std::endl; // 1

    return 0;
}