from src.models.gem_type import GemTypeORM
from src.repositories.base import BaseRepository


class GemTypeRepository(BaseRepository[GemTypeORM]):
    model = GemTypeORM
