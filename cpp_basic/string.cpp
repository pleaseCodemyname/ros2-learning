// 문자열 (String)
// C 스타일 문자열: 문자 배열로 표현, '\0'(null문자)로 끄탄ㅁ.
// ex) char str[6] = "Hello";
// string 클래스: C++에서 제공하는 문자열 자료형
// ex) string s = "Hello";
// 문자열
// "C++""
// ['C']['+']['+']['\0']


// 구조체(struct)
// 여러 자료형을 하나로 묶어서 새로운 자료형을 정의
// Student
// |_ name : string
// |_ age: int
// |_ score : double

// 열거형 (enum)
// 관련된 상수 집합을 정의

#include <iostream>
#include <string>
using namespace std;

int main() {
    char cstr[6] = "Hello"; // C 스타일 문자열
    string s = "World"; // string 클래스

    cout << cstr << endl;
    cout << s << endl;

    // 문자열 연결
    string greeting = string(cstr) + " " + s;
    cout << greeting << endl;

    return 0;
}