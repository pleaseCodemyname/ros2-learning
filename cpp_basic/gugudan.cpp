#include <iostream>

// int main() {
//     int n;
//     std::cout << "구구단 단수를 입력하세요: ";
//     std::cin >> n;

//     for (int i = 1; i <= 9; i++) {
//         std::cout << n << " x " << i << " = " << n * i << std::endl;
//     }

//     return 0;
// }

int main() {
    int n;
    std::cout << "구구단 수 입력: ";
    std::cin >> n;

    int i = 1;
    while(i < 10) {
    std::cout << n << " x " << i << " = " << n * i << std::endl;
    i++;
    }

    return 0;
}