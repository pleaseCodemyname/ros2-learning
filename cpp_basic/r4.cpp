#include <iostream>
#include <string>

class Counter
{
public:
  Counter(std::string name): name_(name) {
    std::cout << name_ <<" 만듬" << std::endl;
  }

  void add(int value) {
    if (value >= 50) {
      wall_count_++
    }
  }
  
  int get count() const {
    return wall_count_;
  }

private: // 밖에서 마음대로 바꾸지 못하게
  std::string name_;
  int wall_count_ = 0;
};

int main() {
  Counter a("A");
  Counter b("B");

  a.add(80)
  a.add(70)
  b.add(0)

  std::cout << "A 벽 " << a.get_count() << std::endl;
  std::cout << "B 벽 " << b.get_count() << std::endl;

  return 0;
}

