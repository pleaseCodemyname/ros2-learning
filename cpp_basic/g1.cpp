#include <iostream>

// 지도 칸의 값을 받아 벽이면 true (벽: 값이 50 이상)
bool is_wall(int value) // int인 매개변수 value, 돌려줄 것이 없으면 void
{
    return value >= 50;
}

int main() // 메인 함수
{
    int cells[6] = {0, 100, -1, 0, 70, 0}; // 0 빈 칸, -1 모름, 50이상 벽
    int wall_count = 0;

    // for (int i = 0; i < 10; i++) { // 범위를 넓히면(i < 10)? 에러 없이 배열 밖 메모리에 있던 값까지 읽음 -> 벽 5개(매번 다름). C++는 배열 범위를 검사하지 않음
    for (int i = 0; i < 6; i++) { 
        std::cout << i << "번째: " << cells[i] << std::endl;
        if (is_wall(cells[i])) {
            wall_count++;
        }
    }
    std::cout << "벽 " << wall_count << "개" << std::endl;

    int a = 7;
    // a = "hello"; // a는 int 정수형이었는데 문자열을 넣으면? error: invalid conversion from ‘const char*’ to ‘int’

    std::cout << a / 2 << std::endl; // 3이 나옴 정수로 나눴기 때문에, 소수점 아래를 버림
    std::cout << a / 2.0 << std::endl; // std::cout <<: print. <<로 이어 붙이고 std::endl로 줄을 바꿈, a를 7.0으로 바꿔서 실수로 나눴기 때문에 3.5(double)
    return 0;
}