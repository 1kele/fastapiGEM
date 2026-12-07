from loguru import logger

from src.models import UserORM
from src.schemas.user import UserUpdate
from src.utils.profile import check_profile_complete


class UserService:
    REQUIRED_PROFILE_FIELDS = (
        "first_name",
        "last_name",
        "phone",
        "date_of_birth",
        "city_id",
        "organization",
        "experience",
        "address",
    )

    def __init__(self, repository, session):
        self.repository = repository
        self.session = session

    async def get_user_by_id(self, user_id: int) -> UserORM:
        return await self.repository.get_or_raise(id=user_id)

    async def edit_profile(self, id: int, data: UserUpdate) -> UserORM:
        updated_user = await self.repository.update(id=id, data=data)
        updated_user.is_profile_completed = check_profile_complete(user=updated_user)

        await self.session.commit()
        await self.session.refresh(updated_user)

        logger.info("Updated profile: user_id={}", id)

        return updated_user
