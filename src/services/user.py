from src.models import UserORM


class UserService:
    def __init__(self, repository, session):
        self.repository = repository
        self.session = session

    async def get_user_by_id(self, user_id: int) -> UserORM:
        return await self.repository.get_or_raise(id=user_id)
