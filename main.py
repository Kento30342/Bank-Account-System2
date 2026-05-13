import json
from datetime import datetime
from collections import deque
from abc import ABC, abstractmethod
import os

# ==================== МОДЕЛИ (Model) ====================

class Transaction:
    """Класс транзакции"""
    def __init__(self, transaction_id, account_id, transaction_type, amount, date=None):
        self.transaction_id = transaction_id
        self.account_id = account_id
        self.transaction_type = transaction_type
        self.amount = amount
        self.date = date or datetime.now()

    def to_dict(self):
        """Сериализация в словарь"""
        return {
            'transaction_id': self.transaction_id,
            'account_id': self.account_id,
            'transaction_type': self.transaction_type,
            'amount': self.amount,
            'date': self.date.isoformat()
        }

    @classmethod
    def from_dict(cls, data):
        """Десериализация из словаря"""
        return cls(
            data['transaction_id'],
            data['account_id'],
            data['transaction_type'],
            data['amount'],
            datetime.fromisoformat(data['date'])
        )

    def __str__(self):
        return f"[{self.date.strftime('%Y-%m-%d %H:%M:%S')}] {self.transaction_type}: ${self.amount:.2f}"


class TransactionHistoryQueue:
    """Очередь истории транзакций"""
    def __init__(self, max_size=100):
        self.queue = deque(maxlen=max_size)

    def add_transaction(self, transaction):
        """Добавление транзакции в очередь"""
        self.queue.append(transaction)

    def get_all_transactions(self):
        """Получение всех транзакций"""
        return list(self.queue)

    def clear(self):
        """Очистка очереди"""
        self.queue.clear()

    def __len__(self):
        return len(self.queue)


class Account(ABC):
    """Абстрактный базовый класс счета"""
    def __init__(self, account_id, owner_name, balance=0.0):
        self.account_id = account_id
        self.owner_name = owner_name
        self.balance = balance
        self.transaction_history = TransactionHistoryQueue()

    @abstractmethod
    def get_account_type(self):
        pass

    def deposit(self, amount):
        """Внесение средств"""
        if amount <= 0:
            raise ValueError("Сумма должна быть положительной")

        self.balance += amount
        transaction = Transaction(
            len(self.transaction_history) + 1,
            self.account_id,
            "deposit",
            amount
        )
        self.transaction_history.add_transaction(transaction)
        return transaction

    def withdraw(self, amount):
        """Снятие средств"""
        if amount <= 0:
            raise ValueError("Сумма должна быть положительной")
        if amount > self.balance:
            raise ValueError("Недостаточно средств")

        self.balance -= amount
        transaction = Transaction(
            len(self.transaction_history) + 1,
            self.account_id,
            "withdraw",
            amount
        )
        self.transaction_history.add_transaction(transaction)
        return transaction

    def to_dict(self):
        """Сериализация счета в словарь"""
        return {
            'account_id': self.account_id,
            'owner_name': self.owner_name,
            'balance': self.balance,
            'account_type': self.get_account_type(),
            'transaction_history': [t.to_dict() for t in self.transaction_history.get_all_transactions()]
        }

    @classmethod
    def from_dict(cls, data):
        """Десериализация счета из словаря"""
        if data['account_type'] == 'Checking':
            account = CheckingAccount(data['account_id'], data['owner_name'], data['balance'])
        elif data['account_type'] == 'Savings':
            account = SavingsAccount(data['account_id'], data['owner_name'], data['balance'])
        elif data['account_type'] == 'Credit':
            account = CreditAccount(data['account_id'], data['owner_name'], data['balance'])
        else:
            raise ValueError(f"Неизвестный тип счета: {data['account_type']}")

        # Восстановление истории транзакций
        for t_data in data['transaction_history']:
            account.transaction_history.add_transaction(Transaction.from_dict(t_data))

        return account

    def __str__(self):
        return f"{self.get_account_type()} счет #{self.account_id} | Владелец: {self.owner_name} | Баланс: ${self.balance:.2f}"


class CheckingAccount(Account):
    """Расчетный счет"""
    def get_account_type(self):
        return "Checking"


class SavingsAccount(Account):
    """Сберегательный счет с лимитом снятия"""
    def get_account_type(self):
        return "Savings"

    def withdraw(self, amount):
        if amount > 1000:
            raise ValueError("Лимит снятия со сберегательного счета: $1000 в день")
        return super().withdraw(amount)


class CreditAccount(Account):
    """Кредитный счет с кредитным лимитом"""
    def __init__(self, account_id, owner_name, balance=0.0, credit_limit=2000.0):
        super().__init__(account_id, owner_name, balance)
        self.credit_limit = credit_limit

    def get_account_type(self):
        return "Credit"

    def withdraw(self, amount):
        if amount <= 0:
            raise ValueError("Сумма должна быть положительной")
        if amount > self.balance + self.credit_limit:
            raise ValueError(f"Превышен кредитный лимит (${self.credit_limit:.2f})")

        self.balance -= amount
        transaction = Transaction(
            len(self.transaction_history) + 1,
            self.account_id,
            "withdraw",
            amount
        )
        self.transaction_history.add_transaction(transaction)
        return transaction

    def to_dict(self):
        data = super().to_dict()
        data['credit_limit'] = self.credit_limit
        return data

    @classmethod
    def from_dict(cls, data):
        account = super().from_dict(data)
        account.credit_limit = data.get('credit_limit', 2000.0)
        return account


# ==================== ПРЕДСТАВЛЕНИЕ (View) ====================

class BankView:
    """Класс для взаимодействия с пользователем"""

    @staticmethod
    def clear_screen():
        """Очистка экрана"""
        os.system('cls' if os.name == 'nt' else 'clear')

    @staticmethod
    def show_menu():
        """Отображение главного меню"""
        print("\n" + "="*60)
        print("          БАНКОВСКАЯ СИСТЕМА")
        print("="*60)
        print("1. Создать новый счет")
        print("2. Просмотреть все счета")
        print("3. Внести депозит")
        print("4. Снять средства")
        print("5. Перевести средства между счетами")
        print("6. Показать историю транзакций")
        print("7. Фильтрация транзакций")
        print("8. Сохранить данные в JSON")
        print("9. Загрузить данные из JSON")
        print("0. Выйти")
        print("-"*60)
        return input("Выберите опцию: ").strip()

    @staticmethod
    def show_account_creation_form():
        """Форма создания счета"""
        print("\n--- Создание нового счета ---")
        owner_name = input("Имя владельца: ").strip()
        if not owner_name:
            return None, None

        print("\nТипы счетов:")
        print("1. Расчетный счет (Checking) - без ограничений")
        print("2. Сберегательный счет (Savings) - лимит снятия $1000")
        print("3. Кредитный счет (Credit) - кредитный лимит $2000")
        account_type_choice = input("Выберите тип (1-3): ").strip()

        account_types = {
            '1': 'Checking',
            '2': 'Savings',
            '3': 'Credit'
        }

        account_type = account_types.get(account_type_choice)
        if not account_type:
            print("❌ Неверный выбор типа счета!")
            return None, None

        return owner_name, account_type

    @staticmethod
    def get_amount_input(prompt="Сумма: $"):
        """Получение суммы от пользователя"""
        try:
            amount = float(input(prompt))
            if amount <= 0:
                print("❌ Сумма должна быть положительной!")
                return None
            return amount
        except ValueError:
            print("❌ Ошибка: Введите корректное число!")
            return None

    @staticmethod
    def get_account_id_input(prompt="ID счета: "):
        """Получение ID счета от пользователя"""
        try:
            return int(input(prompt))
        except ValueError:
            print("❌ Ошибка: ID должен быть числом!")
            return None

    @staticmethod
    def get_filter_criteria():
        """Получение критериев фильтрации"""
        print("\n--- Фильтрация транзакций ---")
        print("1. По дате")
        print("2. По типу транзакции")
        print("3. По ID счета")
        print("4. Показать все")
        choice = input("Выберите опцию: ").strip()

        filter_type = None
        filter_value = None

        if choice == '1':
            date_str = input("Введите дату (YYYY-MM-DD): ").strip()
            try:
                filter_type = 'date'
                filter_value = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                print("❌ Некорректный формат даты!")
                return None, None
        elif choice == '2':
            print("Типы транзакций: deposit, withdraw, transfer")
            filter_type = 'type'
            filter_value = input("Введите тип транзакции: ").strip().lower()
        elif choice == '3':
            try:
                filter_type = 'account'
                filter_value = int(input("Введите ID счета: ").strip())
            except ValueError:
                print("❌ Некорректный ID!")
                return None, None
        elif choice == '4':
            filter_type = 'all'
            filter_value = None
        else:
            print("❌ Неверный выбор!")
            return None, None

        return filter_type, filter_value

    @staticmethod
    def show_accounts(accounts):
        """Отображение списка счетов"""
        if not accounts:
            print("\n❌ Счета не найдены!")
            return

        print("\n" + "="*80)
        print("СПИСОК СЧЕТОВ")
        print("="*80)
        for account in accounts:
            print(account)
        print("-"*80)
        print(f"Всего счетов: {len(accounts)}")

    @staticmethod
    def show_transactions(transactions):
        """Отображение транзакций"""
        if not transactions:
            print("\n❌ Транзакции не найдены!")
            return

        print("\n" + "="*80)
        print("ИСТОРИЯ ТРАНЗАКЦИЙ")
        print("="*80)
        print(f"{'ID':<4} {'Дата и время':<20} {'Тип':<12} {'Счет':<6} {'Сумма':<10}")
        print("-"*80)
        for t in transactions:
            print(f"{t.transaction_id:<4} {t.date.strftime('%Y-%m-%d %H:%M:%S'):<20} "
                  f"{t.transaction_type:<12} {t.account_id:<6} ${t.amount:<10.2f}")
        print("-"*80)
        print(f"Всего транзакций: {len(transactions)}")

    @staticmethod
    def show_message(message, is_error=False):
        """Отображение сообщения"""
        prefix = "❌" if is_error else "✅"
        print(f"\n{prefix} {message}")

    @staticmethod
    def show_info(message):
        """Отображение информационного сообщения"""
        print(f"\nℹ️ {message}")

    @staticmethod
    def wait_for_user():
        """Ожидание нажатия Enter"""
        input("\nНажмите Enter для продолжения...")


# ==================== КОНТРОЛЛЕР (Controller) ====================

class BankController:
    """Контроллер для управления банковской системой"""

    def __init__(self):
        self.accounts = {}
        self.next_account_id = 1
        self.transaction_counter = 1

    def create_account(self, owner_name, account_type):
        """Создание нового счета"""
        account_id = self.next_account_id
        self.next_account_id += 1

        if account_type == 'Checking':
            account = CheckingAccount(account_id, owner_name)
        elif account_type == 'Savings':
            account = SavingsAccount(account_id, owner_name)
        elif account_type == 'Credit':
            account = CreditAccount(account_id, owner_name)
        else:
            raise ValueError("Неверный тип счета")

        self.accounts[account_id] = account
        return account

    def get_account(self, account_id):
        """Получение счета по ID"""
        if account_id not in self.accounts:
            raise ValueError(f"Счет #{account_id} не найден")
        return self.accounts[account_id]

    def deposit(self, account_id, amount):
        """Внесение депозита"""
        account = self.get_account(account_id)
        transaction = account.deposit(amount)
        return transaction

    def withdraw(self, account_id, amount):
        """Снятие средств"""
        account = self.get_account(account_id)
        transaction = account.withdraw(amount)
        return transaction

    def transfer(self, from_account_id, to_account_id, amount):
        """Перевод средств между счетами"""
        if from_account_id == to_account_id:
            raise ValueError("Нельзя перевести средства на тот же счет")

        from_account = self.get_account(from_account_id)
        to_account = self.get_account(to_account_id)

        # Снятие со счета отправителя
        from_account.withdraw(amount)

        # Зачисление на счет получателя
        to_account.deposit(amount)

        # Создание транзакций перевода
        transaction1 = Transaction(
            len(from_account.transaction_history) + 1,
            from_account_id,
            f"transfer_to_{to_account_id}",
            amount
        )
        from_account.transaction_history.add_transaction(transaction1)

        transaction2 = Transaction(
            len(to_account.transaction_history) + 1,
            to_account_id,
            f"transfer_from_{from_account_id}",
            amount
        )
        to_account.transaction_history.add_transaction(transaction2)

        return transaction1

    def get_all_accounts(self):
        """Получение всех счетов"""
        return list(self.accounts.values())

    def get_all_transactions(self):
        """Получение всех транзакций"""
        transactions = []
        for account in self.accounts.values():
            transactions.extend(account.transaction_history.get_all_transactions())
        return sorted(transactions, key=lambda x: x.date, reverse=True)

    def filter_transactions(self, transactions, filter_type, filter_value):
        """Фильтрация транзакций"""
        if not filter_type or filter_type == 'all':
            return transactions

        filtered = []
        for transaction in transactions:
            if filter_type == 'date':
                if transaction.date.date() == filter_value:
                    filtered.append(transaction)
            elif filter_type == 'type':
                if filter_value in transaction.transaction_type:
                    filtered.append(transaction)
            elif filter_type == 'account':
                if transaction.account_id == filter_value:
                    filtered.append(transaction)

        return filtered

    def save_to_json(self, filename='bank_data.json'):
        """Сохранение данных в JSON файл"""
        try:
            data = {
                'next_account_id': self.next_account_id,
                'accounts': [account.to_dict() for account in self.accounts.values()],
                'saved_at': datetime.now().isoformat()
            }
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            return True, f"Данные сохранены в файл '{filename}'"
        except Exception as e:
            return False, f"Ошибка сохранения: {str(e)}"

    def load_from_json(self, filename='bank_data.json'):
        """Загрузка данных из JSON файла"""
        try:
            if not os.path.exists(filename):
                return False, f"Файл '{filename}' не найден"

            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.next_account_id = data['next_account_id']
            self.accounts.clear()

            for account_data in data['accounts']:
                account = Account.from_dict(account_data)
                self.accounts[account.account_id] = account

            # Обновление счетчика транзакций (не критично, но для порядка)
            all_transactions = self.get_all_transactions()
            if all_transactions:
                self.transaction_counter = max(t.transaction_id for t in all_transactions) + 1

            return True, f"Загружено {len(self.accounts)} счетов из файла '{filename}'"
        except json.JSONDecodeError:
            return False, "Ошибка: файл поврежден (неверный JSON формат)"
        except Exception as e:
            return False, f"Ошибка загрузки: {str(e)}"


# ==================== ГЛАВНОЕ ПРИЛОЖЕНИЕ ====================

class BankApplication:
    """Главное приложение банка"""

    def __init__(self):
        self.controller = BankController()
        self.view = BankView()
        self.running = True

    def run(self):
        """Запуск приложения"""
        self.view.clear_screen()
        self.view.show_message("Добро пожаловать в банковскую систему!", is_error=False)

        # Попытка автоматической загрузки данных
        success, message = self.controller.load_from_json()
        if success:
            self.view.show_message(message)
        else:
            self.view.show_info("Начните с создания счетов или загрузите данные из JSON")

        while self.running:
            self.view.clear_screen()
            choice = self.view.show_menu()

            if choice == '1':
                self.create_account()
            elif choice == '2':
                self.show_accounts()
            elif choice == '3':
                self.deposit()
            elif choice == '4':
                self.withdraw()
            elif choice == '5':
                self.transfer()
            elif choice == '6':
                self.show_transactions()
            elif choice == '7':
                self.filter_transactions()
            elif choice == '8':
                self.save_data()
            elif choice == '9':
                self.load_data()
            elif choice == '0':
                self.exit_app()
            else:
                self.view.show_message("Неверный выбор. Попробуйте снова.", is_error=True)

            if self.running:
                self.view.wait_for_user()

    def create_account(self):
        """Создание нового счета"""
        owner_name, account_type = self.view.show_account_creation_form()
        if owner_name and account_type:
            try:
                account = self.controller.create_account(owner_name, account_type)
                self.view.show_message(f"Счет успешно создан! ID: {account.account_id}, Тип: {account.get_account_type()}")
            except Exception as e:
                self.view.show_message(str(e), is_error=True)

    def show_accounts(self):
        """Просмотр всех счетов"""
        accounts = self.controller.get_all_accounts()
        self.view.show_accounts(accounts)

    def deposit(self):
        """Внесение депозита"""
        account_id = self.view.get_account_id_input()
        if account_id is None:
            return

        amount = self.view.get_amount_input()
        if amount is None:
            return

        try:
            transaction = self.controller.deposit(account_id, amount)
            self.view.show_message(f"Внесено ${amount:.2f} на счет #{account_id}")
        except Exception as e:
            self.view.show_message(str(e), is_error=True)

    def withdraw(self):
        """Снятие средств"""
        account_id = self.view.get_account_id_input()
        if account_id is None:
            return

        amount = self.view.get_amount_input()
        if amount is None:
            return

        try:
            transaction = self.controller.withdraw(account_id, amount)
            self.view.show_message(f"Снято ${amount:.2f} со счета #{account_id}")
        except Exception as e:
            self.view.show_message(str(e), is_error=True)

    def transfer(self):
        """Перевод средств"""
        print("\n--- Перевод средств ---")
        from_id = self.view.get_account_id_input("ID счета-отправителя: ")
        if from_id is None:
            return

        to_id = self.view.get_account_id_input("ID счета-получателя: ")
        if to_id is None:
            return

        amount = self.view.get_amount_input("Сумма перевода: $")
        if amount is None:
            return

        try:
            transaction = self.controller.transfer(from_id, to_id, amount)
            self.view.show_message(f"Переведено ${amount:.2f} со счета #{from_id} на счет #{to_id}")
        except Exception as e:
            self.view.show_message(str(e), is_error=True)

    def show_transactions(self):
        """Показать все транзакции"""
        transactions = self.controller.get_all_transactions()
        self.view.show_transactions(transactions)

    def filter_transactions(self):
        """Фильтрация транзакций"""
        filter_type, filter_value = self.view.get_filter_criteria()
        if filter_type is None:
            return

        all_transactions = self.controller.get_all_transactions()
        filtered = self.controller.filter_transactions(all_transactions, filter_type, filter_value)
        self.view.show_transactions(filtered)

    def save_data(self):
        """Сохранение данных"""
        success, message = self.controller.save_to_json()
        self.view.show_message(message, is_error=not success)

    def load_data(self):
        """Загрузка данных"""
        success, message = self.controller.load_from_json()
        self.view.show_message(message, is_error=not success)
        if success:
            self.view.show_info("Данные успешно загружены!")

    def exit_app(self):
        """Выход из приложения"""
        if self.controller.accounts:
            print("\n" + "-"*60)
            save_choice = input("Сохранить данные перед выходом? (y/n): ").strip().lower()
            if save_choice == 'y':
                success, message = self.controller.save_to_json()
                print(f"{'✅' if success else '❌'} {message}")

        self.view.show_message("До свидания!")
        self.running = False


# ==================== ТОЧКА ВХОДА ====================

if __name__ == "__main__":
    app = BankApplication()
    app.run()
