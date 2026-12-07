# Отчет по лабораторной работе №9

## Реализация функций CRUD над студентами / модуль `group.py`
Все функции получают путь к CSV-файлу первым аргументом и не хранят состояние внутри себя. Каждая изменяющая операция (add, remove, update) работает по схеме загрузить → изменить в памяти → сохранить файл целиком (), потому что CSV не умеет менять одну строку на месте. Читающие операции (list, find) файл не изменяют.

### Импортируемые библиотеки
* `csv` – стандартная библиотека, DictReader и DictWriter для чтения и записи строк как словарей.
* `pathlib.Path` – стандартная библиотека, работа с путями и создание каталогов.
* `src.lab08.models` – модуль ЛР8: student_fields, student_from_dict, student_to_dict, validate_student.
* `src.lab04.io_txt_csv` - проверяет наличие родительских папок, если их нет, то создает их
```python 
import csv
from pathlib import Path
from src.lab08.models import student_fields, student_from_dict, student_to_dict, validate_student
from src.lab04.io_txt_csv import ensure_parent_dir
```

### Служебные функции хранилища
1. `ensure_storage(path)` - если файла нет, создаёт недостающие каталоги и сам файл с одной строкой-заголовком. Если файл уже есть, ничего не делает и содержимое не трогает.
```python
def ensure_storage(path):
    '''
    Создание .csv файла с заголовком для хранения записей о студентах.
    '''
    p = Path(path)
    if p.suffix != '.csv': raise ValueError('Файл должен быть в .csv формате')
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(','.join(STUDENT_FIELDS), encoding='utf-8')
```

2. `load_students(path)` — загружает студентов из CSV-файла, проверяет каждой записи. Возвращает список студентов.
```python
def load_students(path) -> list[dict]:
    '''
    Загрузить данные студентов из CSV-файла.
    '''
    c_p = Path(path)
    
    if not c_p.exists():
        raise FileNotFoundError(f"Указанный CSV файл не найден: {c_p}")
    
    if c_p.suffix.lower() != '.csv':
        raise ValueError(f"Указанный файл не формата CSV: {c_p}")
    

    with open(c_p, 'r', encoding='utf-8') as c_f:
        reader = csv.DictReader(c_f)
        if reader.fieldnames is None:
            raise ValueError("CSV файл пустой")
        data = list(reader)
    if not data:
        raise ValueError("Файл CSV не содержит данных")
    students=[]
    for i,item in enumerate(data,1):
        try:
            students.append(student_from_dict(item))
        except ValueError as e:
            raise ValueError (f'ошибка в записи под indx {i}: {e}') from e
        except TypeError as e:
            raise TypeError (f'ошибка в записи под indx {i}: {e}') from e
    return students
```

3. `save_students(path, students)` — сохраняет список студентов в CSV-файл. Перед записью создаёт необходимые родительские папки, затем записывает заголовок и данные.
```python
def save_students(path, students):
    '''
    Создание .csv файла с записями из списка "students".
    '''
    c_p = Path(path)
    if not isinstance(students,list):
        raise TypeError(f'ожидается список, получено {type(students)}')
    for i in students:
        validate_student(i)
            
    ensure_storage(c_p)
            
    with open(c_p, 'w', newline="", encoding="utf-8") as c_f:
            writer = csv.DictWriter(c_f, restval="",fieldnames=HEADER)
            writer.writeheader()
            writer.writerows(students)
```

### CRUD
1. `add_student(path, student)` — добавляет нового студента в хранилище. Проверяет корректность данных.
```python

def add_student(path: str | Path, student: dict) -> None:
    '''
    Добавление студента в конец записи.
    '''
    validate_student(student)
    students_from_file = load_students(Path(path))
    students_from_file.append(student)
    save_students(path, students_from_file)
```

2. `list_students(path, sort_by=None)` — возвращает список всех студентов. При указании sort_by сортирует записи по ФИО или среднему баллу.
```python
def list_students(path: str | Path, sort_by=None) -> list[dict]:
    '''
    Сортировка записей по параметру sort_by (sort_by ∈ {None, "fio", "gpa"}).
    '''
    if sort_by not in {None, "fio", "gpa"}: raise ValueError(f'"{sort_by}" не является параметром для сортировки')
    students_to_sort = load_students(Path(path))
    return sorted(students_to_sort, key=sort_by)
```

3. `find_students(path, substr)` — ищет студентов по указанной подстроке в ФИО без учёта регистра.
```python
def find_students(path, substr) -> list[dict]:
    '''
    Поиск записей, в которые входит аргумент "substr" (без учёта регистра).
    '''
    rows = load_students(path)
    return [r for r in rows if substr.casefold() in r["fio"].casefold()]
```

4. `remove_student(path, fio)` — удаляет из хранилища студента с указанным ФИО и возвращает количество удалённых записей.
```python
def remove_student(path, fio) -> int:
    '''
    Удаление записей со значением fio, совпадающим с заданным параметром.
    Вывод количества таких записей.
    '''
    rows = load_students(path)
    k=0
    for i, r in enumerate(rows):
        if r["fio"] == fio:
            rows.pop(i)
            k+=1
    save_students(path,rows)
    return k
```

5. `update_student(path, fio, **fields)` — изменяет данные существующего студента. Проверяет названия переданных полей и сохраняет обновлённую запись. Возвращает True, если студент найден и изменён, и False, если студент не найден.
```python
def update_student(path, fio, **fields) -> bool:
    '''
    Обновление параметров первого студента с заданным "fio".
    Возвращает True при успешном обновлении и False, если студент не найден.
    '''
    if (key not in HEADER for key in fields):
        raise KeyError(f'неизвестное поле в {fields}')
    rows = load_students(path)

    for i, r in enumerate(rows):
        if r["fio"] == fio:
            rows[i] = student_from_dict({**r,**fields})
            save_students(path,rows)
            return True
    return False
```

## CLI / `cli_students.py`
### Импортируемые библиотеки
* `argparse` — обработка аргументов командной строки.
* `sys` — вывод ошибок в stderr и завершение программы.
* `make_student, format_student` — создание и форматирование записей студентов.
* `ensure_storage, add_student, list_students, find_students, remove_student, update_student` — создание CSV-хранилища и выполнение операций добавления, просмотра, поиска, удаления и изменения данных студентов.
```python
import argparse
import sys
from src.lab08.models import make_student, format_student
from src.lab09.group import ensure_storage, add_student, list_students, find_students, remove_student, update_student
```

`default_db` — переменная, хранящая путь к CSV-файлу с данными студентов по умолчанию.
```python
default_db = 'data/lab09/students.csv'
```

`fail(message)` — функция для вывода сообщения об ошибке в поток stderr и завершения программы с кодом 1.
```python
def fail(message):
    """Печатает ошибку в stderr и завершает программу с кодом 1."""
    print(f"Ошибка: {message}", file=sys.stderr)
    raise SystemExit(1)
```

Настройка парсера (`argparse`):
```python
def main():
    #общий параметр db для всех подкоманд
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument('--db', default=default_db, help=f'путь к csv-хранилищу, по умолчанию: {default_db}')

    parser = argparse.ArgumentParser(description="Утилита для хранилища студентов (CSV)")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser('add', parents=[common], help='добавить студента')
    p.add_argument('--fio', required=True, help='ФИО студента')
    p.add_argument('--birthdate', required=True, help='дата рождения, формат ГГГГ-ММ-ДД')
    p.add_argument('--group', required=True, help='группа')
    p.add_argument('--gpa', type=float, required=True, help='средний балл от 0 до 5')

    p = sub.add_parser('list', parents=[common], help='вывести всех студентов')
    p.add_argument('--sort',choices=['fio','gpa'],help='сортировка по ФИО или среднему баллу')

    p = sub.add_parser('find', parents=[common], help='найти студента')
    p.add_argument('--q', required=True, help='подстрока для поиска (регистр не важен)')

    p = sub.add_parser('remove', parents=[common], help='удалить студента')
    p.add_argument('--fio', required=True, help='ФИО удаляемого студента')

    p = sub.add_parser('update', parents=[common], help='изменить данные студента')
    p.add_argument('--fio', required=True, help='ФИО студента, чьи данные меняем')
    p.add_argument("--gpa", type=float, help="новый средний балл")
    p.add_argument("--group", help="новая группа")
    p.add_argument("--birthdate", help="новая дата рождения, формат ГГГГ-ММ-ДД")

    args = parser.parse_args()
    
    if args.cmd is None:
        parser.error("укажите подкоманду: add, list, find, remove, update")


    try:
        ensure_storage(args.db)

        if args.cmd == "add":
            student = make_student(args.fio, args.birthdate, args.group, args.gpa)
            add_student(args.db, student)
            print(f"Добавлен: {format_student(student)}")

        elif args.cmd == "list":
            students = list_students(args.db, args.sort)
            if not students:
                print("Студентов нет")
            for s in students:
                print(format_student(s))

        elif args.cmd == "find":
            students = find_students(args.db, args.q)
            if not students:
                print("Ничего не найдено")
            for s in students:
                print(format_student(s))

        elif args.cmd == "remove":
            print(f"Удалено записей: {remove_student(args.db, args.fio)}")

        elif args.cmd == "update":
            fields = {}
            if args.gpa is not None:
                fields["gpa"] = args.gpa
            if args.group is not None:
                fields["group"] = args.group
            if args.birthdate is not None:
                fields["birthdate"] = args.birthdate
            if not fields:
                parser.error("укажите хотя бы одно поле для изменения: --gpa, --group или --birthdate")
            if update_student(args.db, args.fio, **fields):
                print(f"Обновлено: {args.fio}")
            else:
                fail(f"студент не найден: {args.fio}")
    except KeyError as e:
        fail(e.args[0])
    except (ValueError, FileNotFoundError) as e:
        fail(e)

if __name__ == '__main__':
    main()
```
1. Параметр `--db`. Задаётся в общем парсере common с `add_help=False`, чтобы использовать его во всех подкомандах без дублирования. Подключается к ним через `parents=[common]`. По умолчанию используется путь `data/lab09/students.csv`.

2. Подкоманды. Создаются через `add_subparsers(dest="cmd")`: add, list, find, remove, update. Для add все аргументы обязательные, для update обязателен только `--fio`, остальные поля необязательные. Для `--sort` заданы допустимые значения fio и gpa.

3. Обработка ошибок. Функция `fail()` выводит сообщение об ошибке в stderr и завершает программу с кодом 1. В основном блоке обрабатываются ValueError, KeyError и FileNotFoundError. Ошибки аргументов (например, отсутствие подкоманды или попытка update без указания полей) обрабатываются через `argparse` с кодом возврата 2.

## Работа парсера
### Блок создания файлов и добавления студентов
![](../../images/lab09/add.png)

### Файл после
![](../../images/lab09/file_after_add.png)

### Блок взаимодействия
![](../../images/lab09/interactions_2.jpg)
*сортировка по gpa + поиск*

![](../../images/lab09/sort.png)
*вывод без сортировки*

![](../../images/lab09/update.png)

![](../../images/lab09/file_after_update.png)
![](../../images/lab09/remove.png)
![](../../images/lab09/file_after_remove.png)
*изменение + удаление студента*





### Блок ошибок
![](../../images/lab09/errors.png)