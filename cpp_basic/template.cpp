#include <iostream>


/*
템플릿 이 왜 필요한가?
두 수 중 큰 값을 돌려주는 함수를 만든다고 가정할 때, C++은 타입을 꼭 적어야해서 int용과 double용을 따로 만들어야함.
*/

// 내용은 같고 타입만 다름. string용 float용이 필요하면 또 만들어야함.
int bigger_int(int a, int b) { 
    if (a > b) 
        return a;
    return b;
    }
double bigger_double(double a, double b) {
    if (a > b)
        return a; 
    return b;
    }

// 템플릿으로 한 번에
template <typename T>
T bigger(T a, T b) {
    if (a > b) return a;
        return b;
}
// template <typename T>: "T라는 자리를 하나 비워두겠다. T에는 나중에 타입이 들어온다."
// 함수 안에서 int나 double 대신 T를 씁니다.

/*
쓸 때는 <>에 타입을 넣음.
bigger<int>(3, 7) // T = int -> 7
bigger<double>(0.5, 0.2) // T = double -> 0.5
*/

int main() {
    std::cout << bigger(3, 7) << std::endl;
    std::cout << bigger<double>(3, 0.5) << std::endl;
    std::cout << std::fixed << bigger<double>(3, 0.5) << std::endl;
    
    return 0;
}