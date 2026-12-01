#include <iostream>
#include <memory> //shared_ptr, make_shared

class Counter
{
public:
    void add(int value) // add함수의 들어오는 값은 int형식의 변수명: value, void 타입이니깐 이 값을 내보내지는 않는다.
    {
        if (value >= 50){
            wall_count_++;
        }
    }

    int get_count() const
    {
        return wall_count_;
    }

private:
    int wall_count_ = 0;
}; // end of class

int main()
{
    // 1. 객체를 바로 만들기: .을 씀
    Counter a;
    a.add(100);
    std::cout << "a 벽 " << a.get_count() << std::endl;

    // 2. Counter 객체를 만들고, p가 그것을 가리킴: ->를 씀
    std::shared_ptr<Counter> p = std::make_shared<Counter>();
    p->add(100);

    // 3. q에 p를 넣음
    std::shared_ptr<Counter> q = p;
    q->add(70);

    std::cout << "p 벽 " << p->get_count() << std::endl; // p가 가리키는 객체의 벽 개수
    std::cout << "q 벽 " << q->get_count() << std::endl; // q가 가리키는 객체의 벽 개수
    return 0;
}