"""
Интеграционный интерфейс между модулем выбора захвата
и бионическим протезом кисти.

Реальные идентификаторы жестов и протокол передачи команд
зависят от SDK производителя и подставляются при аппаратной
интеграции. Данный модуль реализует абстрактный слой трансляции,
независимый от конкретного протокола.
"""

from dataclasses import dataclass
from typing import Optional
import datetime


# --- Таблица трансляции: тип захвата -> символьный идентификатор ---
# Реальные числовые коды определяются SDK производителя протеза.

GRASP_COMMAND_MAP = {
    'cylindrical': 'GRASP_CYLINDRICAL',
    'flat':        'GRASP_FLAT',
    'tripod':      'GRASP_TRIPOD',
    'lateral':     'GRASP_LATERAL',
}

FORCE_LEVEL_MAP = {
    'LOW':    30,
    'MEDIUM': 60,
    'HIGH':   90,
    'light':  30,
    'medium': 60,
    'strong': 90,
}


@dataclass
class GraspCommand:
    """Команда захвата, готовая к передаче на протез."""
    object_name:  str
    grasp_type:   str
    grasp_id:     str
    force_pct:    int
    timestamp:    str

    def __str__(self):
        return (f"[{self.timestamp}] {self.object_name}: "
                f"{self.grasp_id}, сила {self.force_pct}%")


def encode_grasp_command(object_name: str,
                         grasp_type: str,
                         force_level: str = 'medium') -> GraspCommand:
    """
    Преобразует результат пайплайна в команду для протеза.

    Args:
        object_name:  название объекта (например, 'bottle')
        grasp_type:   тип захвата ('cylindrical', 'flat', 'tripod', 'lateral')
        force_level:  уровень силы ('light', 'medium', 'strong')

    Returns:
        GraspCommand — структура команды
    """
    grasp_id  = GRASP_COMMAND_MAP.get(grasp_type, 'GRASP_UNKNOWN')
    force_pct = FORCE_LEVEL_MAP.get(force_level, 60)

    return GraspCommand(
        object_name = object_name,
        grasp_type  = grasp_type,
        grasp_id    = grasp_id,
        force_pct   = force_pct,
        timestamp   = datetime.datetime.now().strftime('%H:%M:%S'),
    )


class ProstheticInterface:
    """
    Интерфейс взаимодействия с бионическим протезом.

    Поддерживает два режима:
      'simulate' — логирует команды без отправки (для тестирования)
      'hardware' — заглушка для реального BLE-соединения (требует SDK)
    """

    def __init__(self, mode: str = 'simulate'):
        if mode not in ('simulate', 'hardware'):
            raise ValueError("mode должен быть 'simulate' или 'hardware'")
        self.mode = mode
        self.command_log: list[GraspCommand] = []

    def send_grasp(self,
                   object_name: str,
                   grasp_type: str,
                   force_level: str = 'medium') -> GraspCommand:
        """
        Отправляет команду захвата на протез.

        В режиме 'simulate' — выводит команду в консоль и сохраняет в лог.
        В режиме 'hardware' — точка подключения реального BLE-вызова.
        """
        cmd = encode_grasp_command(object_name, grasp_type, force_level)

        if self.mode == 'simulate':
            print(f"  [ПРОТЕЗ] {cmd}")
            self.command_log.append(cmd)

        elif self.mode == 'hardware':
            # Здесь подключается реальный BLE SDK производителя:
            # self._ble_client.send(cmd.grasp_id, cmd.force_pct)
            raise NotImplementedError(
                "Режим 'hardware' требует BLE SDK производителя протеза."
            )

        return cmd

    def send_pipeline_result(self, pipeline_result: dict) -> list[GraspCommand]:
        """
        Отправляет команды для всех объектов из результата пайплайна.

        Args:
            pipeline_result: словарь, возвращаемый run_full_pipeline()

        Returns:
            список отправленных команд
        """
        commands = []
        objects = pipeline_result.get('detections', [])

        if not objects:
            print("  [ПРОТЕЗ] Объекты не обнаружены — команды не отправлены.")
            return commands

        print(f"  [ПРОТЕЗ] Обнаружено объектов: {len(objects)}")
        for obj in objects:
            cmd = self.send_grasp(
                object_name = obj.get('object', 'unknown'),   # ← нет ключа 'label'
                force_level = obj.get('force_level', 'medium'),  # ← нет ключа 'force_level'
                grasp_type  = obj.get('grasp_type', 'flat'),
            )
            commands.append(cmd)

        return commands

    def print_log(self):
        """Выводит лог всех отправленных команд."""
        if not self.command_log:
            print("Лог пуст.")
            return
        print(f"\nЛог команд ({len(self.command_log)} шт.):")
        for cmd in self.command_log:
            print(f"  {cmd}")