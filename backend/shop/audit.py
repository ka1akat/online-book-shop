"""Журнал действий сотрудников (AUDIT_LOG): кто, что и когда сделал."""

from .models import AuditLog, Employee


def log_action(user, action, object_type, object_id, details=""):
    """Записывает действие сотрудника. Логин хранится отдельно, поэтому запись остаётся,
    даже если сотрудника потом удалят. Тексты сообщений в журнал не пишем: только факт действия."""
    employee = Employee.objects.filter(user=user).first() if getattr(user, "is_authenticated", False) else None
    return AuditLog.objects.create(
        employee=employee,
        actor=user.get_username() if getattr(user, "is_authenticated", False) else "",
        action=action,
        object_type=object_type,
        object_id=str(object_id),
        details=details[:300],
    )
