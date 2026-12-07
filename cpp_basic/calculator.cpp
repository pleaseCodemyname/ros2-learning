#include <iostream>

int main() {
    int a, b;
    std::cout << "두 정수를 입력하세요: ";
    std::cin >> a >> b;

    std::cout << "합: " << a + b << std::endl;
    std::cout << "차: " << a - b << std::endl;
    std::cout << "곱: " << a * b << std::endl;
    std::cout << "몫: " << a % b << std::endl;

    return 0;
}
