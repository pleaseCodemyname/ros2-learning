/**
 * 생성자(Constructor)
 * - 객체가 생성될 때 자동으로 호출되는 특별한 함수
 * - 클래스 이름과 동일, 반환형 없음
 * - 멤버 변수 초기화 용도로 주로 사용
 * 
 * 소멸자(Destructor)
 * - 객체가 소멸될 때 자동 호출
 * - 클래스 이름 앞에 ~기호 사용
 * - 메모리 해제, 파일 닫기 등 정리 작업에 활용
 * 
 * 접근 제어자(Access Specifier)
 * - 클래스 멤버의 접근 범위를 지정
 * - public: 어디서나 접근 가능
 * - private: 클래스 내부에서만 접근 가능
 * - protected: 상속받은 클래스에서 접근 가능
 * 
 * [객체 생성] -> [생성자 실행] -> [사용] -> [소멸자 실행]
 */

 #include <iostream>
 using namespace std;

class Person{
public:
    string name;
    int age;

    // 생성자
    Person(string n, int a) {
        name = n; // Minho
        age = a; // 20
        cout << "객체 생성: " << name << endl;
    }

    // 소멸자
    ~Person() {
        cout << "객체 소멸: " << name << endl; // Minho 사라짐
    }

    void printInfo() {
        cout << name << " (" << age << "세)" << endl; //
    }
 };

int main() {
    cout << "main 시작" << endl;
    {
        Person p1("Minho", 20);
        p1.printInfo();
        cout << "블록 끝나기 직전" << endl;
    }   // ← 여기서 p1 소멸
    cout << "블록 밖" << endl;
    return 0;
}

 