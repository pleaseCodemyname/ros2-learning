#include <iostream>

class BankAccount {
private:
    int balance;

public:
    BankAccount(int initial) {
        balance = initial;
    }

    void deposit(int amount) {
        balance += amount;
        std::cout << amount << "원 입금. 잔액: " << balance << std::endl;
    }

    void withdraw(int amount) {
        if (balance >= amount) {
            balance -= amount;
            std::cout << amount << "원 출금. 잔액: " << balance << std::endl;
        } else {
            std::cout << "잔액 부족!" << std::endl;
        }
    }
};

int main() {
    BankAccount myAcc(1000); // myAcc 객체 생성 -> balance = 1000
    myAcc.deposit(500); // 500원 입금. 잔액: 1500
    myAcc.withdraw(300); // 300원 출금. 잔액: 1200
    myAcc.withdraw(500); // 500원 출금. 잔액: 700

    return 0;
}