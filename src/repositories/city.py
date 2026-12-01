from src.models import CityORM
from src.repositories.base import BaseRepository


class CityRepository(BaseRepository[CityORM]):
    model = CityORM
