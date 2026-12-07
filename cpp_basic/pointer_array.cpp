#include <iostream>

int main() {
    int arr[3] = {5, 10, 15};
    int* p = arr; // 배열 이름은 &를 붙이지 않아도 이미 주소임

    std::cout << arr << std::endl; // 0x7fffacb09bac
    std::cout << &arr[1] << std::endl; // 0x7ffe491eb400
    std::cout << &arr[2] << std::endl; // 0x7ffe491eb404
    for (int i = 0; i < 3; i++) {
        std::cout << &arr[i] << std::endl; // 0x7fffacb09bac -> 0x7ffe491eb400 -> 0x7ffe491eb404
        std::cout << arr[i] << std::endl;  // 5 -> 10 -> 15
        std::cout << *(p + i) << " " << std::endl; // 5 -> 10 -> 15
    }
    std::cout << std::endl;

    return 0;
}