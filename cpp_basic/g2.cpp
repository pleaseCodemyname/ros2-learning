#include <iostream>
#include <vector>

int main()
{
    std::vector<int> cells = {0, 100, -1, 0, 70, 0}; // 6개, std::vector = std.vector -> std::vecotr<int>: 표준 라이브러리 안에 있는 배열에 <int>형태를 담아

    cells.push_back(100); // 맨 뒤에 추가 = 7개
    std::cout << "칸 " << cells.size() << "개" << std::endl; // 개수

    int free_count = 0; // 빈 칸: 값이 0
    int wall_count = 0; // 벽: 50 이상
    int unknown_count = 0; // 모름: -1

    for (int value: cells) { // int value in cells -> cells에서 하나씩 꺼내서 value에 넣겠다. 
        if (value == 0) {
            free_count++; // 0 0 0 3개
        } else if (value >= 50) {
            wall_count++; // 100 70 100 3개
        } else if(value == -1) {
            unknown_count++; // -1 1개
        }
    }
    std::cout << "빈 칸 " << free_count << ", 벽 " << wall_count << ", 모름 " << unknown_count << std::endl;

    // std::cout << cells.at(10) << std::endl; // 칸이 7개인데 10번째를 읽으려고 함, out_of_ranges로 멈춤
    // std::cout << cells.at[10] << std::endl; // invalid types ‘<unresolved overloaded function type>[int]’ for array subscript -> 함수 이름에 정수를 붙였다. at은 함수라서 번호를 꺼낼 수 없음.
    // std::cout << cells[10] << std::endl; // 0: 범위 검사를 안해서 그자리에 있던 값이 나옴. 
    return 0;
}