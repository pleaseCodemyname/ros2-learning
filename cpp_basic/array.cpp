#include <iostream>

/*
배열 (array)
- 같은 자려횽의 데이터를 연속적으로 저장하는 자료구조
인덱스를 통해 접근 가능 (0부터 시작)
ex) int arr[3] = {10, 20, 30};
*/
int main() {
    int arr[3] = {10, 20, 30};

    for (int i = 0; i < 3; i++) {
        std::cout << "arr[" << i << "] = " << arr[i] << std::endl; // arr[0] = 10 arr[1] = 20 arr[2] = 30
    }

    return 0;
}