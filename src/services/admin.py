from loguru import logger

from src.schemas.user import UserRoleUpdate


class AdminService:
    def __init__(self, user_repository, session):
        self.repository = user_repository
        self.session = session

    async def update_user_role(self, user_id: int, data: UserRoleUpdate):
        user = await self.repository.update(id=user_id, data=data.role)
        await self.session.commit()
        logger.info(
            "The user's role has changed: user_id={}, to role={}", user_id, data.role
        )
        return user
