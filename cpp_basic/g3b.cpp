# include <iostream>

void plus_copy(int x) { x= x + 1; }  // 6 = 5 + 1 이 되지만, 여기서 끝남 반환하지 않음, x는 a의 복사본이라 함수가 끝나면 사라짐
void plus_ref(int & x) { x = x + 1; } // x가 main의 a 그 자체라서 x를 바꾸면 a가 바로 6이됨

int main()
{
    int a = 5;
    plus_copy(a); // plus_copy에 5 전달(값 5를 복사해서 전달)
    std::cout << a << std::endl; // 5
    plus_ref(a); // plus_ref에 a 자체를 전달
    std::cout << a << std::endl; // 6
    return 0;
}