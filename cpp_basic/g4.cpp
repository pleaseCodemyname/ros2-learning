#include <iostream>
#include <string>

class Counter
{
public:
    Counter(std::string name) : name_(name) // 받은 name을 name_에 넣음
    {
        std::cout << name_ << " 만듬" << std::endl;
    }

    void add(int value) // 벽이면 1 늘림
    {
        if (value >= 50) {
            wall_count_++;
        }
    }
    int get_count() const // int = 반환 타입, get_count() 괄호가 비어있음 = 들어오는 값 없음, const = 이 객체의 변수를 바꾸지 않음
    {
        // wall_count_++; // error: increment of member ‘Counter::wall_count_’ in read-only object -> const때문에 a의 변수가 읽기 전용이 되었다는 뜻
        return wall_count_;
    }

    private:
        std::string name_;
        int wall_count_ = 0; 
}; // error: expected ‘;’ after class definition -> 함수의 } 뒤에는 ;를 붙이지 않지만, 클래스의 } 뒤에는 붙여야함

int main()
{
    Counter a("A"); // a.name_ "A", a.wall_count_ = 0
    Counter b("B"); // b.name_ "B", b.wall_count_ = 0 

    a.add(100); // a.wall_count_ = 1
    a.add(70); // a.wall_count_ = 2
    b.add(0); // b에 0을 넣음 -> b.wall_count = 0
    // a.wall_count_ = 10; // error: ‘int Counter::wall_count_’ is private within this context -> wall_count는 private: 아래에 있어서 클래스 안에서만 사용이 가능하며, main은 클래스 밖임.

    std::cout << "A 벽 " << a.get_count() << std::endl;
    std::cout << "B 벽 " << b.get_count() << std::endl;
    return 0;
}