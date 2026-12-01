#include <iostream> // input&output stream: 입력과 출력을 담은 표준 라이브러리 파일
#include <vector>

void add_copy(std::vector<int> cells) // &가 없으면 복사본을 받아서, 함수 안에서 바꿔도 원래 것은 그대로 -> std.vector 배열에 <int>타입인 cells라는 변수 넣을 것임 | void: 돌려주는 값이 없다, 함수 맨 앞에는 돌려줄 타입을 적지만, 돌려줄 것이 없을 때는 void로 적음
{
    cells.push_back(100); // 31번 실행 후 add_copy의 cells = {0, 100, -1, 100}
}

void add_ref(std::vector<int> & cells) // &가 있으면 원래 것을 받아서, 함수 안에서 바꾸면 원래 것이 바뀜, 34번 실행 후 add_ref의 cells는 main의 cells를 그대로 물려 받아 -> {0, 100, -1, 100} 4개
{
    cells.push_back(100);
}

// 읽기만 하는 함수: 복사하지 않고 바꾸지도 않음
// int count_walls(const std::vector<int> cells) 
// int count_walls(std::vector<int> cells)
int count_walls(const std::vector<int> &cells)
{
    int count = 0; 
    // cells.push_back(1); // error: passing ‘const std::vector<int>’ as ‘this’ argument discards qualifiers -> const로 받은 vector를 바꾸려고 했다는 의미
    for(int value : cells) { // value in cells
        if (value >= 50) { // 0 100 -1 100
            count++; // 0 1 1 2 
        }
    }
    return count; // 2
}

int main()
{
    std::vector<int> cells = {0, 100, -1}; // cells가 처음 만들어진 순간
    std::cout << "처음 " << cells.size() << std::endl; // 3개 {0, 100, -1}

    add_copy(cells); // main의 cells {0, 100, -1} 값을 add_copy의 cells에 복사 {0, 100, -1}
    std::cout << "add_copy 뒤 " << cells.size() << std::endl; // 3개

    add_ref(cells); // main의 cells {0, 100, -1}
    std::cout << "add_ref 뒤 " << cells.size() << std::endl; // 4개

    // 현재 main함수의 cells: {0, 100, -1, 100}
    std::cout << "벽 " << count_walls(cells) << std::endl;
    std::cout << "count_walls 뒤 " << cells.size() << std::endl; // count_walls함수에 &cells -> cells.push_back(1)이 count_walls 내부의 cells이 아닌 main의 cells가 5개로 늘어남
    return 0;
}

