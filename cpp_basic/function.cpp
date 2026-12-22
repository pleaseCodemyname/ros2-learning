/**
 * 함수(Function)
 * - 특정 기능을 수행하는 코드 묶음
 * - 재사용 가능, 코드 가독성 향상
 * 
 * 매개변수 전달 방식
 * - 값에 의한 전달(Call by Value): 인자의 복사본을 전달
 * - 참조에 의한 전달(Call by Reference): 원본 변수 자체를 전달 (&)
 * 
 * 모듈화 (Modularization)
 * - 큰 프로그램을 여러 개의 파일로 나누어 관리
 * - 헤더 파일(.h): 함수/클래스 선언
 * - 소스 파일(.cpp): 함수/클래스 정의
 * 
 * 함수 구조
 * main()
 *   |-> 함수 호출
 *          |-> 함수 정의 실행
 * 
 * 모듈화 예시
 * math_utils.h -> 함수 선언
 * math_utils.cpp -> 함수 정의
 * main.cpp -> 함수 호출
 */

// 함수 정의와 호출
// #include <iostream>
// using namespace std;

// int add(int a, int b) { // 함수 정의
//     return a + b;    
// }

// int main() {
//     int x = 5, y =7;
//     cout << "합: " << add(x, y) << endl; // 함수 호출
//     return 0;
// }

// 참조 전달
#include <iostream>
using namespace std;

void swap(int& a, int & b) { // 참조에 의한 전달
    int temp = a;
    a = b;
    b = temp;
}

int main() {
    int x = 10, y = 20;
    swap(x, y);
    cout << "x= " << x << ", y=" << y << endl;
    return 0;
}