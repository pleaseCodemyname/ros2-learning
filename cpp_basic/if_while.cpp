// #include <iostream>

// int main() {
//     int score;
//     std::cout << "점수를 입력하세요: ";
//     std::cin >> score;

//     if (score >= 90) {
//         std::cout << "A 학점" << std::endl;
//     } else if (score >= 80) {
//         std::cout << "B 학점" << std::endl;
//     } else if (score >= 70) {
//         std::cout << "C 학점" << std::endl;
//     } else {
//         std::cout << "F 학점" << std::endl;
//     }

//     return 0;
// }

#include <iostream>

int main() {
    for (int i = 1; i <=5; i++) {
        std::cout << i << " ";
    }
    std::cout << std::endl;

    int j = 1;
    while(j <=5) {
        std::cout << j << " ";
        j++;
    }
    std::cout << std::endl;

    return 0;
}