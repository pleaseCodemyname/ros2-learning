#include <iostream>

/*
참조(Reference)
- 변수의 또 다른 이름(별칭)을 부여
- & 기호로 선언 (포인터와 다름)
ex) int& ref = a; -> ref는 a의 별칭
*/

int main() {
    int a = 100;
    int& ref = a; // a의 별칭, 타입 다음 &를 사용하면 reference(참조)

    std::cout<< "a = " << a << std::endl; // a = 100
    std::cout<< "ref = " << ref << std::endl; // ref = 100
    
    ref = 200; // ref를 바꾸면 a도 바뀜
    std::cout << "a = " << a << std::endl; // a = 200

    return 0;
}