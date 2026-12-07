import csv
from pathlib import Path
from src.lab08.models import STUDENT_FIELDS, student_from_dict, validate_student

HEADER = STUDENT_FIELDS


def ensure_storage(path):
    '''
    Создание .csv файла с заголовком для хранения записей о студентах.
    '''
    p = Path(path)
    if p.suffix != '.csv': raise ValueError('Файл должен быть в .csv формате')
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(','.join(STUDENT_FIELDS), encoding='utf-8')
    

# ensure_storage("data/samples/lab09/students_input.csv")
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
    students=[]
    for i,item in enumerate(data,1):
        try:
            students.append(student_from_dict(item))
        except ValueError as e:
            raise ValueError (f'ошибка в записи под indx {i}: {e}') from e
        except TypeError as e:
            raise TypeError (f'ошибка в записи под indx {i}: {e}') from e
    return students


st = load_students("data/lab09/students.csv")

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

save_students("data/samples/lab09/students_input.csv",st)

def list_students(path: str | Path, sort_by=None) -> list[dict]:
    '''
    Сортировка записей по параметру sort_by (sort_by ∈ {None, "fio", "gpa"}).
    '''
    if sort_by not in {None, "fio", "gpa"}: raise ValueError(f'"{sort_by}" не является параметром для сортировки')
    students_to_sort = load_students(Path(path))
    if sort_by :
        return sorted(students_to_sort, key=lambda x: x[sort_by])
    return students_to_sort


def add_student(path: str | Path, student: dict) -> None:
    '''
    Добавление студента в конец записи.
    '''
    validate_student(student)
    students_from_file = load_students(Path(path))
    students_from_file.append(student)
    save_students(path, students_from_file)


def find_students(path, substr) -> list[dict]:
    '''
    Поиск записей, в которые входит аргумент "substr" (без учёта регистра).
    '''
    rows = load_students(path)
    return [r for r in rows if substr.casefold() in r["fio"].casefold()]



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


def update_student(path, fio, **fields) -> bool:
    '''
    Обновление параметров первого студента с заданным "fio".
    Возвращает True при успешном обновлении и False, если студент не найден.
    '''
    if any(key not in HEADER for key in fields):
        raise KeyError(f'неизвестное поле в {fields}')
    rows = load_students(path)

    for i, r in enumerate(rows):
        if r["fio"] == fio:
            rows[i] = student_from_dict({**r,**fields})
            save_students(path,rows)
            return True
    return False

