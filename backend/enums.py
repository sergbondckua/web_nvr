from enum import Enum


class UserRole(str, Enum):
    """Роль користувача"""

    viewer = "viewer"
    admin = "admin"
