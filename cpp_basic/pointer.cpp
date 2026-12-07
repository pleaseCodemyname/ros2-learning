/*
포인터(Pointer)
- 메모리 주소를 저장하는 변수
- *: 포인터 선언 및 역참조 연산자
ex) int* p = &a; -> 변수 a의 주소를 p에 저장
*p -> 포인터가 가리키는 값
*/

#include <iostream>

int main() {
    int a = 42;
    int* p = &a; // & = 주소, *을 활용하면 포인터

    std::cout << "a의 값: " << a << std::endl; // a의 값: 42
    std::cout << "a의 주소: " << &a << std::endl; // a의 주소: 0x7ffc9edb4d5c
    std::cout << "포인터 p의 값(=a의 주소): " << p << std::endl; // 포인터 p의 값(=a의 주소): 0x7ffc9edb4d5c
    std::cout << "포인터 p가 가리키는 값: " << *p << std::endl; // 포인터 p가 가리키는 값: 42

    return 0;
}