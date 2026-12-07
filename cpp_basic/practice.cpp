#include <iostream>

int main() {
    int arr[5];
    int sum = 0;

    std::cout << "정수를 입력하세요: ";
    for (int i = 0; i < 5; i++) {
        std::cin >> arr[i]; // arr[0] -> arr[1] -> arr[2] -> arr[3] -> arr[4]
        sum += arr[i]; // sum = 0 + 1 -> sum = 1 + 2 -> sum = 3 + 3 -> sum = 6 + 4 -> sum = 10 + 5
    }

    std::cout << "합계 = " << sum << std::endl; // 합계 = 15
    return 0;
}