import os
import shutil
import logging
from datetime import datetime
import argparse
import json

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backup_reports.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def load_config(config_file='config.json'):
    """Загрузка конфигурации из JSON‑файла"""
    default_config = {
        'source_folder': 'C:\\Reports\\Generated',
        'backup_folder': 'C:\\Reports\\Backup',
        'file_patterns': ['*.xlsx', '*.csv', 'report_*'],
        'move_files': False
    }
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # Объединяем с дефолтными значениями
                default_config.update(config)
        except Exception as e:
            logger.warning(f"Ошибка загрузки конфигурации: {e}. Используются значения по умолчанию.")
    
    return default_config

def find_report_files(source_folder, patterns):
    """Поиск файлов отчётов по заданным шаблонам"""
    import glob
    found_files = []
    
    for pattern in patterns:
        if '*' in pattern or '?' in pattern:
            # Поиск по шаблону (glob)
            pattern_path = os.path.join(source_folder, pattern)
            found_files.extend(glob.glob(pattern_path))
        else:
            # Точное совпадение имени
            file_path = os.path.join(source_folder, pattern)
            if os.path.isfile(file_path):
                found_files.append(file_path)
    
    # Убираем дубликаты
    return list(set(found_files))

def create_backup_folder(backup_folder):
    """Создание папки для резервной копии с сегодняшней датой"""
    today = datetime.now().strftime('%Y-%m-%d')
    backup_path = os.path.join(backup_folder, today)
    
    os.makedirs(backup_path, exist_ok=True)
    logger.info(f"Создана папка для резервной копии: {backup_path}")
    
    return backup_path

def backup_reports(source_folder, backup_folder, file_patterns, move_files=False):
    """Основной процесс резервного копирования отчётов"""
    # Поиск файлов
    report_files = find_report_files(source_folder, file_patterns)
    if not report_files:
        logger.info("Файлы отчётов не найдены.")
        return
    
    logger.info(f"Найдено {len(report_files)} файлов для резервного копирования.")
    
    # Создание папки для резервной копии
    backup_path = create_backup_folder(backup_folder)
    
    successful_copies = []
    skipped_files = []
    errors = []
    
    for file_path in report_files:
        try:
            filename = os.path.basename(file_path)
            destination = os.path.join(backup_path, filename)
            
            # Проверяем, существует ли уже файл в папке резервной копии
            if os.path.exists(destination):
                skipped_files.append(filename)
                logger.info(f"Пропущен файл (уже существует в резервной копии): {filename}")
                continue
            
            # Копируем или перемещаем файл
            if move_files:
                shutil.move(file_path, destination)
                logger.info(f"Файл перемещён: {filename}")
            else:
                shutil.copy2(file_path, destination)
                logger.info(f"Файл скопирован: {filename}")
            
            successful_copies.append(filename)
            
        except Exception as e:
            error_msg = f"Ошибка при обработке файла {os.path.basename(file_path)}: {e}"
            errors.append(error_msg)
            logger.error(error_msg)
    
    # Финальный отчёт
    logger.info("=== ОТЧЁТ О РЕЗЕРВНОМ КОПИРОВАНИИ ===")
    logger.info(f"Успешно скопировано/перемещено: {len(successful_copies)} файлов")
    logger.info(f"Пропущено (уже существуют): {len(skipped_files)} файлов")
    logger.info(f"Ошибок: {len(errors)}")
    
    if successful_copies:
        logger.info("Успешно обработанные файлы:")
        for file in successful_copies:
            logger.info(f"  - {file}")
    
    if skipped_files:
        logger.info("Пропущенные файлы:")
        for file in skipped_files:
            logger.info(f"  - {file}")
    
    if errors:
        logger.error("Файлы с ошибками:")
        for error in errors:
            logger.error(f"  - {error}")

def main():
    # Парсинг аргументов командной строки
    parser = argparse.ArgumentParser(description='Автоматический экспорт и резервное копирование отчётов')
    parser.add_argument('--config', default='config.json', help='Путь к файлу конфигурации')
    parser.add_argument('--source', help='Исходная папка с отчётами')
    parser.add_argument('--backup', help='Папка для резервных копий')
    parser.add_argument('--move', action='store_true', help='Перемещать файлы вместо копирования')
    
    args = parser.parse_args()
    
    # Загрузка конфигурации
    config = load_config(args.config)
    
    # Переопределение параметров из аргументов командной строки
    if args.source:
        config['source_folder'] = args.source
    if args.backup:
        config['backup_folder'] = args.backup
    if args.move:
        config['move_files'] = True
        
    # Проверка существования исходной папки
    if not os.path.exists(config['source_folder']):
        logger.error(f"Исходная папка не существует: {config['source_folder']}")
        return
    
    # Запуск процесса резервного копирования
    backup_reports(
        source_folder=config['source_folder'],
        backup_folder=config['backup_folder'],
        file_patterns=config['file_patterns'],
        move_files=config['move_files']
    )
    
if __name__ == '__main__':
    main()