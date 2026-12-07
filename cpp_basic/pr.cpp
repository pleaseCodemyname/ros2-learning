#include <string>
#include <vector>
#include <iostream>

using namespace std;

int solution(int num1, int num2) {
    int answer = (double)num1 / num2 * 1000;
    cout << answer << endl;
    return answer;
}

int main() {
    solution(7, 3);
    return 0;
}