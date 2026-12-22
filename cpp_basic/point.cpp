#include <iostream>
using namespace std;

int main() {
    int arr[3] = {5, 10, 15};
    int* p = arr;  // 배열 이름은 첫 원소 주소
    cout << p << endl; // 0x7ffc95ea6f2c

    for (int i = 0; i < 3; i++) {
        cout << p + i << endl; // 0x7ffc95ea6f2c -> 0x7ffcb2c2dc80 -> 0x7ffcb2c2dc84
        cout << *(p + i) << endl; // 5 -> 10 -> 15
    }
    cout << endl;

    return 0;
}
