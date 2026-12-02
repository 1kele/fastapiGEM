from src.models import UserORM
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[UserORM]):
    model = UserORM
